# 2026-07-18 工作日报

## 完成内容

1. **LangChain API 配置迁移**：将 `Codes/01_langchain/config.py` 中的 LLM API 从 DeepSeek 迁移至讯飞星火 Spark Lite，配置正确的 `apipassword` 和 `base_url`
2. **Chains 链式调用演示**：成功运行 `04_chains.py`，演示了四种链式调用方式：最简链、多步骤链（翻译+总结）、并行链、批量处理
3. **文档加载器演示**：创建 `documents/example.txt` 示例文档和 `text_loader_demo.py` 演示脚本，展示了 `TextLoader` 加载文档和 `CharacterTextSplitter` 文本分块的完整流程
4. **LangChain 新版本兼容性修复**：修复 `ChatPromptTemplate` 和 `CharacterTextSplitter` 的导入路径问题，适配 LangChain 新版本的包结构

## 问题修复

1. **API Key 配置错误**：初始使用 APIKey 而非 APIPassword 导致认证失败，修正后使用正确的 APIPassword 格式
2. **模型名称错误**：初始使用 `spark-lite` 导致 400 错误，修正为正确的模型名称 `lite`
3. **导入路径问题**：`langchain.prompts` 和 `langchain.text_splitter` 在新版本中已迁移至 `langchain_core.prompts` 和 `langchain_text_splitters`

## 技术学习

1. **Chains 链式调用**：掌握 LangChain 的核心组件，包括管道符连接、并行执行、批量处理等能力
2. **RAG 流程第一步**：理解 `TextLoader` 的作用，即从本地文件系统加载文本文件并创建 `Document` 对象
3. **文本分块策略**：学习使用 `CharacterTextSplitter` 将文档分成固定大小的 chunk，设置重叠区域保证上下文连续性

## 进行中工作

1. 继续学习 LangChain 的其他组件（如向量存储、检索器等）
2. 探索 RAG 的完整流程实现

## 明日计划

1. 学习向量存储和检索器的使用
2. 实现完整的 RAG 问答流程
3. 将学习内容应用到项目的 RAG 模块中
