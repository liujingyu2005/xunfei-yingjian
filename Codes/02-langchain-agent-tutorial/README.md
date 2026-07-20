# 🤖 LangChain Agent 教学项目

> 从零开始，8节课掌握 AI Agent 核心概念

## 知识地图

```
第1课 基础LLM         → 认识 LLM 的能力边界
  │
第2课 工具(Tools)      → 给 LLM 装上"手和脚"
  │
第3课 第一个Agent      → ReAct 模式初体验
  │
第4课 深入Agent        → 揭秘 Prompt + 调试技巧
  │
第5课 自定义工具       → @tool 装饰器 + StructuredTool
  │
第6课 Agent类型对比    → 选择最适合的 Agent
  │
第7课 记忆系统         → 多轮对话 + 上下文记忆
  │
第8课 综合实战         → 智能研究助手完整项目
```

## 核心概念速查

### Agent 的三要素

```
Agent = 大脑(LLM) + 工具(Tools) + 决策逻辑(ReAct)
```

### ReAct 循环

```
Question → Thought → Action → Observation → ... → Final Answer
  提问       思考      行动       观察                最终答案
```

### 工具的本质

```python
Tool = 函数(func) + 名称(name) + 描述(description)
#                                    ↑
#                          Agent 靠描述来决策！
```

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Key
cp .env.example .env
# 编辑 .env，填入你的 OPENAI_API_KEY

# 3. 从第1课开始
python 01_basic_llm.py
```

## 常见问题

| 问题 | 解决方案 |
|------|---------|
| Agent 陷入循环 | 设置 `max_iterations=5` |
| 工具调用出错 | 开启 `handle_parsing_errors=True` |
| 回答不稳定 | 设置 `temperature=0` |
| Token 消耗大 | 使用 `ConversationBufferWindowMemory(k=5)` |

---

**每课核心要点一图总结：**

```
┌────────────────────────────────────────────────────────────┐
│                    Agent 完整架构                           │
│                                                            │
│   👤 用户输入                                               │
│      │                                                     │
│      ▼                                                     │
│   ┌──────────────────────────────────────┐                 │
│   │           🧠 Agent (大脑)             │                 │
│   │                                      │                 │
│   │   ┌────────┐    ┌────────────────┐   │                 │
│   │   │  LLM   │    │  Prompt模板     │   │                 │
│   │   │gpt-4o  │    │  ReAct指令     │   │                 │
│   │   └───┬────┘    └────────────────┘   │                 │
│   │       │                              │                 │
│   │   Thought → Action → Observation     │  🧠 Memory      │
│   │       │         │         │          │  (对话记忆)      │
│   └───────┼─────────┼─────────┼──────────┘                 │
│           │         │         │                             │
│           │    ┌────┴────┐    │                             │
│           │    │  Tools  │    │                             │
│           │    ├─────────┤    │                             │
│           │    │🔍 搜索  │────┘                             │
│           │    │🧮 计算  │                                  │
│           │    │📝 笔记  │                                  │
│           │    │🕐 时间  │                                  │
│           │    └─────────┘                                  │
│           ▼                                                │
│      📤 最终回答                                            │
└────────────────────────────────────────────────────────────┘
```

按顺序从第1课学到第8课，每课运行代码并观察 `verbose=True` 输出的思考过程，就能彻底理解 Agent 的工作原理。