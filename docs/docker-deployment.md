# Docker 部署说明

这份说明只描述当前项目自己的 Docker 启动方式。

## 1. 作用

`docker-compose.yml` 会构建一个容器，同时启动：

- 本地 Qwen OpenAI 兼容接口
- FastAPI 后端
- 已构建好的 Vue 前端静态页面
- 视频渲染流水线（SOP 生成、TTS 配音、FFmpeg 合成）

模型权重不打包进镜像，必须从宿主机挂载进容器。

视频渲染依赖：

- `edge-tts`：TTS 配音（已在 requirements.txt 中）
- FFmpeg：视频合成，需在容器内可用（Dockerfile 中已安装）

## 2. 前提

- 已安装 Docker Desktop
- 项目根目录下存在 `models/`
- 项目根目录下存在 `data/`

推荐的本地模型目录：

```text
models/Qwen--Qwen2.5-1.5B-Instruct/snapshots/master/
```

如果你是从 ModelScope 缓存复制过来的，也兼容：

```text
models/models/Qwen--Qwen2.5-1.5B-Instruct/snapshots/master/
```

## 3. 启动

在项目根目录执行：

```powershell
docker compose up --build
```

Windows 下也可以直接运行：

```powershell
start-docker.bat
```

## 4. 访问地址

- 前端：`http://127.0.0.1:8000/`
- 后端健康检查：`http://127.0.0.1:8000/api/health`
- 本地 LLM：`http://127.0.0.1:8001/v1/models`

## 5. 常见问题

- 如果容器提示找不到 Qwen 模型，先检查 `models/` 是否挂载到了容器内。
- 如果 `model.safetensors` 不存在，但有 `model.safetensors.incomplete`，说明模型没有下载完整。
- 如果你把整个 ModelScope 缓存目录直接拷贝到了项目里，容器也会检查 `models/models/...` 这层嵌套路径。
