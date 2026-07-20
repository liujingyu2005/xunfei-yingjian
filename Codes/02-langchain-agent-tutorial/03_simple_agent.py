"""
=============================================================
第3课：第一个 Agent —— 让 LLM 自己决定用什么工具
=============================================================

🎯 学习目标：
   - 创建一个完整的 Agent
   - 理解 Agent 的决策流程
   - 学会阅读 Agent 的思考日志

💡 核心概念 - ReAct 模式：

   用户提问
      │
      ▼
   ┌──────────┐    ┌──────────┐    ┌──────────┐
   │ Thought  │───▶│  Action  │───▶│  Observe │──┐
   │ 我该怎么做│    │ 调用工具  │    │ 看到结果  │  │
   └──────────┘    └──────────┘    └──────────┘  │
      ▲                                           │
      │          还没解决？继续循环                   │
      └───────────────────────────────────────────┘
      │
      │ 已解决！
      ▼
   ┌──────────┐
   │  Answer  │
   │ 最终回答  │
   └──────────┘

   ReAct = Reasoning（推理） + Acting（行动）
=============================================================
"""

import os
from datetime import datetime
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import load_tools, initialize_agent, AgentType
from langchain.tools import tool

load_dotenv(override=True)


@tool
def get_current_date() -> str:
    """
    获取当前日期和时间。
    当Agent需要知道今天的日期、年份、月份等信息时使用此工具。
    """
    now = datetime.now()
    return f"当前日期：{now.strftime('%Y年%m月%d日')} {now.strftime('%A')}"


def create_first_agent():
    """创建并运行第一个 Agent"""

    print("=" * 60)
    print("🤖 创建第一个 Agent")
    print("=" * 60)

    # ==================== Step 1: 大脑 ====================
    # temperature=0 → 输出稳定、确定性强
    # 对于 Agent 来说，稳定性比创造性更重要
    llm = ChatOpenAI(model="deepseek-chat", temperature=0)
    print("✅ Step 1：大脑（LLM）准备完毕")

    # ==================== Step 2: 工具 ====================
    builtin_tools = load_tools(["ddg-search", "llm-math"], llm=llm)
    custom_tools = [get_current_date]
    tools = builtin_tools + custom_tools
    print(f"✅ Step 2：工具准备完毕 → {[t.name for t in tools]}")

    # ==================== Step 3: 组装 Agent ====================
    agent = initialize_agent(
        tools=tools,
        llm=llm,
        agent=AgentType.STRUCTURED_CHAT_ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
        handle_parsing_errors=True,
        max_iterations=5,
    )
    print("✅ Step 3：Agent 组装完毕\n")

    # ==================== Step 4: 执行任务 ====================
    queries = [
        # 任务1：只需要搜索
        "北京今天的天气怎么样？",

        # 任务2：需要搜索 + 计算（多步骤）
        "奥巴马的年龄乘以3.14159等于多少？",
    ]

    for i, query in enumerate(queries, 1):
        print(f"\n{'🔸' * 30}")
        print(f"📋 任务 {i}：{query}")
        print(f"{'🔸' * 30}\n")

        try:
            result = agent.invoke({"input": query})
            print(f"\n🎯 最终答案：{result['output']}")
        except Exception as e:
            print(f"\n❌ 出错了：{e}")

        print("\n" + "=" * 60)


if __name__ == "__main__":
    create_first_agent()