"""
=============================================================
第6课：不同 Agent 类型对比
=============================================================

🎯 学习目标：
   - 了解 LangChain 中不同的 Agent 类型
   - 理解各自的适用场景
   - 学会选择合适的 Agent

💡 Agent 类型速查表：

   ┌───────────────────────┬──────────────────────────────────┐
   │ 类型                   │ 特点                             │
   ├───────────────────────┼──────────────────────────────────┤
   │ ZERO_SHOT_REACT       │ 经典ReAct，通用性强               │
   │ STRUCTURED_CHAT       │ 支持多参数工具输入                 │
   │ OPENAI_FUNCTIONS      │ 利用OpenAI的函数调用能力（推荐）    │
   │ OPENAI_MULTI_FUNCTIONS│ 可一次调用多个函数                 │
   └───────────────────────┴──────────────────────────────────┘
=============================================================
"""

import os
import time
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import load_tools, initialize_agent, AgentType
from langchain.tools import tool

load_dotenv(override=True)


@tool
def multiply(a: float, b: float) -> float:
    """将两个数字相乘。参数 a 和 b 是要相乘的两个数。"""
    return a * b


@tool
def search_fake(query: str) -> str:
    """搜索信息的工具。输入搜索关键词，返回搜索结果。"""
    return f"搜索结果：关于'{query}'的最新信息是..."


def compare_agents():
    """对比不同 Agent 类型的行为"""

    llm = ChatOpenAI(model="deepseek-chat", temperature=0)
    tools = [multiply, search_fake]

    query = "搜索一下圆周率的值，然后把它乘以100"

    agent_types = [
        (
            "ZERO_SHOT_REACT",
            AgentType.ZERO_SHOT_REACT_DESCRIPTION,
            "经典 ReAct 模式",
        ),
        (
            "STRUCTURED_CHAT",
            AgentType.STRUCTURED_CHAT_ZERO_SHOT_REACT_DESCRIPTION,
            "结构化聊天模式",
        ),
        (
            "OPENAI_FUNCTIONS",
            AgentType.OPENAI_FUNCTIONS,
            "OpenAI 函数调用模式（推荐）",
        ),
    ]

    for name, agent_type, desc in agent_types:
        print(f"\n{'🔷' * 25}")
        print(f"🤖 Agent 类型：{name}")
        print(f"📝 说明：{desc}")
        print(f"{'🔷' * 25}\n")

        try:
            agent = initialize_agent(
                tools=tools,
                llm=llm,
                agent=agent_type,
                verbose=True,
                handle_parsing_errors=True,
                max_iterations=5,
            )

            start = time.time()
            result = agent.invoke({"input": query})
            elapsed = time.time() - start

            print(f"\n✅ 结果：{result['output']}")
            print(f"⏱️ 耗时：{elapsed:.2f}秒")

        except Exception as e:
            print(f"\n❌ 出错：{e}")

        print("=" * 60)


if __name__ == "__main__":
    compare_agents()