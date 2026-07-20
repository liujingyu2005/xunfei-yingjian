"""
=============================================================
第1课：基础 LLM 调用 —— 没有工具的"裸奔"大模型
=============================================================

🎯 学习目标：
   - 理解 LLM 的能力边界
   - 认识到为什么我们需要 Agent

💡 核心概念：
   LLM 本质上只是一个"文字接龙"机器。
   它不能上网、不能计算、不能操作文件。
   这就是 Agent 存在的意义 —— 给 LLM 装上"手和脚"。
=============================================================
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# ==================== 环境配置 ====================
load_dotenv(override=True)


def demo_llm_limitations():
    """演示 LLM 的局限性"""

    print("=" * 60)
    print("🧪 实验：测试 LLM 的能力边界")
    print("=" * 60)

    llm = ChatOpenAI(model="deepseek-chat", temperature=0)

    # ---- 测试1：LLM 擅长的事 ----
    print("\n✅ 测试1：常识问答（LLM 擅长）")
    response = llm.invoke("什么是人工智能？用一句话回答。")
    print(f"   回答：{response.content}")

    # ---- 测试2：LLM 不擅长的事 ----
    print("\n❌ 测试2：实时信息（LLM 不擅长）")
    response = llm.invoke("今天的天气怎么样？")
    print(f"   回答：{response.content}")
    print("   📌 注意：LLM 无法获取实时信息，它会承认或编造")

    # ---- 测试3：精确计算 ----
    print("\n❌ 测试3：复杂数学计算（LLM 不擅长）")
    response = llm.invoke("计算 3456.789 * 2345.678 的精确结果")
    print(f"   回答：{response.content}")
    print("   📌 注意：LLM 做数学计算经常出错")

    # ---- 结论 ----
    print("\n" + "=" * 60)
    print("📖 结论：")
    print("   LLM 有两大硬伤：")
    print("   1. 知识有截止日期，无法获取实时信息")
    print("   2. 数学计算不可靠")
    print("   👉 解决方案：给 LLM 配备工具 → 这就是 Agent！")
    print("=" * 60)


if __name__ == "__main__":
    demo_llm_limitations()