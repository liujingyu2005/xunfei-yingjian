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
        ("system", "你是{company}的技术面试官，专注{domain}方向。"""
                   "提问要有深度，每次只问一个问题。"""),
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
