# AI Image Analyzer 8900

基于 Ollama Vision Model 的图像分析服务，将图片上传后自动调用本地的 Ollama 视觉模型进行分析，返回详细的图像描述。

## 功能特性

- **Ollama 视觉模型支持**：调用本地部署的 Ollama 视觉模型（qwen3-vl:8b / qwen3-vl:30b）进行图像分析
- **动态配置**：通过配置文件实时调整模型和提示词，无需重启服务
- **智能格式转换**：自动将 AI 返回的 Markdown 符号（#、*）转换为换行符，输出更清晰
- **速率限制**：内置 AI 调用频率限制，防止过度调用（默认 120 秒间隔）
- **历史记录**：自动保存分析历史，最多保留 25 条记录
- **异步处理**：图片上传后立即返回，AI 分析在后台异步执行，不阻塞用户体验

## 项目结构

```
ai-image-analyzer-8900/
├── main.py              # Flask 主服务入口
├── screenshot.py      # 截图工具（可选）
├── requirements.txt   # Python 依赖
├── Dockerfile        # Docker 镜像配置
├── config/
│   ├── model.txt      # 当前使用的模型名称
│   └── prompt.txt    # 分析提示词
├── static/
│   └── app.js        # 前端 JavaScript
└── templates/
    └── index.html   # 前端 HTML 页面
```

## 快速开始

### 本地运行

```bash
pip install -r requirements.txt
python main.py
```

服务启动后访问 http://localhost:8900

### Docker 部署

```bash
docker build -t ai-image-analyzer .
docker run -d -p 8900:8900 -v ./data:/app/data ai-image-analyzer
```

## 配置文件说明

### config/model.txt

指定使用的 Ollama 视觉模型：

```
qwen3-vl:8b
```

可选值：
- `qwen3-vl:8b` - 较小模型，速度快
- `qwen3-vl:30b` - 较大模型，能力更强

### config/prompt.txt

自定义分析提示词，根据实际需求修改：

```
以最详尽的方式，描述这张图，我要拿来用comfyui生图。聚焦主体，忽略四周的水印、文字等。
```

## API 接口

### 1. 上传图片分析

```http
POST /api/image
Content-Type: multipart/form-data
```

请求参数：
- `file`：图片文件（支持 jpg、png）
- `replace_symbols`：是否转换符号（true/false，默认为 true）

响应示例：

```json
{
  "success": true,
  "filename": "1742289123.jpg",
  "description": "图片描述文本...",
  "model": "qwen3-vl:8b",
  "elapsed": 15.2,
  "timestamp": 1742289123,
  "ai_called": true,
  "cooldown": false,
  "cooldown_remaining": 0
}
```

### 2. 获取当前图片信息

```http
GET /api/current
```

响应示例：

```json
{
  "filename": "1742289123.jpg",
  "description": "图片描述文本...",
  "model": "qwen3-vl:8b",
  "elapsed": 15.2,
  "timestamp": 1742289123,
  "history": [...]
}
```

### 3. 获取/设置当前模型

```http
GET /api/model
```

```http
POST /api/model
Content-Type: application/json

{"model": "qwen3-vl:30b"}
```

### 4. 获取/设置提示词

提示词通过 `config/prompt.txt` 文件配置，修改后自动生效。

### 5. 获取/设置速率限制

```http
GET /api/rate_limit
```

```http
POST /api/rate_limit
Content-Type: application/json

{"rate_limit": 120}
```

### 6. 获取/设置符号转换

```http
GET /api/settings
```

```http
POST /api/settings
Content-Type: application/json

{"replace_symbols": true}
```

## 设计思路

### 1. 架构设计

本服务采用 Flask 轻量级 Web 框架，前端简洁原生实现，后端提供 RESTful API。整体架构分为三层：

- **Web 层**：Flask 处理 HTTP 请求/响应
- **业务层**：图片处理、AI 调用、历史记录管理
- **数据层**：文件系统存储配置和上传

### 2. 核心流程

```
用户上传图片 → 保存图片 → 检查速率限制
    ↓
>=120秒：立即调用 AI 模型 → 异步分析 → 返回结果
<120秒：返回冷却提示 → 前端显示倒计时
```

### 3. 配置热加载

模型名称和提示词通过配置文件存储，服务启动时读取，运行过程中动态读取，无需重启服务即可更新配置。

### 4. 速率限制机制

- 默认 120 秒间隔，防止 API 过载
- 上传图片时检查距离上次调用的时间差
- 在冷却期间只保存图片，不调用 AI，返回倒计时信息

### 5. 异步处理

图片上传立即返回（不等待 AI 分析完成），AI 分析在后台线程异步执行，通过轮询 `/api/current` 接口获取分析结果。

### 6. 符号转换

AI 模型返回的内容常包含 Markdown 符号（#、*），默认自动转换为换行符，使输出更易阅读。可通过 `replace_symbols` 参数控制。

## 环境要求

- Python 3.8+
- Ollama 服务运行中（默认地址：http://192.168.0.209:11434）
- 已下载 qwen3-vl 视觉模型

## 依赖

```
flask==3.0.0
pillow==10.1.0
requests==2.31.0
gunicorn==21.2.0
```

## 注意事项

1. 确保 Ollama 服务正常运行且已加载视觉模型
2. 首次使用建议修改 `config/prompt.txt` 中的提示词为适合你场景的内容
3. 速率限制默认 120 秒，如需调整可通过 API 或修改代码中的默认值
4. 图片会被保存到 `/app/data/uploads` 目录
5. 历史记录保存在 `/app/logs/history.json`