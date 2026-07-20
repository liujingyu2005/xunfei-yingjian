"""
=============================================================
第4课：深入理解 Agent 的决策过程
=============================================================

🎯 学习目标：
   - 理解 Agent 内部的 Prompt 是什么样的
   - 自定义 Agent 的行为指令
   - 学会调试 Agent

💡 关键洞察：
   Agent 的"智能"其实来自一段精心设计的 Prompt。
   这段 Prompt 告诉 LLM：
   "你有这些工具，按照这个格式思考和行动"
=============================================================
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import load_tools, initialize_agent, AgentType
from langchain.callbacks import StdOutCallbackHandler

load_dotenv(override=True)


def inspect_agent_prompt():
    """
    揭秘：Agent 内部的 Prompt 长什么样？
    """

    print("=" * 60)
    print("🔬 揭秘 Agent 的内部 Prompt")
    print("=" * 60)

    llm = ChatOpenAI(model="deepseek-chat", temperature=0)
    tools = load_tools(["ddg-search", "llm-math"], llm=llm)

    agent = initialize_agent(
        tools=tools,
        llm=llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
    )

    # 🔑 打印 Agent 使用的完整 Prompt 模板
    prompt_template = agent.agent.llm_chain.prompt.template
    print("\n📜 Agent 的 Prompt 模板：")
    print("-" * 50)
    print(prompt_template)
    print("-" * 50)

    print("\n📖 解读：")
    print("   - Agent 被告知有哪些工具可用")
    print("   - Agent 被要求按照固定格式输出：")
    print("     Thought → Action → Action Input → Observation")
    print("   - 这就是 ReAct 的核心！")


def custom_agent_prefix():
    """
    自定义 Agent 的系统指令
    """

    print("\n" + "=" * 60)
    print("✏️ 自定义 Agent 的行为风格")
    print("=" * 60)

    llm = ChatOpenAI(model="deepseek-chat", temperature=0)
    tools = load_tools(["ddg-search", "llm-math"], llm=llm)

    # 自定义 Agent 的开场白（系统指令）
    custom_prefix = """你是一个专业的研究助手，名叫"小智"。
你说话简洁专业，每次回答都会附上数据来源。
请用中文简体进行所有的思考和回答。

你可以使用以下工具："""

    custom_suffix = """开始！记住用中文思考。

问题：{input}
思考过程：{agent_scratchpad}"""

    agent = initialize_agent(
        tools=tools,
        llm=llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
        handle_parsing_errors=True,
        agent_kwargs={
            "prefix": custom_prefix,
            "suffix": custom_suffix,
        },
    )

    result = agent.invoke({"input": "SpaceX最近一次发射是什么时候？"})
    print(f"\n🎯 小智的回答：{result['output']}")


def debug_agent_step_by_step():
    """
    逐步调试 Agent 的每一次决策
    """

    print("\n" + "=" * 60)
    print("🐛 逐步调试 Agent")
    print("=" * 60)

    llm = ChatOpenAI(model="deepseek-chat", temperature=0)
    tools = load_tools(["ddg-search", "llm-math"], llm=llm)

    agent = initialize_agent(
        tools=tools,
        llm=llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
        return_intermediate_steps=True,  # 🔑 返回中间步骤
        handle_parsing_errors=True,
    )

    result = agent.invoke(
        {"input": "中国目前的人口大约是多少？这个数字除以14亿等于多少？"}
    )

    # 解析中间步骤
    print("\n📊 Agent 的决策过程回放：")
    print("=" * 50)
    for step_num, (action, observation) in enumerate(
        result["intermediate_steps"], 1
    ):
        print(f"\n🔄 第 {step_num} 步：")
        print(f"   💭 想法：使用工具 [{action.tool}]")
        print(f"   🔧 输入：{action.tool_input}")
        print(f"   👀 观察：{str(observation)[:200]}...")
        print("-" * 50)

    print(f"\n🎯 最终答案：{result['output']}")


if __name__ == "__main__":
    inspect_agent_prompt()
    custom_agent_prefix()
    debug_agent_step_by_step()