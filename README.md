# 本地 RAG 知识库问答与智能视频生成系统

这是一个面向本地知识库问答的项目，核心能力是把文档或网页内容入库，通过 BGE 向量检索、Milvus 存储、重排模型和本地 Qwen 大模型生成回答。同时支持基于知识库内容自动生成产品介绍视频。当前默认问答引擎为项目内置的 LangChain Agent。

## 当前状态

- 后端：FastAPI，入口为 `api.main:app`。
- 前端：Vue 3 + Vite，构建产物由后端托管。
- 向量库：默认使用 `data/milvus.db` 的 Milvus Lite，本地运行无需 Docker。
- 本地 LLM：默认使用项目 `models` 目录中的 Qwen 快照，通过 `api.local_llm_api` 提供 OpenAI 兼容接口，支持并发锁和 token 上限裁剪。
- Agent：运行代码位于 `rag_pipeline/langchain_agent.py`，流式问答逐步输出推理过程。
- 视频渲染：支持基于 SOP 脚本的分镜生成、TTS 配音（Edge TTS + Windows SAPI 兜底）、字幕生成和 FFmpeg 合成，素材支持图片和视频。

## 目录说明

```text
ai_voice_project/
├─ api/                         # FastAPI 后端与本地 LLM 服务
├─ rag_pipeline/                # RAG 入库、检索、重排、问答、Agent、视频渲染
├─ frontend/                    # Vue 前端
├─ data/                        # 本地数据目录，运行时生成内容默认不上传
│   ├─ raw/                     # 用户上传原始文件
│   ├─ markdown/                # 转换后的 Markdown
│   ├─ chunks/                  # 分块缓存
│   ├─ milvus.db                # Milvus Lite 向量库
│   ├─ video_jobs/              # 视频渲染任务工作目录
│   ├─ video_outputs/           # 视频最终输出（MP4）
│   ├─ video_scripts/            # 视频脚本 JSON
│   ├─ video_tts/               # TTS 配音轨道（MP3）
│   ├─ video_subtitles/         # 字幕文件（SRT）
│   └─ video_assets/            # 视频素材（上传的图片/视频）
├─ docs/                        # 项目文档
├─ materials/                   # 可入库的示例知识库材料
│   └─ images/                  # 从材料中爬取的产品图片素材
├─ models/                      # 本地大模型目录，已被 Git 忽略
├─ report/                      # 日报、周报等报告
├─ tools/                       # 辅助脚本（报告填充、环境检查、笔记）
├─ start.bat                    # 一键启动后端、前端构建和本地 LLM
├─ start-local-llm.bat          # 只启动本地 LLM
├─ start-docker.bat             # Docker 一键启动
├─ Dockerfile                   # 容器镜像构建
├─ docker-compose.yml          # Docker Compose 编排
└─ docker-entrypoint.sh         # 容器入口脚本
```

## 环境准备

### Python

建议使用现有 Conda 环境：

```powershell
conda activate ai_voice
pip install -r requirements.txt
```

如果不使用 Conda，也可以使用 Python 3.10+ 的虚拟环境，但需要保证运行 `python -m uvicorn api.main:app` 时依赖完整。

### 前端

```powershell
cd frontend
npm install
npm run build
```

`frontend/node_modules` 只保留在本地，不应提交到 GitHub。

### 环境变量

复制模板：

```powershell
copy .env.example .env
```

关键配置：

```env
RAG_QA_ENGINE=agent
LLM_API_KEY=local
LLM_BASE_URL=http://localhost:8001/v1
LLM_MODEL=local-model
RAG_MILVUS_URI=data/milvus.db
```

如果要使用 URL 入库，需要在 `.env` 中填写 `MINERU_API_KEY`。不要把 `.env` 上传到 GitHub。

## 本地 Qwen 模型

默认模型 ID：

```text
Qwen/Qwen2.5-1.5B-Instruct
```

默认本地位置：

```text
models/Qwen--Qwen2.5-1.5B-Instruct/snapshots/master/
```

该目录至少应包含：

```text
config.json
generation_config.json
tokenizer.json
tokenizer_config.json
model.safetensors
```

如果只有 `model.safetensors.incomplete`，说明模型未下载完整，本地 LLM 无法真正启动。完整模型到位后，`start.bat` 会自动尝试启动本地 LLM 服务。

## 启动方式

推荐直接运行：

```powershell
.\start.bat
```

它会执行：

1. 检查 Python 环境。
2. 检查并安装前端依赖。
3. 构建前端。
4. 如果本地 Qwen 模型完整，启动本地 LLM 服务。
5. 启动后端并打开浏览器。

访问地址：

```text
http://127.0.0.1:8000/
```

只启动本地 LLM：

```powershell
.\start-local-llm.bat
```

本地 LLM 地址：

```text
http://127.0.0.1:8001/v1
```

## Docker 部署

这个项目可以用一个容器同时运行本地 Qwen、FastAPI 后端和已构建好的前端页面。镜像不会打包本地模型，模型和运行数据需要挂载进容器。

构建镜像：

```powershell
docker build -t ai-voice-project .
```

运行容器：

```powershell
docker run --rm -p 8000:8000 -p 8001:8001 `
  -v D:/ai_voice_project/models:/app/models `
  -v D:/ai_voice_project/data:/app/data `
  --env-file .env `
  ai-voice-project
```

如果你想让 Milvus 独立部署，可以先启动 [docker-compose.milvus.yml](D:/ai_voice_project/docker-compose.milvus.yml)，再把 `RAG_MILVUS_URI` 改成 `http://localhost:19530`。

## 主要接口

| 功能 | 接口 |
| --- | --- |
| 健康检查 | `GET /api/health` |
| 统计信息 | `GET /api/stats` |
| 检索测试 | `POST /api/search` |
| 普通问答 | `POST /api/qa` |
| 流式问答 | `POST /api/qa-stream` |
| Agent 问答 | `POST /api/agent` |
| 文件入库 | `POST /api/ingest` |
| URL 入库 | `POST /api/ingest-url` |
| 文档列表 | `GET /api/documents` |
| 删除文档 | `DELETE /api/documents/{source}` |
| 重建索引 | `POST /api/rebuild` |
| 视频脚本生成 | `POST /api/video-script/generate` |
| 视频渲染任务创建 | `POST /api/video-render/jobs` |
| 渲染任务状态 | `GET /api/video-render/jobs/{job_id}` |
| 素材状态查询 | `GET /api/video-render/jobs/{job_id}/assets` |
| 素材上传 | `POST /api/video-render/jobs/{job_id}/assets/upload` |
| 重新渲染 | `POST /api/video-render/jobs/{job_id}/render` |
| 预览页面 | `GET /api/video-render/jobs/{job_id}/preview` |

## 问答链路

```text
用户问题
  -> LangChain Agent
  -> Milvus 向量检索
  -> BGE Reranker 重排
  -> 本地 Qwen OpenAI 兼容接口
  -> 返回答案、来源片段、推理/工具调用步骤
```

前端问答页会把对话历史保存到浏览器本地存储，切换页面后不会丢失。推理过程默认折叠，避免占用太多页面空间。

## 视频生成链路

```text
知识库内容
  -> SOP 生成 (sop_builder.py)
  -> 分镜脚本 (video_render.py)
  -> 素材匹配 (materials/images/{product}/)
  -> TTS 配音 (video_tts.py, edge-tts)
  -> 字幕生成 (SRT)
  -> FFmpeg 合成
  -> MP4 输出 (data/video_outputs/)
```

视频渲染特性：

- **SOP 驱动**：基于知识库内容生成产品介绍 SOP 文档，自动拆分为分镜脚本
- **TTS 配音**：优先使用微软 Edge TTS（`edge-tts`）生成中文旁白，默认音色 `zh-CN-XiaoxiaoNeural`；edge-tts 不可用时自动回退到 Windows SAPI 本机语音生成 WAV 音频
- **字幕自动生成**：每个分镜的语音文本自动生成 SRT 字幕
- **素材管理**：支持上传产品图片（`.jpg/.jpeg/.png/.webp`）和视频（`.mp4/.mov/.webm` 等）作为分镜素材，支持子目录查找；按产品名归类存放在 `materials/images/`
- **预览与下载**：生成预览 GIF + HTML 预览页 + 最终 MP4 文件
- **FFmpeg 合成**：视频画面、TTS 音轨、字幕通过 FFmpeg 合成为最终视频，图片素材自动转为定长视频段

依赖要求：

- `edge-tts`：TTS 配音功能（可选），未安装时自动回退到 Windows SAPI 本机语音
- `ffmpeg`：视频合成必需，需在系统 PATH 中可用
- `Pillow`：WebP 图片自动转换

## 入库链路

```text
文件或 URL
  -> Markdown
  -> 分块
  -> BGE 向量化
  -> Milvus Lite
  -> 检索与问答可用
```

文件入库支持 Markdown、PDF、Word 等格式。非 Markdown 文件和 URL 解析依赖 MinerU 配置。

## 常见问题

### 前端无法连接

优先确认后端是否启动：

```text
http://127.0.0.1:8000/api/health
```

如果健康检查打不开，查看 `start.bat` 启动的后端窗口错误。

### 本地 LLM 思考时间很长

常见原因：

- CPU 推理速度慢。
- 首次加载模型需要时间。
- `AGENT_MAX_TOKENS` 设置过大。
- 检索召回和重排数量过大。

推荐默认值：

```env
TOP_K_RECALL=20
TOP_N_RERANK=3
AGENT_MAX_TOKENS=512
AGENT_LLM_TIMEOUT=120
```

如果机器性能有限，可以把 `AGENT_MAX_TOKENS` 调到 `256`。

### 现在用的是本地模型还是外部模型

默认配置下使用本地模型：

```env
LLM_BASE_URL=http://localhost:8001/v1
LLM_MODEL=local-model
```

如果你把 `.env` 改成讯飞星火、DashScope 或其他地址，才会走外部模型。

### 文件或 URL 入库服务器错误

优先检查：

- `.env` 是否有有效 `MINERU_API_KEY`。
- `data/` 目录是否可写。
- Milvus Lite 数据库是否被另一个进程占用。
- 非 Markdown 文件是否超出 MinerU 支持范围。

### 检索测试服务器错误

优先检查：

- BGE 模型是否能加载。
- `data/milvus.db` 是否存在且未损坏。
- 是否已经至少入库过一份文档。

## GitHub 上传注意事项

以下内容不应上传：

- `.env`
- `models/`
- `frontend/node_modules/`
- `data/milvus.db`
- `data/raw/*`
- `data/chunks/*`
- `data/markdown/*`
- `data/video_jobs/*`
- `data/video_outputs/*`
- `data/video_scripts/*`
- `data/video_tts/*`
- `data/video_subtitles/*`
- `data/video_assets/*`
- `materials/images/`
- 临时日志和缓存

仓库只应保存源码、文档、启动脚本、配置模板和少量示例材料。
## Docker 部署入口

主 README 只保留最简入口，完整 Docker 启动细节见：

- [docs/docker-deployment.md](/D:/ai_voice_project/docs/docker-deployment.md)
- [docker-compose.yml](/D:/ai_voice_project/docker-compose.yml)
- [start-docker.bat](/D:/ai_voice_project/start-docker.bat)
