# 2026-07-14 工作日报

## 完成内容

1. **RAG 知识库项目初始化**：完成项目基础搭建，包含 FastAPI 后端和 Vue 前端的完整 RAG 检索增强生成系统
2. **Milvus 向量数据库集成**：配置 Milvus Lite 本地模式，实现文档分块存储与向量检索功能，成功入库 221 个文档片段
3. **BGE 嵌入模型集成**：集成 BAAI/bge-large-zh-v1.5 中文嵌入模型（1024维），支持文档向量化和查询编码
4. **FastAPI 后端开发**：实现 9 个 API 端点（health/stats/search/qa/documents GET+DELETE/ingest/ingest-url/rebuild），支持文档上传、URL 抓取、重建索引等功能
5. **Vue 前端开发**：完成问答对话、检索测试、文档管理三个页面的开发，支持搜索、问答、文档列表查看与删除
6. **环境迁移**：将项目迁移至 ai_voice conda 环境，创建 start.bat 启动脚本，确保依赖完整且稳定运行
7. **LLM 集成**：配置讯飞星火 Spark-X2-Flash 大模型 API，实现基于检索上下文的智能问答功能

## 问题修复

1. **Milvus Lite Windows drop_collection bug**：删除旧 milvus.db 文件夹后重新入库解决
2. **milvus-lite function_score 兼容问题**：在 store_milvus.py 中添加自动 patch 函数，修复 pymilvus 3.0 与 milvus-lite 3.0 的兼容性问题
3. **Collection released 状态问题**：在 ensure_collection 函数中添加显式 load_collection 调用
4. **SPA 路由 fallback 问题**：修复 FastAPI 静态资源挂载顺序，确保 Vue Router history 模式正常工作
5. **前端路由缺失**：添加 /qa 路由映射，修复问答页面无法直接访问的问题

## 技术优化

1. **BGE 模型懒加载**：全局单例模式，首次请求时加载模型，避免启动阻塞
2. **CORS 配置**：允许 localhost:5173 跨域访问，支持开发环境测试
3. **前端静态托管**：FastAPI 直接托管 frontend/dist，无需单独启动前端服务器
4. **错误处理**：API 端点添加统一异常捕获，返回友好错误信息

## 进行中工作

- RAG 知识库功能测试与验证
- 前端界面优化与交互体验提升

## 遇到的问题

1. **Python 环境冲突**：uvicorn 命令解析到 conda base 环境导致缺少 milvus_lite，改用 python -m uvicorn 启动解决
2. **浏览器缓存问题**：前端构建后浏览器缓存旧资源，需要硬刷新清除缓存

## 明日计划

1. 完成 RAG 知识库功能全面测试
2. 优化前端界面交互体验
3. 整理项目文档和使用说明
4. 部署到生产环境
