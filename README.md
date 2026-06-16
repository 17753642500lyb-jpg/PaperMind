# PaperMind — 智能文档索引与可视化工具

基于 LLM 驱动的层次化文档索引系统，支持 PDF/Markdown 解析、树状可视化、AI 问答、自动摘要和关键词提取。

> 本项目由 [PageIndex](https://github.com/PageIndex-Open/PageIndex) 改造而来，在其核心索引引擎基础上扩展了 Web 可视化界面、多模态支持、批量管理等功能。
>
> **Tang** · MIT License · 2025

---

## 项目背景

传统文档检索依赖关键词匹配或向量相似度，难以理解文档的层次结构和语义关系。PaperMind 通过 LLM 自动解析文档的目录结构，构建层次化树状索引，实现**无需向量数据库的语义检索**（Vectorless RAG）。

---

## 核心功能

| 功能 | 说明 |
|------|------|
| **文档解析** | 支持 PDF / Markdown，LLM 自动检测目录、提取层级结构 |
| **树状可视化** | D3.js 渲染层次索引树，支持缩放、拖拽、方向切换（TD/LR） |
| **AI 问答** | 基于文档内容的多轮对话，支持多文档路由、流式输出、上下文追问 |
| **聊天记录** | 后端持久化存储，支持分页加载历史消息 |
| **自动摘要** | 三种粒度：一句话 / 段落 / 详细 |
| **关键词提取** | LLM 提取核心关键词并计算权重（JSON 格式） |
| **文档库管理** | 卡片式展示所有已索引文档，显示节点数、大小、索引时间 |
| **批量操作** | 批量删除、批量重建索引 |
| **文档对比** | 并排对比两份文档的结构差异，高亮变更类型 |
| **图片提取** | DocLayout-YOLO 检测文档中的图片/表格，自动关联到对应章节 |
| **OCR 支持** | Tesseract / PaddleOCR 双引擎，从图片中提取文字 |
| **多模型支持** | 9 家供应商（DeepSeek/Qwen/GLM/Moonshot/Doubao/OpenAI/Anthropic/Google/Agnes），支持自定义端点 |
| **多语言界面** | 中文/英文切换，偏好本地持久化 |
| **暗色主题** | 明暗主题切换，偏好本地持久化 |
| **命令行工具** | 支持脚本化批量处理 |

---

## 技术栈

### 后端

| 技术 | 用途 |
|------|------|
| Python 3.10+ | 运行环境 |
| FastAPI | Web 框架，提供 REST API |
| LiteLLM | 统一 LLM 调用接口（支持 9+ 供应商） |
| PyPDF2 / PyMuPDF | PDF 文本提取 |
| DocLayout-YOLO | 文档版面分析，图片/表格检测（可选） |
| PyYAML | 配置文件解析 |

### 前端

| 技术 | 用途 |
|------|------|
| Vue 3 (Composition API) | 前端框架 |
| Vite | 构建工具与开发服务器 |
| D3.js | 树状图可视化 |
| marked + DOMPurify | Markdown 渲染（带 XSS 防护） |
| CSS Custom Properties | 主题系统（明暗切换） |

### 支持的 AI 模型供应商

| 供应商 | 默认模型 | 备注 |
|--------|----------|------|
| Agnes AI | agnes-2.0-flash | 默认，免费 |
| DeepSeek | deepseek-chat | |
| 通义千问 (Qwen) | qwen-plus | |
| 智谱 (GLM) | glm-4-flash | |
| Moonshot (Kimi) | moonshot-v1-8k | |
| 豆包 (Doubao) | doubao-1.5-pro-32k | |
| OpenAI | gpt-4o | |
| Anthropic | claude-sonnet-4-20250514 | |
| Google | gemini-2.0-flash | |

也支持自定义模型名称和 API 端点。

---

## 项目结构

```
PaperMind/
├── papermind/                    # 核心索引引擎
│   ├── __init__.py              # 包入口，导出核心 API
│   ├── page_index.py            # PDF 索引主逻辑（目录检测、树构建、验证、修复）
│   ├── page_index_md.py         # Markdown 索引（标题提取、树构建、裁剪）
│   ├── client.py                # PaperMindClient（索引 + 检索一体化 API）
│   ├── retrieve.py              # 文档检索（结构查询、页面内容获取）
│   ├── utils.py                 # 工具函数（LLM 调用、JSON 解析、配置加载）
│   └── config.yaml              # 默认配置
│
├── webapp/                       # FastAPI 后端服务
│   ├── main.py                  # API 路由（20+ 端点）
│   ├── cache.py                 # 文件缓存管理（TTL + 原子写入）
│   ├── ocr.py                   # OCR 处理（Tesseract / PaddleOCR）
│   ├── multimodal.py            # 多模态索引（图片关联到树节点）
│   └── requirements.txt         # 后端依赖
│
├── papermind-frontend/           # Vue 3 前端
│   ├── src/
│   │   ├── App.vue              # 主组件（状态管理、视图切换）
│   │   ├── components/
│   │   │   ├── TopNav.vue       # 顶部导航栏（视图切换、模型配置、导出）
│   │   │   ├── LeftSidebar.vue  # 左侧边栏（文件上传、搜索、历史）
│   │   │   ├── DocumentsPage.vue# 文档库（卡片网格、摘要/关键词、批量操作）
│   │   │   ├── ChatPanel.vue    # AI 问答（流式输出、多文档支持）
│   │   │   ├── TreeView.vue     # D3 树状图可视化
│   │   │   ├── RightDetail.vue  # 右侧节点详情面板
│   │   │   ├── CompareMode.vue  # 文档对比模式
│   │   │   └── StatusBar.vue    # 底部状态栏
│   │   └── utils/
│   │       ├── cache.js         # API 响应缓存
│   │       └── i18n.js          # 国际化（zh/en）
│   ├── package.json
│   └── vite.config.js           # Vite 配置（代理、端口）
│
├── examples/                     # 示例代码
│   ├── agentic_vectorless_rag_demo.py  # Agent RAG 演示
│   ├── documents/               # 示例文档及预计算结果
│   └── tutorials/               # 教程文档
│
├── cookbook/                      # Jupyter 教程
│   ├── agentic_retrieval.ipynb
│   ├── pageIndex_chat_quickstart.ipynb
│   ├── pageindex_RAG_simple.ipynb
│   └── vision_RAG_pageindex.ipynb
│
├── tests/                        # 测试套件
│   ├── test_utils.py            # 工具函数测试
│   ├── test_retrieve.py         # 检索功能测试
│   ├── test_cache.py            # 缓存管理测试
│   └── test_page_index_md.py    # Markdown 索引测试
│
├── run_papermind.py              # 命令行入口
├── start.bat                     # Windows 一键启动
├── stop.bat                      # Windows 停止服务
├── requirements.txt              # 核心依赖
├── LICENSE                       # MIT License
└── README.md
```

---

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- 至少一个 LLM API Key

### 1. 安装依赖

```bash
# 核心 Python 依赖
pip install -r requirements.txt

# 后端 Web 服务依赖
pip install -r webapp/requirements.txt

# 前端依赖
cd papermind-frontend && npm install
```

### 2. 配置 API Key

在项目根目录或 `webapp/` 目录下创建 `.env` 文件：

```bash
# 方式一：使用 DeepSeek（推荐，性价比高）
DEEPSEEK_API_KEY=your-api-key-here

# 方式二：使用 OpenAI
OPENAI_API_KEY=your-api-key-here

# 方式三：使用 Anthropic
ANTHROPIC_API_KEY=your-api-key-here

# 方式四：使用 Agnes AI（免费）
AGNES_API_KEY=your-api-key-here
```

也可以在应用界面右上角的设置中运行时配置 API Key 和模型。

### 3. 启动服务

**Windows 一键启动：**

```bash
start.bat
```

**手动启动：**

```bash
# 终端 1：启动后端（端口 8000）
cd webapp
uvicorn main:app --reload --port 8000

# 终端 2：启动前端（端口 3000）
cd papermind-frontend
npm run dev
```

**停止服务：**

```bash
stop.bat
```

### 4. 访问应用

浏览器打开 `http://localhost:3000`

---

## 使用指南

### 文档索引

1. 打开应用，默认进入文档库页面
2. 点击左侧"上传"区域，拖拽或选择 PDF/Markdown 文件
3. 点击"生成索引"按钮，等待 LLM 解析完成
4. 索引完成后自动跳转到问答页面

### AI 问答

1. 在问答页面输入问题
2. AI 基于文档内容回答，支持多轮追问
3. 回答中引用具体页码和章节
4. 支持多文档问答：在顶部文档选择器中勾选多篇文档
5. 聊天记录自动保存，支持向上滚动加载历史

### 文档库管理

- 卡片网格展示所有已索引文档（文件名、节点数、大小、索引时间）
- 点击卡片查看详情（摘要、关键词、内容预览）
- 点击"问答"按钮加载文档进入问答模式
- 点击"重新索引"按钮用新设置重建索引
- 点击"删除"按钮移除文档

### 批量操作

1. 点击顶部"批量操作"按钮进入选择模式
2. 勾选需要操作的文档（支持全选）
3. 使用工具栏进行批量删除或批量重建索引

### 树状图可视化

- 切换到"树状图"视图查看文档层次结构
- 滚轮缩放、拖拽平移
- 点击工具栏按钮切换方向（上→下 / 左→右）
- 点击节点查看详情和关联图片

### 文档对比

- 在左侧边栏点击"对比"按钮
- 选择要对比的文档
- 并排查看两份文档的结构差异，变更类型高亮显示

### 命令行使用

```bash
# 处理 PDF
python run_papermind.py --pdf_path document.pdf

# 处理 Markdown
python run_papermind.py --md_path document.md

# 自定义参数
python run_papermind.py --pdf_path doc.pdf \
  --model gpt-4o \
  --if-add-node-summary yes \
  --if-add-doc-description yes

# 输出结果保存在 ./results/ 目录
```

CLI 参数：

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--pdf_path` | PDF 文件路径 | - |
| `--md_path` | Markdown 文件路径 | - |
| `--model` | LLM 模型名称 | deepseek/deepseek-chat |
| `--toc-check-page-num` | 目录检测页数 | 20 |
| `--max-page-num-each-node` | 每节点最大页数 | 10 |
| `--max-token-num-each-node` | 每节点最大 token 数 | 20000 |
| `--if-add-node-id` | 添加节点 ID | yes |
| `--if-add-node-summary` | 添加节点摘要 | yes |
| `--if-add-doc-description` | 添加文档描述 | no |
| `--if-add-node-text` | 添加节点文本 | no |

---

## 配置说明

### 默认配置 (`papermind/config.yaml`)

```yaml
model: "deepseek/deepseek-chat"        # 默认 LLM 模型
retrieve_model: "deepseek/deepseek-chat" # 检索模型（默认同 model）
toc_check_page_num: 20                  # 目录检测页数
max_page_num_each_node: 10              # 每节点最大页数
max_token_num_each_node: 20000          # 每节点最大 token 数
if_add_node_id: "yes"                   # 是否添加节点 ID
if_add_node_summary: "yes"              # 是否添加节点摘要
if_add_doc_description: "no"            # 是否添加文档描述
if_add_node_text: "no"                  # 是否添加节点文本
```

### 环境变量

| 变量 | 说明 |
|------|------|
| `DEEPSEEK_API_KEY` | DeepSeek API Key |
| `OPENAI_API_KEY` | OpenAI API Key |
| `OPENAI_API_BASE` | OpenAI 兼容 API 端点 |
| `ANTHROPIC_API_KEY` | Anthropic API Key |
| `AGNES_API_KEY` | Agnes AI API Key |
| `CHATGPT_API_KEY` | ChatGPT API Key（OPENAI_API_KEY 的别名） |

### 前端配置 (`papermind-frontend/vite.config.js`)

- 开发服务器端口：3000
- API 代理：`/api` 和 `/images` 代理到 `http://localhost:8000`

---

## API 接口

### 健康检查

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查，返回 `{"status": "ok"}` |
| GET | `/api/providers` | 获取支持的 LLM 供应商配置 |

### 文档上传与索引

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| POST | `/api/upload` | `file: UploadFile` | 上传 PDF/Markdown 文件（最大 100MB） |
| POST | `/api/index` | `temp_path` (query), `IndexRequest` (body) | 同步生成索引 |
| POST | `/api/index/async` | `temp_path` (query), `IndexRequest` (body) | 异步生成索引，返回 task_id |
| GET | `/api/tasks/{task_id}` | `task_id: str` | 查询异步任务状态 |
| GET | `/api/tasks` | - | 列出所有任务 ID |

`IndexRequest` 参数：

```json
{
  "model": "deepseek/deepseek-chat",
  "api_key": "optional",
  "base_url": "optional",
  "toc_check_pages": 20,
  "max_pages_per_node": 10,
  "max_tokens_per_node": 20000,
  "add_node_id": true,
  "add_node_summary": true,
  "add_doc_description": false
}
```

### 结构管理

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| GET | `/api/structures` | - | 列出所有已索引文档 |
| GET | `/api/structure/{filename}` | `filename: str` | 获取文档结构 + 内容预览 |
| DELETE | `/api/structure/{name}` | `name: str` | 删除文档及上传文件 |
| POST | `/api/structure/{name}/reindex` | `name`, `model`, `api_key`, `base_url` | 重建索引 |

### 搜索

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| GET | `/api/search` | `q: str` | 全文搜索（标题+摘要），返回最多 20 条 |

### AI 功能

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| POST | `/api/qa` | `structure_filename`, `question`, `model`, `api_key`, `base_url`, `history` | AI 问答（支持多文档，逗号分隔） |
| POST | `/api/qa/stream` | 同上 | 流式 AI 问答（SSE） |
| POST | `/api/summary` | `structure_filename`, `granularity`, `model`, `api_key`, `base_url` | 生成摘要（granularity: one_line/paragraph/detailed） |
| POST | `/api/keywords` | `structure_filename`, `model`, `api_key`, `base_url` | 提取关键词（带权重） |

### 聊天记录

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| GET | `/api/chat/history/{doc_name}` | `doc_name`, `limit`, `offset` | 获取聊天历史（分页） |
| POST | `/api/chat/history/{doc_name}` | `doc_name`, `messages: list` | 保存聊天历史 |

### 图片与 OCR

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| POST | `/api/pdf/extract-images` | `file: UploadFile` | 从 PDF 提取图片/表格 |
| POST | `/api/ocr/extract` | `file: UploadFile`, `engine` | OCR 提取文字（engine: tesseract/paddleocr） |
| GET | `/api/images` | - | 列出所有提取的图片 |
| GET | `/api/images/{filename}` | `filename: str` | 获取图片文件 |
| POST | `/api/multimodal/merge` | `structure_filename`, `images_filename` | 将图片关联到树节点 |
| GET | `/api/multimodal/images/{structure_filename}` | `structure_filename` | 获取文档的关联图片 |

### 缓存

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/cache/clear` | 清除所有缓存 |

---

## 编程接口 (Python)

### PaperMindClient

```python
from papermind import PaperMindClient

client = PaperMindClient(workspace="./my_workspace")

# 索引文档
result = client.index("document.pdf", model="deepseek/deepseek-chat")

# 获取文档结构
structure = client.get_document("document.pdf")

# 获取页面内容
content = client.get_page_content("document.pdf", page_nums=[1, 2, 3])
```

### 直接调用

```python
from papermind import page_index_main
from papermind.utils import ConfigLoader

opt = ConfigLoader().load({'model': 'deepseek/deepseek-chat'})
result = page_index_main("document.pdf", opt)
# result = {'doc_name': '...', 'structure': {...}}
```

### Markdown 索引

```python
from papermind import md_to_tree

result = await md_to_tree(
    md_path="document.md",
    if_add_node_summary="yes",
    model="deepseek/deepseek-chat"
)
```

### Agent RAG 示例

```python
# 参见 examples/agentic_vectorless_rag_demo.py
# 使用 OpenAI Agents SDK 构建基于 PaperMind 的文档问答 Agent
```

---

## 项目亮点

1. **LLM 驱动的结构解析** — 不依赖固定规则，自适应各类文档格式
2. **多层次验证机制** — 目录检测 → 页码映射 → 标题验证 → 自动修复
3. **向量无关的 RAG** — 无需向量数据库，基于层次索引实现语义检索
4. **统一 LLM 接口** — 通过 LiteLLM 支持 9+ 模型供应商
5. **请求级凭证隔离** — 通过 contextvars 实现多用户 API Key 安全隔离
6. **原子缓存写入** — 文件缓存使用 temp + rename 模式，防止并发损坏
7. **并发 TOC 检测** — ThreadPoolExecutor 并行检测目录页，加速索引

---

## 测试

```bash
# 运行所有测试
cd tests
python -m pytest

# 运行单个测试文件
python -m pytest test_utils.py
python -m pytest test_cache.py
python -m pytest test_page_index_md.py
python -m pytest test_retrieve.py
```

测试覆盖范围：

| 测试文件 | 覆盖内容 |
|----------|----------|
| `test_utils.py` | JSON 提取、文件名清理、列表转树、节点 ID、token 计数 |
| `test_cache.py` | 缓存读写、TTL 过期、删除、文件缓存键 |
| `test_page_index_md.py` | Markdown 解析、节点提取、树构建 |
| `test_retrieve.py` | 页面解析、页数统计 |

---

## 常见问题

### Q: 启动后前端无法连接后端？

确保后端在 8000 端口运行，前端 vite.config.js 已配置代理。检查 `http://localhost:8000/api/health` 是否返回 `{"status": "ok"}`。

### Q: 索引过程中报错 "Max retries reached"？

通常是 API Key 无效或模型服务不可用。检查 `.env` 中的 API Key 是否正确，或在界面右上角设置中更换模型。

### Q: 支持哪些文件格式？

目前支持 PDF（`.pdf`）和 Markdown（`.md`、`.markdown`）。

### Q: 如何使用自定义 API 端点？

在界面右上角设置中填写 Base URL，或在 `.env` 中设置 `OPENAI_API_BASE`。适用于 OpenAI 兼容的私有部署模型。

### Q: 索引结果保存在哪里？

保存在项目根目录的 `./results/` 文件夹，以 `{filename}_structure.json` 格式存储。图片保存在 `./images/` 文件夹。

### Q: 如何更换默认模型？

编辑 `papermind/config.yaml` 中的 `model` 字段，或在界面右上角设置中切换。

### Q: 大文件索引很慢怎么办？

索引速度主要取决于 LLM 响应时间。可以：
- 使用响应更快的模型（如 DeepSeek）
- 减小 `toc_check_page_num`（目录检测页数）
- 减小 `max_page_num_each_node`（每节点最大页数）
- 使用异步索引接口 `/api/index/async`

### Q: `stop.bat` 会关闭其他 Python 程序吗？

当前版本的 `stop.bat` 使用 `taskkill /fi "IMAGENAME eq python.exe"` 会终止所有 Python 进程。建议手动关闭终端窗口，或改进脚本只终止特定进程。

---

## 贡献指南

欢迎贡献代码、报告问题或提出建议。

### 开发环境搭建

```bash
# 1. 克隆项目
git clone <repo-url>
cd PaperMind

# 2. 安装依赖
pip install -r requirements.txt
pip install -r webapp/requirements.txt
cd papermind-frontend && npm install && cd ..

# 3. 配置 .env
cp webapp/.env.example webapp/.env  # 编辑填入 API Key

# 4. 启动开发服务
start.bat
```

### 代码规范

- Python: 遵循 PEP 8，使用 `logging` 而非 `print()`
- Vue: 使用 Composition API (`<script setup>`)，组件名使用 PascalCase
- 提交信息: 使用中文或英文，格式为 `类型: 简短描述`（如 `修复: 流式输出卡顿`）

### 提交 Pull Request

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/your-feature`)
3. 提交更改
4. 推送到分支 (`git push origin feature/your-feature`)
5. 创建 Pull Request

---

## 致谢

- [LiteLLM](https://github.com/BerriAI/litellm) — 统一 LLM 调用接口
- [D3.js](https://d3js.org/) — 数据可视化
- [FastAPI](https://fastapi.tiangolo.com/) — 高性能 Web 框架
- [Vue 3](https://vuejs.org/) — 渐进式前端框架
- [DocLayout-YOLO](https://github.com/opendatalab/DocLayout-YOLO) — 文档版面分析

---

## 许可证

[MIT License](LICENSE) © 2025 Tang
