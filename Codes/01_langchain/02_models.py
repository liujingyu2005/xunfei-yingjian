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
