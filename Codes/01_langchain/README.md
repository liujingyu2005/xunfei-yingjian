# 🦜🔗 LangChain + DeepSeek 教学项目

## 项目介绍

这是一个面向初学者的 LangChain 教学项目，使用 DeepSeek 作为大语言模型，通过4个递进的课程，带你掌握 LangChain 的核心组件和使用方法。

## 项目结构

```
langchain-deepseek-tutorial/
├── README.md                # 项目说明
├── requirements.txt         # 依赖包配置
├── .env.example             # 环境变量示例
├── .env                     # 实际环境变量（已配置）
├── config.py                # 公共配置（DeepSeek连接）
├── sample.txt               # RAG用的示例文档
├── 01_llm_limitations.py    # 第1课：LLM的局限性
├── 02_models.py             # 第2课：Models 模型组件
├── 03_prompts.py            # 第3课：Prompts 提示词工程
├── 04_chains.py             # 第4课：Chains 链式调用
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 DeepSeek API Key

已配置好 `.env` 文件，使用的 API key 是：`sk-ae0668436350422aa9c038bdf46253fe`

### 3. 运行课程

按照顺序运行以下文件：

```bash
# 第1课：了解LLM的局限性
python 01_llm_limitations.py

# 第2课：学习Models组件
python 02_models.py

# 第3课：掌握提示词工程
python 03_prompts.py

# 第4课：使用链式调用
python 04_chains.py
```

## 课程内容

### 📚 第1课：LLM的局限性
- 验证 LLM 的三大硬伤：知识截止、无法计算、无法访问私有数据
- 理解 LangChain 存在的意义

### 🧠 第2课：Models 组件
- 掌握 ChatOpenAI 的核心参数
- 学会切换不同模型
- 理解 temperature、消息格式、流式输出

### ✏️ 第3课：Prompts 提示词工程
- 掌握 ChatPromptTemplate 模板化提示词
- 理解 Few-Shot 提示的威力
- 学会用提示词控制输出质量

### 🔗 第4课：Chains 链式调用
- 掌握 LCEL（LangChain Expression Language）管道语法
- 学会将多个步骤串联成工作流
- 理解顺序链和并行链

## 技术栈

- **LangChain**：大语言模型应用框架
- **DeepSeek**：高性能大语言模型
- **Python 3.8+**：开发语言

## 注意事项

1. **API Key 限制**：DeepSeek API 有调用次数限制，请合理使用
2. **网络连接**：需要稳定的网络连接来访问 DeepSeek API
3. **学习顺序**：建议按照课程编号顺序学习，从基础到进阶

## 后续扩展

- **第5课**：Agents 代理决策
- **第6课**：RAG 检索增强生成
- **第7课**：Memory 记忆组件

## 联系方式

如果有任何问题或建议，欢迎联系项目维护者。

Happy Learning! 🚀
