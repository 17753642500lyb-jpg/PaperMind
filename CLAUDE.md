# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

PaperMind is an LLM-powered hierarchical document indexing and visualization tool ("Vectorless RAG"). It parses PDF/Markdown documents using LLMs to detect TOC structures, build tree indexes, and provide AI Q&A — without a vector database. Forked from [PageIndex](https://github.com/PageIndex-Open/PageIndex). Documentation and UI are primarily in Chinese.

## Commands

### Backend (Python 3.10+)
```bash
# Install dependencies
pip install -r requirements.txt          # core library
pip install -r webapp/requirements.txt   # webapp (includes core)

# Run backend (port 8000)
cd webapp && uvicorn main:app --reload --port 8000

# Run tests
cd tests && python -m pytest                     # all tests
cd tests && python -m pytest test_utils.py       # single file
cd tests && python -m pytest test_utils.py::test_name  # single test

# CLI usage
python run_papermind.py <file.pdf|file.md> [--config config.yaml]
```

### Frontend (Node.js 18+, Vue 3 + Vite)
```bash
cd papermind-frontend
npm run dev      # dev server on port 3000 (proxies /api → :8000)
npm run build    # production build → dist/
npm run preview  # preview production build
```

### Windows one-click
`start.bat` launches both backend and frontend in separate windows. `stop.bat` kills them.

## Architecture

### Three-layer structure

1. **`papermind/`** — Core Python indexing engine (no web dependencies)
   - `page_index.py` — PDF indexing pipeline: TOC detection → tree building → verification/fix → summarization
   - `page_index_md.py` — Markdown indexing: regex header extraction → tree building → thinning
   - `utils.py` — LLM calls via LiteLLM, config loading, tree manipulation, PDF parsing
   - `client.py` — `PaperMindClient` high-level API with workspace persistence
   - `retrieve.py` — Document/structure/page content retrieval
   - `config.yaml` — Default model and indexing parameters

2. **`webapp/`** — FastAPI backend (20+ endpoints)
   - `main.py` — Document CRUD, AI Q&A (sync + SSE streaming), summaries, keywords, search, image extraction
   - `cache.py` — File-system cache with TTL and SHA256 keys
   - `ocr.py` — OCR (Tesseract/PaddleOCR) and image extraction (DocLayout-YOLO fallback)
   - `multimodal.py` — Associates images with tree nodes by page range

3. **`papermind-frontend/`** — Vue 3 SPA
   - `App.vue` — Root state management and view switching
   - Components: `TopNav`, `LeftSidebar`, `DocumentsPage`, `ChatPanel`, `TreeView` (D3.js), `RightDetail`, `CompareMode`
   - Vite dev server proxies `/api` and `/images` to `localhost:8000`

### Key patterns

- **LLM abstraction**: All LLM calls go through `litellm` via `llm_completion()`/`llm_acompletion()` in `papermind/utils.py`. Supports 9 providers (DeepSeek, Qwen, OpenAI, Anthropic, Google, etc.).
- **Credential isolation**: Per-request API keys use Python `contextvars` (`set_api_credentials()`), enabling multi-user scenarios.
- **No vector DB**: Retrieval is tree-structure-based, not similarity-based. The indexing pipeline builds a hierarchical tree of document sections with page mappings.
- **File-system storage**: All persistence is file-based — `./results/` for indexed documents, `./chat_history/` for conversations, `./cache_data/` for cache. No database.
- **Atomic writes**: Results and cache use temp-file + `os.replace()` for crash safety.
- **Tree manipulation**: `list_to_tree()` and `structure_to_list()` in utils convert between flat list and nested dict representations. Most LLM I/O uses flat lists; the frontend renders nested trees.

### Indexing pipeline flow (PDF)

`page_index_main()` → extract page text → `tree_parser()` → `check_toc()` → branch into one of three modes (`process_toc_with_page_numbers` / `process_toc_no_page_numbers` / `process_no_toc`) → `verify_toc()` → `fix_incorrect_toc()` → optional summarization → return tree

Large nodes exceeding page/token limits are recursively subdivided via `process_large_node_recursively()`.

## Conventions

- Python code follows PEP 8. No linter configured.
- Frontend uses Vue 3 Composition API (`<script setup>`) exclusively.
- Config merging: `papermind/config.yaml` provides defaults; user overrides passed as dict to `ConfigLoader`.
- The webapp serves the built frontend from `webapp/static/` in production; in dev, Vite handles the frontend and proxies API calls.
- Runtime directories (`cache_data/`, `cache_root/`, `chat_history/`, `images/`, `logs/`, `results/`, `uploads/`) are gitignored.
