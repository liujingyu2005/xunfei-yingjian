"""
=============================================================
第7课：带记忆的 Agent —— 让 Agent 记住对话历史
=============================================================

🎯 学习目标：
   - 给 Agent 添加记忆
   - 实现多轮对话
   - 理解不同的记忆类型

💡 没有记忆 vs 有记忆：

   没有记忆：
   你：我叫小明        →  你好小明
   你：我叫什么名字？  →  我不知道你叫什么  ❌

   有记忆：
   你：我叫小明        →  你好小明
   你：我叫什么名字？  →  你叫小明  ✅
=============================================================
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import initialize_agent, AgentType
from langchain.memory import ConversationBufferMemory
from langchain.tools import tool

load_dotenv(override=True)


@tool
def search_knowledge(query: str) -> str:
    """搜索知识库。当需要查找信息时使用此工具。"""
    knowledge = {
        "python": "Python是一种高级编程语言，由Guido van Rossum于1991年创建",
        "langchain": "LangChain是一个用于构建LLM应用的开源框架",
        "agent": "Agent是能够自主决策和使用工具的AI系统",
    }
    for key, value in knowledge.items():
        if key in query.lower():
            return value
    return f"未找到关于'{query}'的信息"


def chat_with_memory():
    """多轮对话演示"""

    print("=" * 60)
    print("🧠 带记忆的 Agent —— 多轮对话")
    print("=" * 60)

    llm = ChatOpenAI(model="deepseek-chat", temperature=0)

    # 🔑 创建记忆组件
    memory = ConversationBufferMemory(
        memory_key="chat_history",
        return_messages=True,
    )
    # print("临时存储：", memory.buffer)
    agent = initialize_agent(
        tools=[search_knowledge],
        llm=llm,
        agent=AgentType.CONVERSATIONAL_REACT_DESCRIPTION,
        memory=memory,
        verbose=True,
        handle_parsing_errors=True,
    )

    # 模拟多轮对话
    conversations = [
        "你好，我叫小明，我是一个Python开发者",
        "帮我查一下LangChain是什么",
        "我叫什么名字？我的职业是什么？",   # 测试记忆
        "结合我的职业背景，LangChain对我有什么用？",  # 测试综合能力
    ]

    for user_msg in conversations:
        print(f"\n{'💬' * 20}")
        print(f"👤 用户：{user_msg}")
        print(f"{'💬' * 20}")

        result = agent.invoke({"input": user_msg})
        print(f"\n🤖 Agent：{result['output']}")

    # 查看记忆内容
    print(f"\n{'📝' * 20}")
    print("📝 Agent 的记忆内容：")
    print(f"{'📝' * 20}")
    for msg in memory.chat_memory.messages:
        role = "👤 用户" if msg.type == "human" else "🤖 Agent"
        print(f"   {role}：{msg.content[:80]}...")


if __name__ == "__main__":
    chat_with_memory()