"""
=============================================================
第2课：认识工具 (Tools) —— Agent 的"手和脚"
=============================================================

🎯 学习目标：
   - 理解什么是 Tool
   - 学会单独使用每个工具
   - 理解工具的输入/输出格式

💡 核心概念：
   Tool = 函数 + 名称 + 描述
   Agent 根据"描述"来决定什么时候使用什么工具

🧩 架构图：

   ┌─────────────────────────────────┐
   │            Tool                  │
   │  ┌─────────┬──────────────────┐ │
   │  │  name   │  "Calculator"    │ │
   │  ├─────────┼──────────────────┤ │
   │  │  desc   │  "用于数学计算"    │ │  ← Agent 读这个来决策
   │  ├─────────┼──────────────────┤ │
   │  │  func   │  numexpr.eval()  │ │  ← 实际执行的函数
   │  └─────────┴──────────────────┘ │
   └─────────────────────────────────┘
=============================================================
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import load_tools
from langchain_community.tools import DuckDuckGoSearchRun

load_dotenv(override=True)


def explore_tools():
    """探索工具的内部结构"""

    print("=" * 60)
    print("🔧 探索工具的内部结构")
    print("=" * 60)

    llm = ChatOpenAI(model="deepseek-chat", temperature=0)
    tools = load_tools(["ddg-search", "llm-math"], llm=llm)

    for i, tool in enumerate(tools):
        print(f"\n📦 工具 {i + 1}：")
        print(f"   名称 (name)       : {tool.name}")
        print(f"   描述 (description) : {tool.description[:100]}...")
        print(f"   类型 (type)       : {type(tool).__name__}")
        print("-" * 50)


def test_search_tool():
    """单独测试搜索工具"""

    print("\n" + "=" * 60)
    print("🔍 单独测试：DuckDuckGo 搜索工具")
    print("=" * 60)

    search = DuckDuckGoSearchRun()

    query = "2024年诺贝尔物理学奖"
    print(f"\n   搜索关键词：{query}")
    print("   搜索中...\n")

    result = search.invoke(query)
    # 只显示前300个字符
    print(f"   搜索结果（截取前300字）：")
    print(f"   {result[:300]}...")


def test_math_tool():
    """单独测试计算工具"""

    print("\n" + "=" * 60)
    print("🧮 单独测试：数学计算工具")
    print("=" * 60)

    llm = ChatOpenAI(model="deepseek-chat", temperature=0)
    tools = load_tools(["llm-math"], llm=llm)
    calculator = tools[0]

    expression = "3456.789 * 2345.678"
    print(f"\n   计算表达式：{expression}")

    result = calculator.invoke(expression)
    print(f"   计算结果：{result}")
    print("   📌 注意：计算工具使用 numexpr 库，结果精确可靠")


if __name__ == "__main__":
    explore_tools()
    test_search_tool()
    test_math_tool()