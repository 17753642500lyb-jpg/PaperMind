import sys
import os
import time
import logging
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, UploadFile, File, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
import json
import asyncio
import tempfile
import shutil
import uuid
from typing import Optional
from concurrent.futures import ThreadPoolExecutor
from pydantic import BaseModel
from fastapi import Body

from papermind import page_index_main
from papermind.page_index_md import md_to_tree
from papermind.utils import ConfigLoader, set_api_credentials
from webapp.cache import CacheManager
from webapp.ocr import OCRProcessor, extract_images_from_pdf
from webapp.multimodal import MultimodalIndex, merge_structures_with_images

app = FastAPI(title="PaperMind Web", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

RESULTS_DIR = os.path.abspath("./results")
os.makedirs(RESULTS_DIR, exist_ok=True)

IMAGES_DIR = os.path.abspath("./images")
os.makedirs(IMAGES_DIR, exist_ok=True)

UPLOADS_DIR = os.path.abspath("./uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)

CHAT_DIR = os.path.abspath("./chat_history")
os.makedirs(CHAT_DIR, exist_ok=True)

MAX_UPLOAD_SIZE = 100 * 1024 * 1024  # 100MB

PROVIDER_DEFAULTS = {
    'agnes': {'base_url': 'https://apihub.agnes-ai.com/v1', 'models': ['agnes-2.0-flash']},
    'deepseek': {'base_url': 'https://api.deepseek.com/v1', 'models': ['deepseek-chat', 'deepseek-reasoner']},
    'qwen': {'base_url': 'https://dashscope.aliyuncs.com/compatible-mode/v1', 'models': ['qwen-plus', 'qwen-turbo', 'qwen-max']},
    'zhipu': {'base_url': 'https://open.bigmodel.cn/api/paas/v4', 'models': ['glm-4-flash', 'glm-4-plus']},
    'moonshot': {'base_url': 'https://api.moonshot.cn/v1', 'models': ['moonshot-v1-8k', 'moonshot-v1-128k']},
    'doubao': {'base_url': 'https://ark.cn-beijing.volces.com/api/v3', 'models': ['doubao-1.5-pro-32k', 'doubao-1.5-lite-32k']},
    'openai': {'base_url': 'https://api.openai.com/v1', 'models': ['gpt-4o', 'gpt-4o-mini', 'gpt-3.5-turbo']},
    'anthropic': {'base_url': 'https://api.anthropic.com/v1', 'models': ['claude-sonnet-4-20250514', 'claude-3-haiku-20240307']},
    'google': {'base_url': 'https://generativelanguage.googleapis.com/v1beta', 'models': ['gemini-2.0-flash', 'gemini-2.5-pro']},
}

def get_llm_config(api_key: str = None, base_url: str = None, model: str = None):
    config = {}
    if api_key:
        config['api_key'] = api_key
    if base_url:
        config['base_url'] = base_url
    return config

def is_safe_path(path: str, base_dir: str) -> bool:
    abs_path = os.path.abspath(path)
    abs_base = os.path.abspath(base_dir)
    return abs_path.startswith(abs_base + os.sep) or abs_path == abs_base

def _count_nodes(node):
    count = 0
    if isinstance(node, dict):
        count = 1
        for child in node.get('nodes', []):
            count += _count_nodes(child)
    elif isinstance(node, list):
        for item in node:
            count += _count_nodes(item)
    return count

def _save_index_meta(name: str, result):
    try:
        s_data = result.get('structure', result) if isinstance(result, dict) else result
        node_count = _count_nodes(s_data)
        meta_path = os.path.join(RESULTS_DIR, f"{name}_meta.json")
        with open(meta_path, 'w', encoding='utf-8') as f:
            json.dump({'nodeCount': node_count}, f)
    except Exception:
        pass

def _read_index_meta(name: str) -> dict:
    meta_path = os.path.join(RESULTS_DIR, f"{name}_meta.json")
    if os.path.exists(meta_path):
        try:
            with open(meta_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def extract_text_from_structure(node, level=0):
    text = ""
    if isinstance(node, list):
        for item in node:
            text += extract_text_from_structure(item, level)
        return text
    if node.get('title'):
        text += f"{'#' * (level + 1)} {node['title']}\n"
    if node.get('summary'):
        text += f"{node['summary']}\n"
    if node.get('start_index'):
        text += f"[第{node['start_index']}-{node.get('end_index', node['start_index'])}页]\n"
    text += "\n"
    if node.get('nodes'):
        for child in node['nodes']:
            text += extract_text_from_structure(child, level + 1)
    return text

cache = CacheManager(cache_dir="./cache_data", ttl=3600)

executor = ThreadPoolExecutor(max_workers=4)

tasks_status = {}

ocr_processor = None

class IndexRequest(BaseModel):
    model: Optional[str] = None
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    toc_check_pages: Optional[int] = None
    max_pages_per_node: Optional[int] = None
    max_tokens_per_node: Optional[int] = None
    add_node_id: bool = True
    add_node_summary: bool = True
    add_doc_description: bool = False

@app.get("/api/providers")
async def get_providers():
    return {"providers": PROVIDER_DEFAULTS}

@app.get("/api/health")
async def health_check():
    return {"status": "ok"}

@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(('.pdf', '.md', '.markdown')):
        raise HTTPException(status_code=400, detail="Only PDF and Markdown files are supported")

    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    if file.size and file.size > MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=413, detail=f"File too large. Maximum size is {MAX_UPLOAD_SIZE // (1024*1024)}MB")

    import re as _re
    safe_name = _re.sub(r'[<>:"/\\|?*]', '-', file.filename)
    saved_path = os.path.join(UPLOADS_DIR, safe_name)

    # Write in chunks, checking size as we go
    total_size = 0
    CHUNK_SIZE = 1024 * 1024  # 1MB
    try:
        with open(saved_path, "wb") as f:
            while True:
                chunk = await file.read(CHUNK_SIZE)
                if not chunk:
                    break
                total_size += len(chunk)
                if total_size > MAX_UPLOAD_SIZE:
                    f.close()
                    os.remove(saved_path)
                    raise HTTPException(status_code=413, detail=f"File too large. Maximum size is {MAX_UPLOAD_SIZE // (1024*1024)}MB")
                f.write(chunk)
    except HTTPException:
        raise
    except Exception as e:
        if os.path.exists(saved_path):
            os.remove(saved_path)
        raise HTTPException(status_code=500, detail=f"Upload failed: {e}")

    return {"filename": file.filename, "temp_path": saved_path, "size": total_size}

@app.post("/api/index")
async def create_index(temp_path: str, request: IndexRequest):
    if not os.path.exists(temp_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    if not is_safe_path(temp_path, RESULTS_DIR) and not is_safe_path(temp_path, UPLOADS_DIR) and not is_safe_path(temp_path, tempfile.gettempdir()):
        raise HTTPException(status_code=403, detail="Access denied")
    
    user_opt = {
        'model': request.model,
        'toc_check_page_num': request.toc_check_pages,
        'max_page_num_each_node': request.max_pages_per_node,
        'max_token_num_each_node': request.max_tokens_per_node,
        'if_add_node_id': "yes" if request.add_node_id else "no",
        'if_add_node_summary': "yes" if request.add_node_summary else "no",
        'if_add_doc_description': "yes" if request.add_doc_description else "no",
    }
    
    cache_key = cache.get_file_cache_key(temp_path, user_opt)
    cached_result = cache.get(cache_key)
    if cached_result:
        return {"status": "success", "structure": cached_result, "from_cache": True}
    
    opt = ConfigLoader().load({k: v for k, v in user_opt.items() if v is not None})
    
    try:
        if temp_path.lower().endswith('.pdf'):
            result = await asyncio.to_thread(page_index_main, temp_path, opt)
            try:
                images = extract_images_from_pdf(temp_path)
                saved_images = []
                for img in images:
                    img_name = f"{os.path.splitext(os.path.basename(temp_path))[0]}_page{img['page']}_img{img['index']}.png"
                    img_path = os.path.join(IMAGES_DIR, img_name)
                    shutil.move(img['path'], img_path)
                    saved_images.append({
                        "page": img['page'],
                        "index": img['index'],
                        "path": img_name,
                        "width": img['width'],
                        "height": img['height']
                    })
                if saved_images and 'structure' in result:
                    struct = result['structure']
                    if isinstance(struct, list):
                        result['structure'] = merge_structures_with_images(struct, saved_images)
                    elif isinstance(struct, dict):
                        result['structure'] = merge_structures_with_images(struct, saved_images)
            except Exception as e:
                logging.warning(f"Image extraction failed: {e}")
        else:
            result = await md_to_tree(
                md_path=temp_path,
                if_add_node_summary=opt.if_add_node_summary,
                model=opt.model,
                if_add_doc_description=opt.if_add_doc_description,
                if_add_node_id=opt.if_add_node_id
            )
        
        cache.set(cache_key, result)
        
        filename = os.path.basename(temp_path)
        name = os.path.splitext(filename)[0]
        output_file = os.path.join(RESULTS_DIR, f"{name}_structure.json")
        
        tmp_file = output_file + '.tmp'
        with open(tmp_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        os.replace(tmp_file, output_file)

        # Save node count metadata
        _save_index_meta(name, result)

        return {"status": "success", "structure": result, "output_file": output_file, "from_cache": False}
    except Exception as e:
        logging.error(f"Index creation failed: {e}")
        raise HTTPException(status_code=500, detail="Index creation failed. Please check server logs.")

@app.get("/api/structure/{filename}")
async def get_structure(filename: str):
    output_file = os.path.join(RESULTS_DIR, f"{filename}_structure.json")
    if not is_safe_path(output_file, RESULTS_DIR):
        raise HTTPException(status_code=400, detail="Invalid filename")
    if not os.path.exists(output_file):
        raise HTTPException(status_code=404, detail="Structure not found")
    
    with open(output_file, 'r', encoding='utf-8') as f:
        structure = json.load(f)
    
    preview = ""
    source = _find_source_file(filename)
    if source:
        content = _read_document_content(source)
        if content:
            preview = content[:500]
    
    return {"structure": structure, "preview": preview}

@app.get("/api/structures")
async def list_structures():
    files = []
    for f in os.listdir(RESULTS_DIR):
        if f.endswith('_structure.json'):
            name = f.replace('_structure.json', '')
            fpath = os.path.join(RESULTS_DIR, f)
            stat = os.stat(fpath)
            size_kb = round(stat.st_size / 1024, 1)
            mtime = datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M')
            
            meta = _read_index_meta(name)
            node_count = meta.get('nodeCount', 0)
            
            files.append({"name": name, "size": size_kb, "time": mtime, "nodeCount": node_count})
    files.sort(key=lambda x: x['time'], reverse=True)
    return {"structures": files}

@app.delete("/api/structure/{name}")
async def delete_structure(name: str):
    path = os.path.join(RESULTS_DIR, f"{name}_structure.json")
    if not is_safe_path(path, RESULTS_DIR):
        raise HTTPException(status_code=400, detail="Invalid name")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Structure not found")
    os.remove(path)
    # Match uploaded file by exact stem (name.ext) or known derived files (name_*)
    for f in os.listdir(UPLOADS_DIR):
        stem, ext = os.path.splitext(f)
        if stem == name:
            try:
                os.remove(os.path.join(UPLOADS_DIR, f))
            except OSError:
                pass
    return {"status": "success", "deleted": name}

@app.post("/api/structure/{name}/reindex")
async def reindex_structure(name: str, model: str = "deepseek/deepseek-chat", api_key: Optional[str] = None, base_url: Optional[str] = None):
    source = _find_source_file(name)
    if not source:
        raise HTTPException(status_code=404, detail="Source file not found")
    
    try:
        from papermind.utils import ConfigLoader
        opt = ConfigLoader().load({'model': model})
        
        set_api_credentials(api_key, base_url)
        
        if source.lower().endswith('.pdf'):
            result = await asyncio.to_thread(page_index_main, source, opt)
            try:
                for f in os.listdir(IMAGES_DIR):
                    if f.startswith(name):
                        os.remove(os.path.join(IMAGES_DIR, f))
                images = extract_images_from_pdf(source)
                saved_images = []
                for img in images:
                    img_name = f"{name}_page{img['page']}_img{img['index']}.png"
                    img_path = os.path.join(IMAGES_DIR, img_name)
                    shutil.move(img['path'], img_path)
                    saved_images.append({
                        "page": img['page'],
                        "index": img['index'],
                        "path": img_name,
                        "width": img['width'],
                        "height": img['height']
                    })
                if saved_images and 'structure' in result:
                    struct = result['structure']
                    if isinstance(struct, list):
                        result['structure'] = merge_structures_with_images(struct, saved_images)
                    elif isinstance(struct, dict):
                        result['structure'] = merge_structures_with_images(struct, saved_images)
            except Exception as e:
                logging.warning(f"Image extraction failed: {e}")
        else:
            from papermind.page_index_md import md_to_tree
            result = await md_to_tree(
                md_path=source,
                if_add_node_summary=opt.if_add_node_summary,
                model=opt.model,
                if_add_doc_description=opt.if_add_doc_description,
                if_add_node_id=opt.if_add_node_id
            )
        
        output_file = os.path.join(RESULTS_DIR, f"{name}_structure.json")
        tmp_file = output_file + '.tmp'
        with open(tmp_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        os.replace(tmp_file, output_file)

        _save_index_meta(name, result)

        return {"status": "success", "name": name}
    except Exception as e:
        logging.error(f"Index creation failed: {e}")
        raise HTTPException(status_code=500, detail="Index creation failed. Please check server logs.")

@app.get("/api/search")
async def search_documents(q: str):
    if not q.strip():
        return {"results": []}
    
    results = []
    for f in os.listdir(RESULTS_DIR):
        if not f.endswith('_structure.json'):
            continue
        doc_name = f.replace('_structure.json', '')
        path = os.path.join(RESULTS_DIR, f)
        with open(path, 'r', encoding='utf-8') as fh:
            structure = json.load(fh)
        
        def search_node(node, doc_name):
            if q.lower() in (node.get('title') or '').lower():
                results.append({
                    "doc_name": doc_name,
                    "title": node.get('title', ''),
                    "page": node.get('start_index'),
                    "type": "title"
                })
            if q.lower() in (node.get('summary') or '').lower():
                results.append({
                    "doc_name": doc_name,
                    "title": node.get('title', ''),
                    "page": node.get('start_index'),
                    "type": "summary"
                })
            for child in node.get('nodes', []):
                search_node(child, doc_name)
        
        if isinstance(structure, dict) and 'structure' in structure:
            s = structure['structure']
            nodes = s if isinstance(s, list) else [s]
            for node in nodes:
                search_node(node, doc_name)
        elif isinstance(structure, list):
            for node in structure:
                search_node(node, doc_name)
    
    return {"results": results[:20]}

@app.post("/api/cache/clear")
async def clear_cache():
    cache.clear()
    return {"status": "success", "message": "Cache cleared"}

@app.get("/api/chat/history/{doc_name}")
async def get_chat_history(doc_name: str, limit: int = 50, offset: int = 0):
    history_file = os.path.join(CHAT_DIR, f"{doc_name}_chat.json")
    if not os.path.exists(history_file):
        return {"messages": [], "total": 0}
    try:
        with open(history_file, 'r', encoding='utf-8') as f:
            all_messages = json.load(f)
        total = len(all_messages)
        messages = all_messages[offset:offset + limit]
        return {"messages": messages, "total": total}
    except Exception:
        return {"messages": [], "total": 0}

@app.post("/api/chat/history/{doc_name}")
async def save_chat_history(doc_name: str, messages: list):
    history_file = os.path.join(CHAT_DIR, f"{doc_name}_chat.json")
    try:
        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(messages, f, ensure_ascii=False)
        return {"status": "success", "count": len(messages)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/index/async")
async def create_index_async(temp_path: str, request: IndexRequest):
    if not os.path.exists(temp_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    if not is_safe_path(temp_path, RESULTS_DIR) and not is_safe_path(temp_path, UPLOADS_DIR) and not is_safe_path(temp_path, tempfile.gettempdir()):
        raise HTTPException(status_code=403, detail="Access denied")
    
    task_id = f"task_{uuid.uuid4().hex[:12]}"
    tasks_status[task_id] = {"status": "processing", "progress": 0, "temp_path": temp_path}
    
    completed_ids = [k for k, v in tasks_status.items() if v.get("status") in ("completed", "failed")]
    for cid in completed_ids[:50]:
        tasks_status.pop(cid, None)
    
    def process_task():
        try:
            user_opt = {
                'model': request.model,
                'toc_check_page_num': request.toc_check_pages,
                'max_page_num_each_node': request.max_pages_per_node,
                'max_token_num_each_node': request.max_tokens_per_node,
                'if_add_node_id': "yes" if request.add_node_id else "no",
                'if_add_node_summary': "yes" if request.add_node_summary else "no",
                'if_add_doc_description': "yes" if request.add_doc_description else "no",
            }
            
            cache_key = cache.get_file_cache_key(temp_path, user_opt)
            cached_result = cache.get(cache_key)
            if cached_result:
                tasks_status[task_id] = {"status": "completed", "result": cached_result, "from_cache": True}
                return
            
            opt = ConfigLoader().load({k: v for k, v in user_opt.items() if v is not None})
            
            if temp_path.lower().endswith('.pdf'):
                result = page_index_main(temp_path, opt)
            else:
                result = asyncio.run(md_to_tree(
                    md_path=temp_path,
                    if_add_node_summary=opt.if_add_node_summary,
                    model=opt.model,
                    if_add_doc_description=opt.if_add_doc_description,
                    if_add_node_id=opt.if_add_node_id
                ))
            
            cache.set(cache_key, result)
            tasks_status[task_id] = {"status": "completed", "result": result, "from_cache": False}
        except Exception as e:
            tasks_status[task_id] = {"status": "failed", "error": str(e)}
    
    executor.submit(process_task)
    return {"task_id": task_id}

@app.get("/api/tasks/{task_id}")
async def get_task_status(task_id: str):
    if task_id not in tasks_status:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks_status[task_id]

@app.get("/api/tasks")
async def list_tasks():
    return {"tasks": list(tasks_status.keys())}

@app.post("/api/ocr/extract")
async def extract_text_from_image(file: UploadFile = File(...), engine: str = "tesseract"):
    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    
    try:
        processor = OCRProcessor(engine=engine)
        text = processor.extract_text_from_image(tmp_path)
        return {"status": "success", "text": text}
    except Exception as e:
        logging.error(f"OCR extraction failed: {e}")
        raise HTTPException(status_code=500, detail="OCR extraction failed. Please check server logs.")
    finally:
        os.remove(tmp_path)

@app.post("/api/pdf/extract-images")
async def extract_images(file: UploadFile = File(...)):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    
    try:
        images = extract_images_from_pdf(tmp_path)
        
        saved_images = []
        for img in images:
            img_name = f"page_{img['page']}_img_{img['index']}.png"
            img_path = os.path.join(IMAGES_DIR, img_name)
            shutil.move(img['path'], img_path)
            saved_images.append({
                "page": img['page'],
                "index": img['index'],
                "path": img_path,
                "width": img['width'],
                "height": img['height']
            })
        
        return {"status": "success", "images": saved_images, "count": len(saved_images)}
    except Exception as e:
        logging.error(f"Image extraction failed: {e}")
        raise HTTPException(status_code=500, detail="Image extraction failed. Please check server logs.")
    finally:
        os.remove(tmp_path)

@app.get("/api/images")
async def list_images():
    images = []
    for f in os.listdir(IMAGES_DIR):
        if f.endswith(('.png', '.jpg', '.jpeg')):
            images.append(f)
    return {"images": images}

@app.get("/api/images/{filename}")
async def get_image(filename: str):
    from fastapi.responses import FileResponse
    path = os.path.join(IMAGES_DIR, filename)
    if not is_safe_path(path, IMAGES_DIR):
        raise HTTPException(status_code=400, detail="Invalid filename")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path)

@app.post("/api/multimodal/merge")
async def merge_multimodal(structure_filename: str, images_filename: Optional[str] = None):
    structure_path = os.path.join(RESULTS_DIR, f"{structure_filename}_structure.json")
    if not os.path.exists(structure_path):
        raise HTTPException(status_code=404, detail="Structure not found")
    
    with open(structure_path, 'r', encoding='utf-8') as f:
        structure = json.load(f)
    
    if images_filename:
        images_path = os.path.join(RESULTS_DIR, f"{images_filename}_images.json")
        if os.path.exists(images_path):
            with open(images_path, 'r', encoding='utf-8') as f:
                images = json.load(f)
            structure = merge_structures_with_images(structure, images)
    
    multimodal_index = MultimodalIndex()
    all_images = multimodal_index.get_all_images(structure)
    
    output_file = os.path.join(RESULTS_DIR, f"{structure_filename}_multimodal.json")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(structure, f, indent=2, ensure_ascii=False)
    
    return {"status": "success", "structure": structure, "total_images": len(all_images)}

@app.get("/api/multimodal/images/{structure_filename}")
async def get_multimodal_images(structure_filename: str):
    structure_path = os.path.join(RESULTS_DIR, f"{structure_filename}_multimodal.json")
    if not os.path.exists(structure_path):
        raise HTTPException(status_code=404, detail="Multimodal structure not found")
    
    with open(structure_path, 'r', encoding='utf-8') as f:
        structure = json.load(f)
    
    multimodal_index = MultimodalIndex()
    images = multimodal_index.get_all_images(structure)
    
    return {"images": images, "count": len(images)}

@app.post("/api/summary")
async def generate_summary(structure_filename: str, granularity: str = "paragraph", model: str = "deepseek/deepseek-chat", api_key: Optional[str] = None, base_url: Optional[str] = None):
    structure_path = os.path.join(RESULTS_DIR, f"{structure_filename}_structure.json")
    if not os.path.exists(structure_path):
        raise HTTPException(status_code=404, detail="Structure not found")
    
    with open(structure_path, 'r', encoding='utf-8') as f:
        structure = json.load(f)
    
    cache_key = f"summary_{structure_filename}_{granularity}"
    cached = cache.get(cache_key)
    if cached:
        return {"status": "success", "summary": cached, "from_cache": True}
    
    try:
        from litellm import completion
        
        doc_text = extract_text_from_structure(structure)
        pdf_source = _find_source_file(structure_filename)
        if pdf_source:
            actual_content = _read_document_content(pdf_source)
            if actual_content:
                doc_text = actual_content[:10000]
        
        granularity_prompts = {
            "one_line": "用一句话（50字以内）总结这篇文档的核心内容。",
            "paragraph": "用一段话（200字左右）总结这篇文档的主要内容。",
            "detailed": "用500字左右详细总结这篇文档的内容，包括主要观点、方法和结论。"
        }
        
        prompt = f"""{granularity_prompts.get(granularity, granularity_prompts['paragraph'])}

文档内容：
{doc_text[:10000]}"""

        llm_kwargs = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.3}
        if api_key:
            llm_kwargs["api_key"] = api_key
        if base_url:
            llm_kwargs["api_base"] = base_url
        response = completion(**llm_kwargs)
        
        summary = response.choices[0].message.content
        cache.set(cache_key, summary)
        
        return {"status": "success", "summary": summary, "from_cache": False}
    except Exception as e:
        logging.error(f"Summary generation failed: {e}")
        raise HTTPException(status_code=500, detail="Summary generation failed. Please check server logs.")

@app.post("/api/keywords")
async def extract_keywords(structure_filename: str, model: str = "deepseek/deepseek-chat", api_key: Optional[str] = None, base_url: Optional[str] = None):
    structure_path = os.path.join(RESULTS_DIR, f"{structure_filename}_structure.json")
    if not os.path.exists(structure_path):
        raise HTTPException(status_code=404, detail="Structure not found")
    
    with open(structure_path, 'r', encoding='utf-8') as f:
        structure = json.load(f)
    
    cache_key = f"keywords_{structure_filename}"
    cached = cache.get(cache_key)
    if cached:
        return {"status": "success", "keywords": cached, "from_cache": True}
    
    try:
        from litellm import completion
        
        doc_text = extract_text_from_structure(structure)
        pdf_source = _find_source_file(structure_filename)
        if pdf_source:
            actual_content = _read_document_content(pdf_source)
            if actual_content:
                doc_text = actual_content[:8000]
        
        prompt = f"""分析以下文档，提取核心关键词。

文档内容：
{doc_text[:8000]}

请返回一个JSON数组，包含10-15个关键词。每个元素格式为：
{{"text": "关键词", "weight": 0.8}}

weight值在0.5到1之间，表示重要程度。

只返回JSON数组，不要其他内容。示例：
[{{"text": "深度学习", "weight": 0.95}}, {{"text": "自然语言处理", "weight": 0.85}}]"""

        llm_kwargs = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.3}
        if api_key:
            llm_kwargs["api_key"] = api_key
        if base_url:
            llm_kwargs["api_base"] = base_url
        response = completion(**llm_kwargs)
        
        content = response.choices[0].message.content.strip()
        
        # 尝试提取JSON部分
        import re
        json_match = re.search(r'\[.*\]', content, re.DOTALL)
        if json_match:
            content = json_match.group(0)
        
        keywords = json.loads(content)
        cache.set(cache_key, keywords)
        
        return {"status": "success", "keywords": keywords, "from_cache": False}
    except Exception as e:
        logging.error(f"Keyword extraction failed: {e}")
        raise HTTPException(status_code=500, detail="Keyword extraction failed. Please check server logs.")

def _find_source_file(structure_filename: str) -> Optional[str]:
    for d in [UPLOADS_DIR, RESULTS_DIR, tempfile.gettempdir()]:
        for ext in ['.pdf', '.md', '.markdown']:
            path = os.path.join(d, f"{structure_filename}{ext}")
            if os.path.exists(path):
                return path
    return None

_doc_content_cache = {}  # {(file_path, mtime): text}

def _read_document_content(file_path: str) -> str:
    try:
        mtime = os.path.getmtime(file_path)
    except OSError:
        return ""
    cache_key = (file_path, mtime)
    if cache_key in _doc_content_cache:
        return _doc_content_cache[cache_key]

    text = ""
    if file_path.lower().endswith('.pdf'):
        import PyPDF2
        reader = PyPDF2.PdfReader(file_path)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    elif file_path.lower().endswith(('.md', '.markdown')):
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()

    _doc_content_cache[cache_key] = text
    return text

def _get_doc_summary(structure_filename: str) -> str:
    path = os.path.join(RESULTS_DIR, f"{structure_filename}_structure.json")
    if not os.path.exists(path):
        return ""
    with open(path, 'r', encoding='utf-8') as f:
        structure = json.load(f)
    return extract_text_from_structure(structure)[:500]

def _route_documents(question: str, doc_names: list, model: str, api_key: str = None, base_url: str = None) -> list:
    from litellm import completion
    doc_summaries = []
    for name in doc_names:
        summary = _get_doc_summary(name)
        doc_summaries.append(f"- {name}: {summary[:200]}")
    summaries_text = "\n".join(doc_summaries)
    prompt = f"""你是一个文档路由助手。根据用户问题，判断哪些文档与问题相关。

可用文档：
{summaries_text}

用户问题：{question}

请返回相关文档的名称列表（JSON数组格式），例如：["doc1", "doc2"]
如果没有文档相关，返回空数组：[]
只返回JSON数组，不要其他内容。"""
    llm_kwargs = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0}
    if api_key:
        llm_kwargs["api_key"] = api_key
    if base_url:
        llm_kwargs["api_base"] = base_url
    response = completion(**llm_kwargs)
    content = response.choices[0].message.content.strip()
    import re
    match = re.search(r'\[.*\]', content, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except:
            pass
    return doc_names

def _prepare_qa_context(structure_filename: str, question: str, model: str, api_key: str, base_url: str):
    """Shared logic for QA endpoints: load docs, build messages, collect images."""
    doc_names = [n.strip() for n in structure_filename.split(',') if n.strip()]

    if len(doc_names) > 1:
        relevant_docs = _route_documents(question, doc_names, model, api_key, base_url)
        if not relevant_docs:
            relevant_docs = doc_names[:2]
    else:
        relevant_docs = doc_names

    all_content = []
    all_images = []
    for name in relevant_docs:
        structure_path = os.path.join(RESULTS_DIR, f"{name}_structure.json")
        if not os.path.exists(structure_path):
            continue
        with open(structure_path, 'r', encoding='utf-8') as f:
            structure = json.load(f)
        source = _find_source_file(name)
        if source:
            content = _read_document_content(source)
            if content:
                all_content.append(f"=== 文档: {name} ===\n{content[:10000]}")
        def collect_images(node):
            if 'images' in node:
                for img in node['images']:
                    all_images.append(img)
            for child in node.get('nodes', []):
                collect_images(child)
        s_data = structure.get('structure', structure) if isinstance(structure, dict) else structure
        if isinstance(s_data, list):
            for node in s_data:
                collect_images(node)

    if not all_content:
        raise HTTPException(status_code=404, detail="No document content found")

    doc_text = "\n\n".join(all_content)

    image_info = ""
    if all_images:
        image_list = []
        for img in all_images[:20]:
            image_list.append(f"- 图片文件: {img.get('path', '')} (第{img.get('page', '?')}页)")
        image_info = "\n\n文档中的图片:\n" + "\n".join(image_list) + "\n\n如果回答涉及图片内容，请在回答中用 [img:文件名] 标记引用相关图片。"

    system_content = f"""你是一个专业的文档分析助手。基于以下文档内容回答用户的问题。

{doc_text[:20000]}
{image_info}

回答要求：
1. 基于文档内容回答，不要编造信息
2. 如果文档中没有相关信息，明确说明
3. 引用具体的文档名称、页码或章节
4. 回答要准确、简洁
5. 如果回答涉及图片，请用 [img:文件名] 标记引用"""

    return relevant_docs, all_images, system_content

def _append_image_refs(answer: str, all_images: list) -> str:
    """Append image references to answer based on page number mentions."""
    if not all_images or '[img:' in answer:
        return answer
    import re as _re
    page_refs = set()
    for m in _re.finditer(r'第(\d+)页', answer):
        page_refs.add(int(m.group(1)))
    for m in _re.finditer(r'(\d+)-(\d+)页', answer):
        for p in range(int(m.group(1)), int(m.group(2)) + 1):
            page_refs.add(p)
    matched_images = [img for img in all_images if img.get('page') in page_refs]
    if matched_images:
        answer += "\n\n---\n**相关图片:**\n"
        for img in matched_images[:5]:
            answer += f"\n[img:{img.get('path', '')}]"
    return answer

@app.post("/api/qa")
async def question_answer(structure_filename: str, question: str, model: str = "deepseek/deepseek-chat", api_key: Optional[str] = None, base_url: Optional[str] = None, history: list = Body(default=[])):
    if history is None:
        history = []

    relevant_docs, all_images, system_content = _prepare_qa_context(
        structure_filename, question, model, api_key, base_url)

    try:
        from litellm import completion

        messages = [{"role": "system", "content": system_content}]
        for h in history:
            messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": question})

        llm_kwargs = {"model": model, "messages": messages, "temperature": 0.3}
        if api_key:
            llm_kwargs["api_key"] = api_key
        if base_url:
            llm_kwargs["api_base"] = base_url
        response = completion(**llm_kwargs)

        answer = response.choices[0].message.content
        answer = _append_image_refs(answer, all_images)

        return {"status": "success", "answer": answer, "docs_used": relevant_docs}
    except Exception as e:
        logging.error(f"QA failed: {e}")
        raise HTTPException(status_code=500, detail="QA failed. Please check server logs.")

@app.post("/api/qa/stream")
async def question_answer_stream(structure_filename: str, question: str, model: str = "deepseek/deepseek-chat", api_key: Optional[str] = None, base_url: Optional[str] = None, history: list = Body(default=[])):
    from fastapi.responses import StreamingResponse


    relevant_docs, all_images, system_content = _prepare_qa_context(
        structure_filename, question, model, api_key, base_url)

    async def generate():
        from litellm import acompletion
        messages = [{"role": "system", "content": system_content}]
        for h in history:
            messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": question})

        try:
            llm_kwargs = {"model": model, "messages": messages, "temperature": 0.3, "stream": True}
            if api_key:
                llm_kwargs["api_key"] = api_key
            if base_url:
                llm_kwargs["api_base"] = base_url
            response = await acompletion(**llm_kwargs)
            full_answer = ""
            async for chunk in response:
                if chunk.choices[0].delta.content:
                    token = chunk.choices[0].delta.content
                    full_answer += token
                    yield token

            image_refs = _append_image_refs("", all_images) if '[img:' not in full_answer else ""
            if image_refs:
                yield image_refs
        except Exception as e:
            yield f"\n[错误: {str(e)}]"

    return StreamingResponse(generate(), media_type="text/event-stream")

@app.get("/", response_class=HTMLResponse)
async def root():
    with open(os.path.join(os.path.dirname(__file__), "static", "index.html"), "r", encoding="utf-8") as f:
        return f.read()

app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")
