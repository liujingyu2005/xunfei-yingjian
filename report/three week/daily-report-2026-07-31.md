# 2026-07-31 工作日报

## 完成内容

1. **视频渲染支持图片素材**：扩展 `video_render.py` 的素材类型，新增 `.jpg/.jpeg/.png/.webp` 图片格式支持；FFmpeg 对图片分镜使用 `-loop 1 -t duration` 生成定长视频段，并添加 `setsar=1,format=yuv420p` 滤镜提升播放兼容性；素材查找支持子目录递归匹配（如 `images/` 子目录），上传图片时自动保留图片扩展名。

2. **TTS 增加 Windows SAPI 兜底引擎**：`video_tts.py` 在 edge-tts 不可用或生成失败时，自动回退到 Windows SAPI（PowerShell + `SAPI.SpVoice` COM 对象）生成 WAV 音频；`tts_available()` 现在检测 edge-tts 或 powershell 任一可用即返回 True；新增 `tts_engine` 和 `tts_fallback_used` 状态字段，前端可显示当前 TTS 引擎类型。

3. **前端 QA 页面增强**：`QA.vue` 新增对话删除功能，可删除单轮或连续的问答对，删除前弹出确认框；新增 180 秒请求超时（AbortController），超时与一般错误区分提示；UI 字体从 14px 提升到 16px，头像从 40px 提升到 44px，气泡宽度从 70% 扩展到 78%，改善可读性。

4. **前端视频脚本页面更新**：`VideoScript.vue` 素材上传组件接受图片格式，新增 TTS 引擎类型标签和兜底提示标签。

5. **文件重组与索引**：将 `fill_weekly_report.py`、`hello.py`、`test_ingest.md` 分别迁移到 `tools/reporting/`、`tools/scratch/`、`tools/notes/`，新增 `tools/README.md` 索引；新增 `report/README.md` 索引；删除根目录 `需求说明.md` 和 `项目源码及部署说明.md`（内容已整合到 README 和 docs/）。

## 问题修复

1. **LLM 并发安全**：`local_llm_api.py` 添加 `asyncio.Lock` 防止多请求并发推理导致模型状态竞争；将同步推理提取为 `_run_chat_completion` 并用 `asyncio.to_thread` 包装，避免阻塞 FastAPI 事件循环。

2. **LLM 生成超时阻塞**：新增 `LOCAL_LLM_MAX_NEW_TOKENS` 环境变量（默认 256），对请求的 `max_tokens` 做上限裁剪，防止单次推理时间过长。

3. **Agent 流式问答假流式问题**：`langchain_agent.py` 的 `ask_stream` 从"先调用 `ask()` 再一次性输出全部 trace"重写为真正的流式实现，每个步骤（检索、重排、生成）完成后立即 yield trace 事件，用户可实时看到推理过程。

4. **LLM 失败时重复阻塞**：LangChain 生成链路失败时，不再重复调用同一条 LLM 链路（会导致二次超时），改为直接返回检索到的上下文摘要。

5. **前端静态资源 404**：`api/main.py` 新增 `/assets/{asset_path:path}` 显式路由，带路径穿越防护，修复前端构建产物加载问题。

## 技术优化

1. **FFmpeg 错误诊断**：`video_render.py` 在 `CalledProcessError` 时记录完整命令、stdout、stderr 到日志文件，并提取最后 8 行错误信息返回给调用方，便于排查渲染失败原因。

2. **素材匹配灵活性**：`video_render.py` 新增 `_asset_matches_expected`、`_find_asset_file`、`_iter_asset_files` 三个辅助函数，支持按文件名或文件 stem 匹配预期素材，支持递归子目录查找。

3. **Schema 字段补全**：`api/schemas.py` 的 `VideoRenderJobResponse` 和 `VideoAssetStatusResponse` 新增 `tts_engine` 和 `tts_fallback_used` 字段，保证前端可获取 TTS 引擎状态。

## 进行中工作

1. 项目文档更新：README.md 和 docs/ 目录文档需同步反映本次图片素材支持、TTS 兜底引擎、流式 Agent 重写等变更。

## 遗留变更

以下项目存在超过 3 天未提交的变更，请确认是否需要处理：

1. ai_voice_project（5 个文件）

## 遇到的问题

暂无明确记录。

## 明日计划

暂无明确计划。
