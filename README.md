# 本地 RAG 知识库问答系统

这是一个面向本地知识库问答的项目，核心能力是把文档或网页内容入库，通过 BGE 向量检索、Milvus 存储、重排模型和本地 Qwen 大模型生成回答。当前默认问答引擎为项目内置的 LangChain Agent。

## 当前状态

- 后端：FastAPI，入口为 `api.main:app`。
- 前端：Vue 3 + Vite，构建产物由后端托管。
- 向量库：默认使用 `data/milvus.db` 的 Milvus Lite，本地运行无需 Docker。
- 本地 LLM：默认使用项目 `models` 目录中的 Qwen 快照，通过 `api.local_llm_api` 提供 OpenAI 兼容接口。
- Agent：运行代码位于 `rag_pipeline/langchain_agent.py`，不依赖 `Codes`。
- `Codes`：保留在仓库中作为学习和参考资料，不参与项目启动、入库、检索、问答流程。

## 目录说明

```text
ai_voice_project/
├─ api/                         # FastAPI 后端与本地 LLM 服务
├─ rag_pipeline/                # RAG 入库、检索、重排、问答、Agent
├─ frontend/                    # Vue 前端
├─ data/                        # 本地数据目录，运行时生成内容默认不上传
├─ docs/                        # 项目文档
├─ materials/                   # 可入库的示例知识库材料
├─ models/                      # 本地大模型目录，已被 Git 忽略
├─ report/                      # 日报、周报等报告
├─ Codes/                       # 参考代码/教程，不参与运行
├─ start.bat                    # 一键启动后端、前端构建和本地 LLM
└─ start-local-llm.bat          # 只启动本地 LLM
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
- 临时日志和缓存

仓库只应保存源码、文档、启动脚本、配置模板和少量示例材料。
