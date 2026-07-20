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
from langchain_core.prompts import ChatPromptTemplate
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
