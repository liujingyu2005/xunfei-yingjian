# 2026-07-17 工作日报

## 完成内容

1. **模型迁移至项目目录**：将 BGE 模型（`BAAI/bge-large-zh-v1.5`、`BAAI/bge-reranker-large`）从 C 盘缓存迁移至 `D:\ai_voice_project\models\`，实现项目自包含，不依赖系统缓存
2. **模型路径统一管理**：新增 `rag_pipeline/model_paths.py`，统一解析本地模型快照路径，支持优先读取项目内本地模型
3. **查询变换策略模块**：新增 `rag_pipeline/query_transform.py`，实现 HyDE、Query Rewrite、Multi-Query Expansion 三种检索策略及 RRF 结果合并
4. **启动脚本重构**：重做 `start.bat` 和 `start-local-llm.bat`，使用 `ai_voice` conda 环境一键启动前端构建、后端服务和本地 LLM API
5. **目录结构整理**：清理 `models/models` 嵌套目录，统一为标准结构：`models/BAAI--bge-large-zh-v1.5`、`models/BAAI--bge-reranker-large`、`models/Qwen--Qwen2.5-1.5B`、`models/Qwen--Qwen2.5-1.5B-Instruct`
6. **C 盘残留清理**：删除 `C:\Users\888888\.cache\modelscope\models\` 下的 BGE 模型缓存及回收站中的残留文件
7. **本地 LLM 脚本修复**：修复 `Codes/00-model-download/` 目录下 `llm_chat.py`、`local_llm_api.py`、`_bootstrap.py` 的启动路径问题，添加 `sys.path` 处理；修复 `chat_with_text()` 函数中 `start_time` 变量作用域问题；优化模型加载方式，按机器能力自动选择 dtype 和 device

## 问题修复

1. **模块导入问题**：修复 `Codes/00-model-download/` 脚本的 `No module named 'rag_pipeline'` 错误，添加 `sys.path` 处理
2. **聊天脚本 bug**：修复 `chat_with_text()` 函数中 `start_time` 变量作用域问题，改为函数内部计算耗时
3. **本地 LLM 加载问题**：将模型加载方式改为按机器能力自动选择 dtype 和 device，支持 CPU 运行，避免直接硬用 `float16`

## 技术优化

1. **模型加载策略优化**：`rag_pipeline/embed_bge.py`、`rag_pipeline/qa.py` 均改为优先使用项目内本地模型快照
2. **本地 LLM 端口调整**：将本地 LLM API 端口改为默认 `8001`，与后端服务 `8000` 端口区分
3. **配置文件更新**：更新 `.env.example` 配置示例，同步最新的模型路径和端口配置
4. **RAG 检索增强**：`rag_pipeline/qa.py` 新增对话历史上下文注入、查询变换策略（HyDE/Rewrite/Multi-Query）、流式推理过程展示；`api/main.py` 新增 `/api/qa-stream` 流式 API 端点；`frontend/src/views/QA.vue` 重构为流式接收并展示推理过程
5. **配置扩展**：`rag_pipeline/config.py` 新增 `QUERY_STRATEGY`、`MULTI_QUERY_COUNT` 等检索策略配置项

## 进行中工作

1. 新增知识库文档（`data/raw/` 目录下5个产品文档：T2说明书、AI词典笔P30Pro、智能办公本Air3Pro、智能离线翻译器、科大讯飞知识库）
2. 完善项目说明文档（`README.md`）

## 遇到的问题

1. **后端连接拒绝**：前端访问时出现 `ERR_CONNECTION_REFUSED`，原因是后端服务未监听 8000 端口，重启后端服务后恢复
2. **Python 环境问题**：使用 `D:\python-profission\python3.11.0\python.exe` 启动后端缺少 `uvicorn` 模块，需使用 `ai_voice` conda 环境的 Python

## 明日计划

1. 测试本地 Qwen 模型聊天功能（`Qwen2.5-1.5B-Instruct` 已完整下载）
2. 测试前端界面和后端 API 完整功能
3. 更新 README.md 启动说明文档