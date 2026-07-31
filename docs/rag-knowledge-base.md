# RAG 知识库构建与运行说明

本文档说明项目当前的 RAG 入库、检索、问答和 Agent 运行链路。

## 1. 总体架构

```mermaid
flowchart LR
  A[文件或 URL] --> B[Markdown 转换]
  B --> C[结构化分块]
  C --> D[BGE 向量化]
  D --> E[Milvus Lite]
  E --> F[向量召回]
  F --> G[BGE Reranker]
  G --> H[LangChain Agent]
  H --> I[本地 Qwen LLM]
  I --> J[答案与来源]
```

当前默认目标是本地运行：

- 向量库使用 Milvus Lite。
- 问答默认走 LangChain Agent。
- 生成模型默认走本地 Qwen OpenAI 兼容服务。
- `Codes` 目录不参与运行，只作为参考资料保留。

## 2. 入库流程

### 2.1 文件入库

接口：

```text
POST /api/ingest
```

流程：

1. 前端上传文件。
2. 后端保存到 `data/raw`。
3. Markdown 文件直接进入分块。
4. PDF、Word 等文件通过 MinerU 转成 Markdown。
5. `rag_pipeline/chunking.py` 按标题和长度分块。
6. `rag_pipeline/embed_bge.py` 生成 1024 维向量。
7. `rag_pipeline/store_milvus.py` 写入 Milvus。

### 2.2 URL 入库

接口：

```text
POST /api/ingest-url
```

URL 入库依赖 MinerU 或网页转换能力。使用前必须在 `.env` 中配置：

```env
MINERU_API_KEY=你的Token
MINERU_BASE_URL=https://mineru.net/api/v4
MINERU_MODEL_VERSION=vlm
```

### 2.3 批量入库

命令行方式：

```powershell
python -m rag_pipeline.pipeline --input data/markdown
```

适合把 `materials` 中的 Markdown 示例材料批量导入知识库。

## 3. 检索流程

接口：

```text
POST /api/search
```

默认参数：

```env
TOP_K_RECALL=20
TOP_N_RERANK=3
QUERY_STRATEGY=none
```

检索步骤：

1. 使用 BGE 对问题编码。
2. 在 Milvus 中按向量相似度召回 `top_k` 个片段。
3. 可选使用 BGE Reranker 重排。
4. 返回来源、标题路径、片段内容和相似度。

## 4. 问答流程

接口：

```text
POST /api/qa
POST /api/qa-stream
POST /api/agent
```

默认配置：

```env
RAG_QA_ENGINE=agent
LLM_API_KEY=local
LLM_BASE_URL=http://localhost:8001/v1
LLM_MODEL=local-model
```

链路：

```text
问题 -> Agent 规划 -> 知识库检索 -> 重排 -> 构建上下文 -> 本地 Qwen 生成 -> 返回答案
```

如果要临时绕过 Agent，可以在请求中传：

```json
{
  "query": "你的问题",
  "use_agent": false
}
```

## 5. 本地模型目录

本地 Qwen 默认路径：

```text
models/Qwen--Qwen2.5-1.5B-Instruct/snapshots/master/
```

必要文件：

```text
config.json
generation_config.json
tokenizer.json
tokenizer_config.json
model.safetensors
```

`model.safetensors.incomplete` 代表下载未完成，不能当作完整权重使用。

本地 LLM 启动入口：

```powershell
python -m api.local_llm_api
```

服务地址：

```text
http://127.0.0.1:8001/v1
```

## 6. 数据目录与 Git 管理

运行时数据默认不上传 GitHub：

| 路径 | 说明 |
| --- | --- |
| `models/` | 本地模型权重 |
| `data/raw/` | 用户上传原始文件 |
| `data/markdown/` | 转换后的 Markdown |
| `data/chunks/` | 分块缓存 |
| `data/milvus.db` | Milvus Lite 数据库 |
| `frontend/node_modules/` | 前端依赖 |

这些内容可以在本机保留，但不应进入远程仓库。

## 7. 常见故障定位

### 7.1 后端启动失败

检查：

- Python 是否来自 `ai_voice` 环境。
- 依赖是否安装完整。
- 端口 `8000` 是否被占用。
- `.env` 是否存在明显错误。

### 7.2 本地 LLM 启动失败

检查：

- `models/Qwen--Qwen2.5-1.5B-Instruct/snapshots/master/model.safetensors` 是否存在。
- 机器内存是否足够加载模型。
- `transformers`、`torch` 是否安装。

### 7.3 入库失败

检查：

- `data` 目录是否可写。
- PDF、Word 或 URL 入库是否已配置 MinerU Token。
- Milvus Lite 数据库是否被旧进程占用。

### 7.4 检索失败

检查：

- 是否已经完成入库。
- BGE 模型是否能加载。
- `RAG_MILVUS_URI` 是否指向正确数据库。

### 7.5 回答慢

可以降低：

```env
TOP_K_RECALL=10
TOP_N_RERANK=2
AGENT_MAX_TOKENS=256
```

如果使用 CPU 推理，本地 Qwen 的首次回答会明显慢于云端模型，这是正常现象。

## 8. Docker 交付

项目提供了单容器交付方式：

- 容器内启动本地 Qwen 服务。
- 容器内启动 FastAPI 后端。
- 后端自动托管前端构建产物。
- `models` 和 `data` 通过宿主机卷挂载持久化。
- 视频渲染目录（`video_jobs`、`video_outputs`、`video_tts`、`video_subtitles`、`video_assets`）自动创建。

构建与运行：

```powershell
docker build -t ai-voice-project .
docker run --rm -p 8000:8000 -p 8001:8001 `
  -v D:/ai_voice_project/models:/app/models `
  -v D:/ai_voice_project/data:/app/data `
  --env-file .env `
  ai-voice-project
```

如果你改用独立 Milvus 服务器，再把 `RAG_MILVUS_URI` 切到 `http://localhost:19530` 即可。

## 9. 视频生成流水线

基于知识库内容，系统可以自动生成产品介绍视频：

```text
知识库检索
  -> SOP 生成 (rag_pipeline/sop_builder.py)
  -> 分镜脚本 (rag_pipeline/video_render.py)
  -> 素材匹配 (materials/images/{product}/)
  -> TTS 配音 (rag_pipeline/video_tts.py)
  -> 字幕生成
  -> FFmpeg 合成 MP4
```

核心接口：

| 功能 | 接口 |
| --- | --- |
| 生成视频脚本 | `POST /api/video-script/generate` |
| 创建渲染任务 | `POST /api/video-render/jobs` |
| 查询渲染状态 | `GET /api/video-render/jobs/{job_id}` |
| 上传视频素材 | `POST /api/video-render/jobs/{job_id}/assets/upload` |
| 重新渲染 | `POST /api/video-render/jobs/{job_id}/render` |
| 预览页 | `GET /api/video-render/jobs/{job_id}/preview` |

关键依赖：

- `edge-tts`：TTS 配音（微软 Edge TTS 服务，免费无需 API Key），不可用时自动回退到 Windows SAPI 本机语音
- `ffmpeg`：视频合成
- `Pillow`：图片格式转换

素材支持：

- 视频格式：`.mp4`、`.mov`、`.m4v`、`.avi`、`.webm`、`.mkv`
- 图片格式：`.jpg`、`.jpeg`、`.png`、`.webp`（FFmpeg 自动转为定长视频段）
- 素材可放在任务资产目录根目录或 `images/` 子目录，系统递归查找匹配

TTS 兜底机制：

- 优先使用 edge-tts 生成 MP3 音频
- edge-tts 未安装或生成失败时，自动调用 Windows SAPI（PowerShell + `SAPI.SpVoice`）生成 WAV 音频
- 前端通过 `tts_engine` 字段显示当前引擎（`edge_tts` 或 `windows_sapi`），`tts_fallback_used` 标识是否使用了兜底
