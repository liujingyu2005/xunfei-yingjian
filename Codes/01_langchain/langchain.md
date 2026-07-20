# 🦜🔗 LangChain + DeepSeek 教学项目

## 项目结构

```
langchain-deepseek-tutorial/
├── README.md
├── requirements.txt
├── .env.example
├── config.py                  # 公共配置（DeepSeek连接）
├── sample.txt                 # RAG用的示例文档
├── 01_llm_limitations.py      # 第1课：LLM的局限性
├── 02_models.py               # 第2课：Models 模型组件
├── 03_prompts.py              # 第3课：Prompts 提示词工程
├── 04_chains.py               # 第4课：Chains 链式调用
```

---

## 基础配置文件

```txt
# requirements.txt
langchain>=0.2.0
langchain-openai>=0.1.0
langchain-community>=0.2.0
faiss-cpu>=1.7.0
sentence-transformers>=2.0.0
duckduckgo-search>=6.0.0
numexpr>=2.8.0
python-dotenv>=1.0.0
```

```bash
# .env.example
DEEPSEEK_API_KEY=sk-your-deepseek-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

```python
# config.py
"""
=============================================================
公共配置模块 —— DeepSeek 连接管理
=============================================================
所有课程文件都从这里导入 LLM 实例，
修改模型只需改这一个文件。
=============================================================
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()


def get_llm(temperature: float = 0, model: str = "deepseek-chat") -> ChatOpenAI:
    """
    获取 DeepSeek LLM 实例

    DeepSeek 兼容 OpenAI API 格式，所以直接用 ChatOpenAI 类，
    只需要把 base_url 指向 DeepSeek 的服务器即可。

    ┌────────────────────────────────────────────┐
    │  OpenAI API 格式（行业标准）                  │
    │                                             │
    │  ChatOpenAI ──→ api.openai.com   (OpenAI)   │
    │  ChatOpenAI ──→ api.deepseek.com (DeepSeek) │  ← 我们用这个
    │  ChatOpenAI ──→ 其他兼容服务器               │
    └────────────────────────────────────────────┘
    """
    return ChatOpenAI(
        model=model,
        api_key=os.getenv("DEEPSEEK_API_KEY"),
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        temperature=temperature,
    )


def print_header(title: str, emoji: str = "📘"):
    """打印统一格式的课程标题"""
    print(f"\n{'=' * 60}")
    print(f"{emoji} {title}")
    print(f"{'=' * 60}\n")


def print_step(step_num: int, desc: str):
    """打印步骤标题"""
    print(f"\n{'─' * 50}")
    print(f"📌 Step {step_num}：{desc}")
    print(f"{'─' * 50}")
```

```txt
# sample.txt
人工智能（Artificial Intelligence，简称AI）是计算机科学的一个重要分支。
它致力于研究和开发能够模拟、延伸和扩展人类智能的理论、方法和技术。

机器学习是人工智能的核心技术之一。它使计算机能够从数据中自动学习规律，
而无需被明确编程。常见的机器学习方法包括监督学习、无监督学习和强化学习。

深度学习是机器学习的一个子领域，基于人工神经网络构建。
卷积神经网络（CNN）擅长图像处理，循环神经网络（RNN）擅长序列数据处理，
而Transformer架构则在自然语言处理领域取得了革命性突破。

大语言模型（LLM）是基于Transformer架构训练的超大规模语言模型。
代表性模型包括GPT系列、DeepSeek、Claude等。
这些模型通过海量文本数据训练，具备了强大的文本理解和生成能力。

RAG（Retrieval-Augmented Generation，检索增强生成）是一种结合检索和生成的技术。
它先从知识库中检索相关文档片段，再将这些片段作为上下文提供给大语言模型，
从而生成更准确、更有依据的回答。RAG有效解决了大模型知识过时和幻觉问题。

LangChain是一个开源框架，用于构建基于大语言模型的应用程序。
它提供了模型调用、提示词管理、链式编排、代理决策等核心能力，
使开发者能够快速构建文档问答、智能客服、数据分析等AI应用。
```

---

## 第1课：LLM的局限性

```python
"""
=============================================================
第1课：大模型的局限性 —— 为什么需要 LangChain？
=============================================================

🎯 学习目标：
   - 亲手验证 LLM 的三大硬伤
   - 理解 LangChain 存在的意义

💡 核心观点：
   LLM 很强大，但它不是万能的。
   LangChain 的作用 = 弥补 LLM 的短板。

   ┌─────────────────────────────────────────────┐
   │          LLM 的三大硬伤                       │
   │                                              │
   │  ❌ 知识截止  │  训练数据有截止日期             │
   │  ❌ 无法计算  │  数学运算经常出错               │
   │  ❌ 无法访问  │  不能读取你的私有文档            │
   │                                              │
   │          LangChain 的解法                     │
   │                                              │
   │  ✅ 搜索工具  │  接入搜索引擎获取实时信息        │
   │  ✅ 计算工具  │  调用计算器精确计算              │
   │  ✅ RAG      │  检索私有文档再生成答案           │
   └─────────────────────────────────────────────┘
=============================================================
"""

from config import get_llm, print_header, print_step


def main():
    print_header("第1课：大模型的局限性", "🔍")

    llm = get_llm()

    # ==================== 测试1：常识问答 ✅ ====================
    print_step(1, "常识问答 —— LLM 擅长的领域")
    response = llm.invoke("用一句话解释什么是二叉树")
    print(f"   ✅ 回答：{response.content}")
    print(f"   📌 结论：对于训练数据中包含的知识，LLM 表现优秀")

    # ==================== 测试2：实时信息 ❌ ====================
    print_step(2, "实时信息 —— LLM 的知识有截止日期")
    response = llm.invoke("今天是几号？今天的热搜新闻是什么？")
    print(f"   ❌ 回答：{response.content}")
    print(f"   📌 结论：LLM 不联网，不知道 '今天' 发生了什么")
    print(f"   💡 解法：LangChain 接入搜索工具 → 第6课 Agents")

    # ==================== 测试3：精确计算 ❌ ====================
    print_step(3, "复杂数学计算 —— LLM 不是计算器")
    response = llm.invoke(
        "请精确计算：7654.321 × 1234.567 = ？只给出数字结果"
    )
    correct = 7654.321 * 1234.567
    print(f"   ❌ LLM 的答案  ：{response.content}")
    print(f"   ✅ Python 精确值：{correct}")
    print(f"   📌 结论：LLM 做数学靠 '猜'，不靠 '算'")
    print(f"   💡 解法：LangChain 接入计算工具 → 第6课 Agents")

    # ==================== 测试4：私有数据 ❌ ====================
    print_step(4, "私有数据访问 —— LLM 没读过你的文件")
    response = llm.invoke("请总结 sample.txt 文件的内容")
    print(f"   ❌ 回答：{response.content[:150]}...")
    print(f"   📌 结论：LLM 无法读取你本地的任何文件")
    print(f"   💡 解法：LangChain RAG 技术 → 第7课 RAG")

    # ==================== 总结 ====================
    print(f"\n{'=' * 60}")
    print("📖 本课总结：")
    print()
    print("   LLM 的本质 = 超级强大的 '文字接龙' 机器")
    print("   它擅长：理解语义、生成文本、翻译、总结")
    print("   它不能：联网搜索、精确计算、读取文件")
    print()
    print("   LangChain = 给 LLM 装上手和脚的工具箱")
    print("   接下来我们逐个学习 LangChain 的四大核心组件：")
    print("   Models → Prompts → Chains → Agents")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
```

---

## 第2课：Models 模型组件

```python
"""
=============================================================
第2课：Models —— LangChain 的 "引擎"
=============================================================

🎯 学习目标：
   - 理解 Models 组件的作用
   - 掌握 ChatOpenAI 的核心参数
   - 学会切换不同模型

💡 核心概念：

   Models 组件 = 统一的模型调用接口

   ┌─────────────────────────────────────────────┐
   │              ChatOpenAI（统一接口）            │
   │                    │                         │
   │    ┌───────────────┼───────────────┐         │
   │    ▼               ▼               ▼         │
   │  OpenAI        DeepSeek         其他兼容      │
   │  GPT-4o      deepseek-chat      服务器        │
   └─────────────────────────────────────────────┘

   类比：像 JDBC 封装了 MySQL/PostgreSQL/Oracle，
        ChatOpenAI 封装了各家大模型的 API 差异。
=============================================================
"""

from config import get_llm, print_header, print_step
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage


def main():
    print_header("第2课：Models 模型组件", "🧠")

    # ==================== 1. 最简调用 ====================
    print_step(1, "最简单的模型调用")

    llm = get_llm()
    response = llm.invoke("你好，请用一句话介绍你自己")
    print(f"   回答：{response.content}")
    print(f"   📌 invoke() 是最基础的调用方法，输入字符串，返回 AIMessage")

    # ==================== 2. 关键参数详解 ====================
    print_step(2, "temperature 参数 —— 控制创造力 vs 确定性")

    print("   temperature=0（确定性模式，适合 Agent/分析任务）：")
    llm_precise = get_llm(temperature=0)
    for i in range(3):
        r = llm_precise.invoke("用一个词形容天空")
        print(f"     第{i + 1}次：{r.content}")

    print("\n   temperature=1.0（创造性模式，适合写作/头脑风暴）：")
    llm_creative = get_llm(temperature=1.0)
    for i in range(3):
        r = llm_creative.invoke("用一个词形容天空")
        print(f"     第{i + 1}次：{r.content}")

    print("   📌 temperature=0 时结果几乎一致，=1.0 时更随机")

    # ==================== 3. 消息格式 ====================
    print_step(3, "消息格式 —— System / Human / AI 三种角色")
    print("""
   ┌──────────────────────────────────────────┐
   │  SystemMessage  │ 设定 AI 的身份和行为规则  │
   │  HumanMessage   │ 用户的输入               │
   │  AIMessage      │ AI 的回复（自动生成）      │
   └──────────────────────────────────────────┘
    """)

    messages = [
        SystemMessage(content="你是一位严谨的Python教授，回答必须包含代码示例"),
        HumanMessage(content="什么是列表推导式？"),
    ]

    response = llm.invoke(messages)
    print(f"   带角色设定的回答：\n{response.content[:300]}...")

    # ==================== 4. 流式输出 ====================
    print_step(4, "流式输出 —— 像打字机一样逐字显示")

    print("   ", end="", flush=True)
    for chunk in llm.stream("用三句话介绍LangChain"):
        print(chunk.content, end="", flush=True)
    print("\n")
    print("   📌 stream() 适合聊天界面，用户体验更好")

    # ==================== 总结 ====================
    print(f"\n{'=' * 60}")
    print("📖 Models 组件要点：")
    print("   1. ChatOpenAI 是统一接口，换 base_url 就能切换模型")
    print("   2. temperature=0 → 稳定输出（Agent必备）")
    print("   3. 三种消息角色控制对话行为")
    print("   4. invoke() 一次性返回，stream() 逐字返回")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
```

---

## 第3课：Prompts 提示词工程

```python
"""
=============================================================
第3课：Prompts —— 提示词工程
=============================================================

🎯 学习目标：
   - 掌握 ChatPromptTemplate 模板化提示词
   - 理解 Few-Shot 提示的威力
   - 学会用提示词控制输出质量

💡 核心概念：

   Prompt = 给 LLM 的 "指令说明书"

   好的 Prompt = 角色 + 上下文 + 任务 + 格式要求

   类比：像函数模板 / SQL查询模板，
        固定结构 + 变量填充 = 可复用的提示词

   ┌─────────────────────────────────────────┐
   │  ChatPromptTemplate                      │
   │                                          │
   │  "你是一位{role}专家，                     │
   │   请用{style}风格回答：                    │  ← 模板
   │   {question}"                            │
   │        │          │          │            │
   │       role      style     question       │  ← 变量
   │   "算法"    "通俗易懂"   "什么是BFS？"     │  ← 填充
   └─────────────────────────────────────────┘
=============================================================
"""

from config import get_llm, print_header, print_step
from langchain.prompts import (
    ChatPromptTemplate,
    FewShotChatMessagePromptTemplate,
    SystemMessagePromptTemplate,
    HumanMessagePromptTemplate,
)


def main():
    print_header("第3课：Prompts 提示词工程", "✏️")

    llm = get_llm()

    # ==================== 1. 基础模板 ====================
    print_step(1, "基础提示词模板")

    prompt = ChatPromptTemplate.from_template(
        "你是一位{role}专家，请用{style}风格回答：{question}"
    )

    # 查看模板的变量
    print(f"   模板变量：{prompt.input_variables}")

    # 填充变量，生成完整提示
    formatted = prompt.format(
        role="算法", style="通俗易懂", question="什么是Dijkstra算法？"
    )
    print(f"   填充后的提示：{formatted}")

    # 直接组成链条调用
    chain = prompt | llm
    result = chain.invoke({
        "role": "算法",
        "style": "通俗易懂，用生活中的例子",
        "question": "什么是Dijkstra算法？",
    })
    print(f"\n   AI 回答：{result.content[:200]}...")

    # ==================== 2. 多角色模板 ====================
    print_step(2, "多角色提示词 —— System + Human 组合")

    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是{company}的技术面试官，专注{domain}方向。"
                   "提问要有深度，每次只问一个问题。"),
        ("human", "请对以下候选人回答进行追问：{answer}"),
    ])

    chain = prompt | llm
    result = chain.invoke({
        "company": "字节跳动",
        "domain": "后端开发",
        "answer": "Redis是一个内存数据库，支持多种数据结构",
    })
    print(f"   面试官追问：{result.content}")

    # ==================== 3. Few-Shot 提示 ====================
    print_step(3, "Few-Shot 提示 —— 给 AI 看几个例子再回答")
    print("   📌 核心思想：与其描述规则，不如直接给例子\n")

    # 定义几个示例
    examples = [
        {"input": "开心", "output": "😊 开心 → 反义词：😢 伤心"},
        {"input": "快速", "output": "⚡ 快速 → 反义词：🐌 缓慢"},
        {"input": "简单", "output": "✅ 简单 → 反义词：❌ 复杂"},
    ]

    # 构造 Few-Shot 模板
    example_prompt = ChatPromptTemplate.from_messages([
        ("human", "{input}"),
        ("ai", "{output}"),
    ])

    few_shot_prompt = FewShotChatMessagePromptTemplate(
        example_prompt=example_prompt,
        examples=examples,
    )

    final_prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个反义词生成器，严格按照示例格式输出。"),
        few_shot_prompt,
        ("human", "{input}"),
    ])

    chain = final_prompt | llm
    result = chain.invoke({"input": "勇敢"})
    print(f"   输入：勇敢")
    print(f"   输出：{result.content}")
    print(f"   📌 AI 学会了示例中的格式，自动带上 emoji")

    # ==================== 4. 实用模板：代码审查 ====================
    print_step(4, "实用模板 —— AI 代码审查助手")

    code_review_prompt = ChatPromptTemplate.from_messages([
        ("system", """你是一位资深代码审查专家，请按以下格式审查代码：

## 🔍 问题发现
（列出代码中的问题，每条用 - 开头）

## ✅ 改进建议
（给出具体的修改建议和改进后的代码）

## 📊 评分
（1-10分，并说明理由）"""),
        ("human", "请审查以下{language}代码：\n```\n{code}\n```"),
    ])

    chain = code_review_prompt | llm
    result = chain.invoke({
        "language": "Python",
        "code": """
def fib(n):
    if n <= 1:
        return n
    return fib(n-1) + fib(n-2)

result = fib(40)
print(result)
""",
    })
    print(f"   审查结果：\n{result.content[:500]}...")

    # ==================== 总结 ====================
    print(f"\n{'=' * 60}")
    print("📖 Prompts 组件要点：")
    print("   1. ChatPromptTemplate → 变量填充，避免手动拼接")
    print("   2. 多角色模板 → system 设定身份，human 传入问题")
    print("   3. Few-Shot → 给例子比写规则更有效")
    print("   4. 好 Prompt = 角色 + 上下文 + 任务 + 格式要求")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
```

---

## 第4课：Chains 链式调用

```python
"""
=============================================================
第4课：Chains —— 链式调用（管道编排）
=============================================================

🎯 学习目标：
   - 掌握 LCEL（LangChain Expression Language）管道语法
   - 学会将多个步骤串联成工作流
   - 理解顺序链和并行链

💡 核心概念：

   Chain = 将多个组件串联成自动化工作流

   类比：Unix 管道   ls | grep .py | sort | head
         LangChain  prompt | llm | parser

   ┌──────────┐    ┌──────────┐    ┌──────────┐
   │  Prompt  │──▶│   LLM    │──▶│  Parser  │
   │  构造输入 │    │  生成回答 │    │  解析输出 │
   └──────────┘    └──────────┘    └──────────┘
       input           ▲              output
                       │
                 每步的输出 = 下步的输入
=============================================================
"""

from config import get_llm, print_header, print_step
from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableParallel


def main():
    print_header("第4课：Chains 链式调用", "🔗")

    llm = get_llm()

    # ==================== 1. 最简链：Prompt | LLM ====================
    print_step(1, "最简链 —— Prompt | LLM | Parser")

    prompt = ChatPromptTemplate.from_template(
        "用一句话总结以下概念：{concept}"
    )
    # StrOutputParser 把 AIMessage 转换为纯字符串
    chain = prompt | llm | StrOutputParser()

    result = chain.invoke({"concept": "面向对象编程"})
    print(f"   输入：面向对象编程")
    print(f"   输出：{result}")
    print(f"   📌 '|' 操作符把组件连起来，数据像水流一样传递")

    # ==================== 2. 多步骤链 ====================
    print_step(2, "多步骤链 —— 先翻译再总结")

    # 第1步：翻译为英文
    translate_prompt = ChatPromptTemplate.from_template(
        "将以下中文翻译成英文，只输出翻译结果：\n{text}"
    )
    translate_chain = translate_prompt | llm | StrOutputParser()

    # 第2步：总结英文内容
    summary_prompt = ChatPromptTemplate.from_template(
        "Summarize the following text in one sentence:\n{text}"
    )
    summary_chain = summary_prompt | llm | StrOutputParser()

    # 串联：先翻译 → 再总结
    # 用 lambda 将上一步输出包装成下一步输入
    full_chain = (
        translate_chain
        | (lambda translated: {"text": translated})
        | summary_chain
    )

    original_text = "LangChain是一个强大的框架，它让开发者能够将大语言模型与外部工具结合"
    print(f"   原文：{original_text}")

    result = full_chain.invoke({"text": original_text})
    print(f"   翻译+总结：{result}")

    # ==================== 3. 并行链 ====================
    print_step(3, "并行链 —— 同时执行多个任务")
    print("""
   ┌──────────────────────────────────┐
   │         输入: "Python"            │
   │              │                    │
   │     ┌────────┼────────┐           │
   │     ▼        ▼        ▼           │
   │  优点分析  缺点分析  应用场景      │  ← 并行执行
   │     │        │        │           │
   │     └────────┼────────┘           │
   │              ▼                    │
   │     合并为一个字典输出             │
   └──────────────────────────────────┘
    """)

    pros_chain = (
        ChatPromptTemplate.from_template("列出{topic}的3个优点，简洁回答")
        | llm | StrOutputParser()
    )
    cons_chain = (
        ChatPromptTemplate.from_template("列出{topic}的3个缺点，简洁回答")
        | llm | StrOutputParser()
    )
    usage_chain = (
        ChatPromptTemplate.from_template("列出{topic}的3个典型应用场景，简洁回答")
        | llm | StrOutputParser()
    )

    # RunnableParallel 让三条链同时执行
    parallel_chain = RunnableParallel(
        pros=pros_chain,
        cons=cons_chain,
        usage=usage_chain,
    )

    result = parallel_chain.invoke({"topic": "Python编程语言"})

    print(f"   ✅ 优点：\n   {result['pros'][:150]}...\n")
    print(f"   ❌ 缺点：\n   {result['cons'][:150]}...\n")
    print(f"   🎯 应用：\n   {result['usage'][:150]}...")

    # ==================== 4. 实用链：批量处理 ====================
    print_step(4, "批量处理 —— batch() 一次处理多个输入")

    chain = (
        ChatPromptTemplate.from_template("用一句话解释什么是{term}")
        | llm
        | StrOutputParser()
    )

    terms = [
        {"term": "API"},
        {"term": "REST"},
        {"term": "WebSocket"},
    ]

    # batch() 并发处理多个输入
    results = chain.batch(terms)

    for term, result in zip(terms, results):
        print(f"   📝 {term['term']}: {result[:80]}...")

    # ==================== 总结 ====================
    print(f"\n{'=' * 60}")
    print("📖 Chains 组件要点：")
    print("   1. '|' 管道符连接组件，数据自动流转")
    print("   2. StrOutputParser() 把 AIMessage → 纯字符串")
    print("   3. RunnableParallel 并行执行多条链")
    print("   4. batch() 批量处理，提高效率")
    print("   5. Chain 是 LangChain 的骨干，后续 RAG/Agent 都基于它")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
```
---
