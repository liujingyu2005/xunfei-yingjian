"""
=============================================================
第8课：综合实战 —— 智能研究助手
=============================================================

🎯 项目目标：
   构建一个能够搜索信息、计算数据、记录笔记的研究助手

🧩 架构：

   ┌──────────────────────────────────────────────┐
   │              🤖 智能研究助手                    │
   │                                               │
   │  ┌─────────┐  ┌────────┐  ┌───────────────┐  │
   │  │ 🔍 搜索 │  │ 🧮 计算│  │ 📝 笔记管理   │  │
   │  │DuckDuck │  │  Math  │  │   Notes       │  │
   │  └─────────┘  └────────┘  └───────────────┘  │
   │                                               │
   │  ┌─────────┐  ┌──────────────────────────┐   │
   │  │ 🕐 时间 │  │ 🧠 对话记忆              │   │
   │  │  Time   │  │ ConversationBufferMemory │   │
   │  └─────────┘  └──────────────────────────┘   │
   └──────────────────────────────────────────────┘
=============================================================
"""

import os
import json
import datetime
from pathlib import Path
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import load_tools, initialize_agent, AgentType
from langchain.memory import ConversationBufferWindowMemory
from langchain.tools import tool

load_dotenv(override=True)

# ==================== 工具定义 ====================

NOTES_FILE = "research_notes.json"


def _load_notes() -> list:
    if Path(NOTES_FILE).exists():
        with open(NOTES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def _save_notes(notes: list):
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        json.dump(notes, f, ensure_ascii=False, indent=2)


@tool
def save_note(content: str) -> str:
    """
    保存一条研究笔记。当用户要求记录、保存或备忘某些信息时使用。
    参数 content: 要保存的笔记内容
    """
    notes = _load_notes()
    note = {
        "id": len(notes) + 1,
        "content": content,
        "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    notes.append(note)
    _save_notes(notes)
    return f"✅ 笔记已保存（编号 #{note['id']}）"


@tool
def list_notes(query: str = "") -> str:
    """
    列出所有保存的研究笔记。当用户想查看之前的笔记时使用。
    参数 query: 可选的搜索关键词
    """
    notes = _load_notes()
    if not notes:
        return "📭 还没有任何笔记"

    if query:
        notes = [n for n in notes if query.lower() in n["content"].lower()]

    result = f"📋 共 {len(notes)} 条笔记：\n"
    for n in notes:
        result += f"  #{n['id']} [{n['time']}] {n['content']}\n"
    return result


@tool
def get_datetime(format_type: str = "full") -> str:
    """
    获取当前日期和时间。当用户询问现在的时间或日期时使用。
    参数 format_type: 'full' 完整格式, 'date' 仅日期, 'time' 仅时间
    """
    now = datetime.datetime.now()
    weekday = "一二三四五六日"[now.weekday()]

    formats = {
        "full": f"{now.strftime('%Y年%m月%d日 %H:%M:%S')} 星期{weekday}",
        "date": f"{now.strftime('%Y年%m月%d日')} 星期{weekday}",
        "time": now.strftime("%H:%M:%S"),
    }
    return formats.get(format_type, formats["full"])


# ==================== Agent 构建 ====================

class ResearchAssistant:
    """智能研究助手"""

    def __init__(self):
        print("🚀 正在初始化智能研究助手...\n")

        # 大脑
        self.llm = ChatOpenAI(model="deepseek-chat", temperature=0)

        # 工具集：内置 + 自定义
        builtin_tools = load_tools(["ddg-search", "llm-math"], llm=self.llm)
        custom_tools = [save_note, list_notes, get_datetime]
        all_tools = builtin_tools + custom_tools

        # 记忆（只保留最近10轮对话，节省 Token）
        self.memory = ConversationBufferWindowMemory(
            memory_key="chat_history",
            return_messages=True,
            k=10,
        )

        # 组装 Agent
        self.agent = initialize_agent(
            tools=all_tools,
            llm=self.llm,
            agent=AgentType.CONVERSATIONAL_REACT_DESCRIPTION,
            memory=self.memory,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=8,
        )

        # 展示工具清单
        print("📦 已装备工具：")
        for t in all_tools:
            print(f"   🔧 {t.name}")
        print()

    def chat(self, user_input: str) -> str:
        """与助手对话"""
        try:
            result = self.agent.invoke({"input": user_input})
            return result["output"]
        except Exception as e:
            return f"❌ 处理出错：{str(e)}"

    def run_interactive(self):
        """交互式对话循环"""
        print("=" * 60)
        print("🤖 智能研究助手已就绪！")
        print("=" * 60)
        print("💡 你可以：")
        print("   • 搜索任何信息    → '搜索一下量子计算的最新进展'")
        print("   • 进行数学计算    → '计算 2^10 * 3.14'")
        print("   • 保存研究笔记    → '帮我记一下：LangChain支持多种Agent'")
        print("   • 查看历史笔记    → '列出我的所有笔记'")
        print("   • 查看当前时间    → '现在几点了'")
        print("   • 输入 'quit' 退出")
        print("=" * 60)

        while True:
            print()
            user_input = input("👤 你：").strip()

            if not user_input:
                continue
            if user_input.lower() in ("quit", "exit", "q", "退出"):
                print("\n👋 再见！祝研究顺利！")
                break

            print(f"\n{'─' * 40}")
            response = self.chat(user_input)
            print(f"{'─' * 40}")
            print(f"\n🤖 助手：{response}")


# ==================== 两种运行模式 ====================

def run_demo_mode():
    """演示模式：自动运行预设任务"""

    assistant = ResearchAssistant()

    demo_tasks = [
        "你好！现在几点了？",
        "帮我搜索一下 LangChain Agent 是什么",
        "把刚才搜到的核心概念帮我记下来",
        "计算一下 2 的 20 次方等于多少",
        "把这个计算结果也记到笔记里",
        "列出我的所有笔记",
    ]

    for task in demo_tasks:
        print(f"\n{'🔸' * 25}")
        print(f"👤 用户：{task}")
        print(f"{'🔸' * 25}")

        response = assistant.chat(task)
        print(f"\n🤖 助手：{response}")
        print("=" * 60)


def run_interactive_mode():
    """交互模式：用户自由对话"""
    assistant = ResearchAssistant()
    assistant.run_interactive()


# ==================== 主入口 ====================

if __name__ == "__main__":
    print("请选择运行模式：")
    print("  1. 演示模式（自动运行预设任务）")
    print("  2. 交互模式（自由对话）")

    choice = input("\n请输入 1 或 2：").strip()

    if choice == "2":
        run_interactive_mode()
    else:
        run_demo_mode()