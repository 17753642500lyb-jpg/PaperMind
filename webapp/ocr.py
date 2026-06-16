import os
import tempfile
import logging
from typing import Optional, List, Dict, Any
from pathlib import Path

logger = logging.getLogger(__name__)

DOCLayout_MODEL = None
DOCLayout_LOAD_FAILED = False
DOCLayout_CLASSES = {
    0: "title",
    1: "plain_text",
    2: "isolate_formula",
    3: "figure",
    4: "figure_caption",
    5: "table",
    6: "table_caption",
    7: "header",
    8: "abandon",
    9: "formula_caption"
}

MAX_EXTRACTED_IMAGES = 50

def _get_doclayout_model():
    global DOCLayout_MODEL, DOCLayout_LOAD_FAILED
    if DOCLayout_LOAD_FAILED:
        return None
    if DOCLayout_MODEL is None:
        try:
            from huggingface_hub import hf_hub_download
            from doclayout_yolo import YOLOv10
            model_path = hf_hub_download(
                repo_id="juliozhao/DocLayout-YOLO-DocStructBench",
                filename="doclayout_yolo_docstructbench_imgsz1024.pt"
            )
            DOCLayout_MODEL = YOLOv10(model_path)
            logger.info("DocLayout-YOLO model loaded")
        except Exception as e:
            DOCLayout_LOAD_FAILED = True
            logger.warning(f"Failed to load DocLayout-YOLO (will not retry): {e}")
            return None
    return DOCLayout_MODEL

def _has_cuda():
    try:
        import torch
        return torch.cuda.is_available()
    except Exception:
        return False

class OCRProcessor:
    def __init__(self, engine: str = "tesseract"):
        self.engine = engine
        self._check_dependencies()
    
    def _check_dependencies(self):
        if self.engine == "tesseract":
            try:
                import pytesseract
                self.pytesseract = pytesseract
            except ImportError:
                raise ImportError("pytesseract is required for Tesseract OCR")
        elif self.engine == "paddleocr":
            try:
                from paddleocr import PaddleOCR
                self.PaddleOCR = PaddleOCR
            except ImportError:
                raise ImportError("paddleocr is required for PaddleOCR")
    
    def extract_text_from_image(self, image_path: str) -> str:
        if self.engine == "tesseract":
            from PIL import Image
            img = Image.open(image_path)
            return self.pytesseract.image_to_string(img, lang='chi_sim+eng')
        elif self.engine == "paddleocr":
            ocr = self.PaddleOCR(use_angle_cls=True, lang='ch')
            result = ocr.ocr(image_path, cls=True)
            texts = []
            if result and result[0]:
                for line in result[0]:
                    texts.append(line[1][0])
            return '\n'.join(texts)
        return ""
    
    def extract_text_from_pdf_page(self, pdf_path: str, page_num: int) -> str:
        import fitz
        with fitz.open(pdf_path) as doc:
            page = doc[page_num]
            pix = page.get_pixmap()
            
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                temp_image = tmp.name
            pix.save(temp_image)
            
            try:
                text = self.extract_text_from_image(temp_image)
                return text
            finally:
                if os.path.exists(temp_image):
                    os.remove(temp_image)
    
    def extract_tables_from_image(self, image_path: str) -> List[Dict[str, Any]]:
        tables = []
        if self.engine == "paddleocr":
            ocr = self.PaddleOCR(use_angle_cls=True, lang='ch')
            result = ocr.ocr(image_path, cls=True)
            
            if not result or not result[0]:
                return tables
            
            lines = []
            for line in result[0]:
                box = line[0]
                text = line[1][0]
                y_center = (box[0][1] + box[2][1]) / 2
                lines.append({"text": text, "y": y_center, "box": box})
            
            lines.sort(key=lambda x: x["y"])
            
            current_table = []
            for i, line in enumerate(lines):
                if i > 0 and abs(line["y"] - lines[i-1]["y"]) > 30:
                    if len(current_table) > 1:
                        tables.append({"rows": current_table})
                    current_table = []
                current_table.append(line["text"])
            
            if len(current_table) > 1:
                tables.append({"rows": current_table})
        
        return tables

def extract_images_from_pdf(pdf_path: str) -> List[Dict[str, Any]]:
    images = _extract_images_doclayout(pdf_path)
    if images:
        return images
    return _extract_images_fallback(pdf_path)


def _extract_images_doclayout(pdf_path: str) -> List[Dict[str, Any]]:
    model = _get_doclayout_model()
    if model is None:
        return []

    import fitz
    import cv2
    import numpy as np

    images = []
    img_counter = 0
    extracted_regions = []
    device = "cuda:0" if _has_cuda() else "cpu"

    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        logger.warning(f"Failed to open PDF: {e}")
        return []

    try:
        for page_num in range(len(doc)):
            if len(images) >= MAX_EXTRACTED_IMAGES:
                break

            page = doc[page_num]
            pix = page.get_pixmap(dpi=200)
            img_data = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
            if pix.n == 4:
                img_data = cv2.cvtColor(img_data, cv2.COLOR_RGBA2BGR)
            elif pix.n == 1:
                img_data = cv2.cvtColor(img_data, cv2.COLOR_GRAY2BGR)

            try:
                det_res = model.predict(
                    img_data,
                    imgsz=1024,
                    conf=0.2,
                    device=device
                )

                for det in det_res:
                    if det.boxes is None or len(det.boxes) == 0:
                        continue
                    for box in det.boxes:
                        if len(images) >= MAX_EXTRACTED_IMAGES:
                            break

                        cls_id = int(box.cls[0])
                        cls_name = DOCLayout_CLASSES.get(cls_id, "unknown")

                        if cls_name not in ("figure", "table"):
                            continue

                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)

                        w = x2 - x1
                        h = y2 - y1
                        if w < 50 or h < 50:
                            continue

                        region_key = (page_num, x1 // 10, y1 // 10, x2 // 10, y2 // 10)
                        if region_key in extracted_regions:
                            continue
                        extracted_regions.append(region_key)

                        scale = 200 / 72
                        pdf_x1 = x1 / scale
                        pdf_y1 = y1 / scale
                        pdf_x2 = x2 / scale
                        pdf_y2 = y2 / scale

                        clip = fitz.Rect(pdf_x1, pdf_y1, pdf_x2, pdf_y2)
                        clip_pix = page.get_pixmap(clip=clip, dpi=150)

                        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                            temp_path = tmp.name
                        clip_pix.save(temp_path)

                        images.append({
                            "page": page_num + 1,
                            "index": img_counter,
                            "path": temp_path,
                            "width": clip_pix.width,
                            "height": clip_pix.height,
                            "type": cls_name
                        })
                        img_counter += 1
            except Exception as e:
                logger.warning(f"DocLayout detection failed on page {page_num + 1}: {e}")
                continue
    finally:
        doc.close()

    logger.info(f"DocLayout-YOLO extracted {len(images)} images from {pdf_path}")
    return images


def _extract_images_fallback(pdf_path: str) -> List[Dict[str, Any]]:
    import fitz
    images = []
    img_counter = 0

    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        logger.warning(f"Failed to open PDF: {e}")
        return []

    try:
        for page_num in range(len(doc)):
            page = doc[page_num]
            page_rect = page.rect
            page_area = page_rect.width * page_rect.height

            image_list = page.get_images()
            for img_index, img in enumerate(image_list):
                xref = img[0]
                base_image = doc.extract_image(xref)
                w, h = base_image["width"], base_image["height"]

                if w < 150 or h < 150:
                    continue
                if (w * h) < page_area * 0.05:
                    continue

                image_bytes = base_image["image"]
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                    temp_path = tmp.name
                with open(temp_path, "wb") as f:
                    f.write(image_bytes)

                images.append({
                    "page": page_num + 1,
                    "index": img_counter,
                    "path": temp_path,
                    "width": w,
                    "height": h,
                    "type": "embedded"
                })
                img_counter += 1

            try:
                drawings = page.get_drawings()
                rect_groups = []
                for d in drawings:
                    if d.get("type") == "re":
                        r = d.get("rect")
                        if r and hasattr(r, 'width') and r.width > 100 and r.height > 100:
                            if (r.width * r.height) > page_area * 0.08:
                                rect_groups.append(r)

                merged = []
                for r in rect_groups:
                    merged_flag = False
                    for i, m in enumerate(merged):
                        if r.intersects(m) or abs(r.y0 - m.y0) < 20:
                            merged[i] = r | m
                            merged_flag = True
                            break
                    if not merged_flag:
                        merged.append(r)

                for rect in merged:
                    if rect.width < 150 or rect.height < 150:
                        continue
                    try:
                        pix = page.get_pixmap(clip=rect, dpi=150)
                        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                            temp_path = tmp.name
                        pix.save(temp_path)
                        images.append({
                            "page": page_num + 1,
                            "index": img_counter,
                            "path": temp_path,
                            "width": pix.width,
                            "height": pix.height,
                            "type": "vector"
                        })
                        img_counter += 1
                    except Exception:
                        pass
            except Exception:
                pass
    finally:
        doc.close()

    return images
