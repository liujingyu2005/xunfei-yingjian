# 本地 LLM 与 LangChain Agent 使用说明

本文档只描述当前项目自己的运行流程，不依赖 `Codes` 目录。

## 1. 目标

项目默认使用本地 Qwen 模型完成 RAG 问答：

```text
前端 QA 页面
  -> /api/qa-stream
  -> rag_pipeline/langchain_agent.py
  -> 本地 Milvus 检索
  -> 本地 Qwen OpenAI 兼容接口
```

## 2. 模型放置位置

默认路径：

```text
models/Qwen--Qwen2.5-1.5B-Instruct/snapshots/master/
```

完整权重文件必须叫：

```text
model.safetensors
```

如果文件名是：

```text
model.safetensors.incomplete
```

说明下载中断或未完成，需要重新下载或继续下载。

## 3. 关键配置

`.env` 推荐配置：

```env
RAG_QA_ENGINE=agent
LLM_API_KEY=local
LLM_BASE_URL=http://localhost:8001/v1
LLM_MODEL=local-model
LOCAL_LLM_PORT=8001
LOCAL_LLM_MODEL_ID=Qwen/Qwen2.5-1.5B-Instruct
LOCAL_LLM_MAX_NEW_TOKENS=256
AGENT_MAX_TOKENS=512
AGENT_LLM_TIMEOUT=120
AGENT_TEMPERATURE=0.2
```

`LOCAL_LLM_MAX_NEW_TOKENS` 是本地 LLM 单次生成的 token 上限，请求中的 `max_tokens` 会被裁剪到此值，防止 CPU 推理时间过长。

判断是否使用本地模型，看 `LLM_BASE_URL`：

- `http://localhost:8001/v1` 或 `http://127.0.0.1:8001/v1`：本地模型。
- 讯飞、DashScope、OpenAI 等公网地址：外部模型。

## 4. 启动

一键启动：

```powershell
.\start.bat
```

只启动本地 LLM：

```powershell
.\start-local-llm.bat
```

手动启动后端：

```powershell
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

手动启动本地 LLM：

```powershell
python -m api.local_llm_api
```

## 5. 验证

后端：

```text
http://127.0.0.1:8000/api/health
```

本地 LLM：

```text
http://127.0.0.1:8001/v1/models
```

前端：

```text
http://127.0.0.1:8000/
```

## 6. 性能优化

如果回答时间过长，优先调整：

```env
TOP_K_RECALL=10
TOP_N_RERANK=2
AGENT_MAX_TOKENS=256
LOCAL_LLM_MAX_NEW_TOKENS=256
```

本地 LLM 服务（`api.local_llm_api`）内置并发锁（`asyncio.Lock`），保证同一时刻只有一个推理请求在执行，避免模型状态竞争。推理通过 `asyncio.to_thread` 在后台线程执行，不阻塞 FastAPI 事件循环。

如果机器有 NVIDIA 显卡并且 PyTorch CUDA 可用，`api.local_llm_api` 会自动使用 GPU。否则会使用 CPU，速度会明显慢。

## 7. 视频渲染与 Agent 协同

视频生成流程依赖 Agent 能力：

1. Agent 从知识库中检索产品信息
2. 生成 SOP 文档（`rag_pipeline/sop_builder.py`）
3. 将 SOP 拆分为分镜脚本
4. 通过 Edge TTS 生成分镜旁白（edge-tts 不可用时回退到 Windows SAPI）
5. 使用 FFmpeg 合成为最终视频

视频脚本生成接口 `POST /api/video-script/generate` 接收与 Agent 问答相同的知识库上下文，确保视频内容与知识库一致。

## 8. Docker 部署

容器部署时，推荐把 `models` 和 `data` 挂载到容器内：

```powershell
docker build -t ai-voice-project .
docker run --rm -p 8000:8000 -p 8001:8001 `
  -v D:/ai_voice_project/models:/app/models `
  -v D:/ai_voice_project/data:/app/data `
  --env-file .env `
  ai-voice-project
```

容器启动后会先加载本地 Qwen，再启动后端。这样前端、后端、本地 LLM 都在同一个交付链路里。
