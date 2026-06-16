# PaperMind 二次开发 - Web 可视化界面

基于 PaperMind 的交互式树状索引可视化工具，支持多模态内容展示。

## 功能特性

### 阶段一：Web 可视化界面
- 拖拽上传 PDF/Markdown 文件
- 一键生成树状索引
- D3.js 可视化展示
- 节点详情查看
- 统计信息展示

### 阶段二：性能优化
- 索引缓存机制（避免重复生成）
- 检索结果缓存
- 异步任务处理
- 并发控制

### 阶段三：多模态扩展
- OCR 文字识别（支持 Tesseract/PaddleOCR）
- PDF 图片提取
- 多模态索引关联
- 图片预览和缩放

## 快速开始

### 1. 安装依赖

```bash
cd webapp
pip install -r requirements.txt
```

### 2. 启动后端

```bash
uvicorn main:app --reload --port 8000
```

### 3. 访问界面

打开浏览器访问 `http://localhost:8000`

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/upload | 上传文档 |
| POST | /api/index | 生成索引 |
| GET | /api/structure/{filename} | 获取索引结构 |
| GET | /api/structures | 列出所有索引 |
| POST | /api/cache/clear | 清空缓存 |
| POST | /api/index/async | 异步生成索引 |
| GET | /api/tasks/{task_id} | 获取任务状态 |
| POST | /api/ocr/extract | OCR 文字识别 |
| POST | /api/pdf/extract-images | 提取 PDF 图片 |
| POST | /api/multimodal/merge | 合并多模态索引 |
| GET | /api/multimodal/images/{filename} | 获取多模态图片 |

## 技术栈

- 后端：FastAPI + Python
- 前端：HTML + D3.js
- 缓存：文件系统缓存
- OCR：Tesseract / PaddleOCR

## 项目结构

```
webapp/
├── main.py          # FastAPI 主应用
├── cache.py         # 缓存管理器
├── ocr.py           # OCR 处理器
├── multimodal.py    # 多模态索引
├── requirements.txt # 依赖
└── static/
    └── index.html   # 前端界面
```
