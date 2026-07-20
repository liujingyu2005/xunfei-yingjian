
# 🤖 LangChain Agent 教学项目

## 项目结构

```
langchain-agent-tutorial/
├── README.md
├── requirements.txt
├── .env.example
├── 01_basic_llm.py          # 第1课：基础LLM调用
├── 02_tools.py              # 第2课：认识工具
├── 03_simple_agent.py       # 第3课：第一个Agent
├── 04_agent_deep_dive.py    # 第4课：深入理解Agent决策
├── 05_custom_tool.py        # 第5课：自定义工具
├── 06_agent_comparison.py   # 第6课：不同Agent类型对比
├── 07_memory_agent.py       # 第7课：带记忆的Agent
└── 08_full_project.py       # 第8课：综合实战项目
```

---

## 基础配置文件

```txt
# requirements.txt
langchain>=0.2.0
langchain-openai>=0.1.0
langchain-community>=0.2.0
duckduckgo-search>=6.0.0
numexpr>=2.8.0
python-dotenv>=1.0.0
```

```bash
# .env.example
OPENAI_API_KEY=sk-your-key-here
OPENAI_API_BASE=https://api.openai.com/v1
```

---

## 第1课：基础LLM调用

```python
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
load_dotenv()


def demo_llm_limitations():
    """演示 LLM 的局限性"""

    print("=" * 60)
    print("🧪 实验：测试 LLM 的能力边界")
    print("=" * 60)

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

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
```

---

## 第2课：认识工具

```python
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

load_dotenv()


def explore_tools():
    """探索工具的内部结构"""

    print("=" * 60)
    print("🔧 探索工具的内部结构")
    print("=" * 60)

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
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

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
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
```

---

## 第3课：第一个Agent

```python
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
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import load_tools, initialize_agent, AgentType

load_dotenv()


def create_first_agent():
    """创建并运行第一个 Agent"""

    print("=" * 60)
    print("🤖 创建第一个 Agent")
    print("=" * 60)

    # ==================== Step 1: 大脑 ====================
    # temperature=0 → 输出稳定、确定性强
    # 对于 Agent 来说，稳定性比创造性更重要
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    print("✅ Step 1：大脑（LLM）准备完毕")

    # ==================== Step 2: 工具 ====================
    tools = load_tools(["ddg-search", "llm-math"], llm=llm)
    print(f"✅ Step 2：工具准备完毕 → {[t.name for t in tools]}")

    # ==================== Step 3: 组装 Agent ====================
    agent = initialize_agent(
        tools=tools,
        llm=llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,              # 🔑 显示思考过程
        handle_parsing_errors=True,  # 🔑 解析出错时自动重试
        max_iterations=5,           # 🔑 最多循环5次，防止无限循环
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
```

---

## 第4课：深入理解Agent决策

```python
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

load_dotenv()


def inspect_agent_prompt():
    """
    揭秘：Agent 内部的 Prompt 长什么样？
    """

    print("=" * 60)
    print("🔬 揭秘 Agent 的内部 Prompt")
    print("=" * 60)

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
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

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    tools = load_tools(["ddg-search", "llm-math"], llm=llm)

    # 自定义 Agent 的开场白（系统指令）
    custom_prefix = """你是一个专业的研究助手，名叫"小智"。
你说话简洁专业，每次回答都会附上数据来源。
请用中文进行所有的思考和回答。

你可以使用以下工具："""

    custom_suffix = """开始！记住用中文思考。

问题：{input}
思考过程：{agent_scratchpad}"""

    agent = initialize_agent(
        tools=tools,
        llm=llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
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

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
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
```

---

## 第5课：自定义工具

```python
"""
=============================================================
第5课：自定义工具 —— 让 Agent 拥有你定义的能力
=============================================================

🎯 学习目标：
   - 用 @tool 装饰器创建自定义工具
   - 用 StructuredTool 创建复杂工具
   - 理解工具描述的重要性

💡 核心概念：
   任何 Python 函数都可以变成 Agent 的工具！
   关键是写好函数的 docstring —— Agent 靠它来决策。
=============================================================
"""

import os
import json
import datetime
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import initialize_agent, AgentType
from langchain.tools import tool, StructuredTool
from langchain.pydantic_v1 import BaseModel, Field

load_dotenv()


# ==================== 方式1：@tool 装饰器（最简单） ====================

@tool
def get_current_time(timezone: str = "Asia/Shanghai") -> str:
    """
    获取当前的日期和时间。
    当用户询问现在几点、今天日期、当前时间时使用此工具。

    参数：
        timezone: 时区名称，默认为中国时区
    """
    now = datetime.datetime.now()
    return now.strftime(f"%Y年%m月%d日 %H:%M:%S （星期{'一二三四五六日'[now.weekday()]}）")


@tool
def calculate_bmi(height_cm: float, weight_kg: float) -> str:
    """
    计算BMI（身体质量指数）并给出健康建议。
    当用户提供身高体重并想知道BMI时使用此工具。

    参数：
        height_cm: 身高，单位厘米（如 175）
        weight_kg: 体重，单位公斤（如 70）
    """
    height_m = height_cm / 100
    bmi = weight_kg / (height_m ** 2)

    if bmi < 18.5:
        category = "偏瘦 🟡"
        advice = "建议适当增加营养摄入"
    elif bmi < 24:
        category = "正常 🟢"
        advice = "继续保持健康的生活方式"
    elif bmi < 28:
        category = "偏胖 🟠"
        advice = "建议控制饮食，增加运动"
    else:
        category = "肥胖 🔴"
        advice = "建议咨询医生，制定减重计划"

    return f"BMI = {bmi:.1f}，分类：{category}，建议：{advice}"


@tool
def unit_converter(value: float, from_unit: str, to_unit: str) -> str:
    """
    单位换算工具。支持长度、重量、温度的换算。
    当用户需要进行单位转换时使用此工具。

    参数：
        value: 数值
        from_unit: 原始单位 (km/mile/kg/lb/celsius/fahrenheit)
        to_unit: 目标单位
    """
    conversions = {
        ("km", "mile"): lambda x: x * 0.621371,
        ("mile", "km"): lambda x: x * 1.60934,
        ("kg", "lb"): lambda x: x * 2.20462,
        ("lb", "kg"): lambda x: x * 0.453592,
        ("celsius", "fahrenheit"): lambda x: x * 9 / 5 + 32,
        ("fahrenheit", "celsius"): lambda x: (x - 32) * 5 / 9,
        ("m", "ft"): lambda x: x * 3.28084,
        ("ft", "m"): lambda x: x * 0.3048,
    }

    key = (from_unit.lower(), to_unit.lower())
    if key in conversions:
        result = conversions[key](value)
        return f"{value} {from_unit} = {result:.4f} {to_unit}"
    else:
        return f"不支持从 {from_unit} 到 {to_unit} 的换算"


# ==================== 方式2：StructuredTool（更灵活） ====================

class WeatherInput(BaseModel):
    """天气查询的输入参数"""
    city: str = Field(description="城市名称，如 '北京'、'上海'")


def mock_weather(city: str) -> str:
    """模拟天气查询（教学用，实际项目中对接真实API）"""
    import random
    weather_data = {
        "condition": random.choice(["晴天 ☀️", "多云 ⛅", "小雨 🌧️"]),
        "temperature": random.randint(15, 35),
        "humidity": random.randint(30, 80),
    }
    return (
        f"{city}天气：{weather_data['condition']}，"
        f"温度{weather_data['temperature']}°C，"
        f"湿度{weather_data['humidity']}%"
    )


weather_tool = StructuredTool.from_function(
    func=mock_weather,
    name="weather_query",
    description="查询指定城市的天气情况。当用户问某个城市天气时使用。",
    args_schema=WeatherInput,
)


# ==================== 组装并运行 Agent ====================

def run_custom_tools_agent():
    """运行装备自定义工具的 Agent"""

    print("=" * 60)
    print("🛠️ 自定义工具 Agent")
    print("=" * 60)

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    # 把所有自定义工具放到一个列表里
    custom_tools = [
        get_current_time,
        calculate_bmi,
        unit_converter,
        weather_tool,
    ]

    # 展示工具清单
    print("\n📦 已装备的工具：")
    for t in custom_tools:
        print(f"   • {t.name}: {t.description[:60]}...")

    agent = initialize_agent(
        tools=custom_tools,
        llm=llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
        handle_parsing_errors=True,
    )

    # 测试各个工具
    test_queries = [
        "现在几点了？",
        "我身高175cm，体重80kg，我的BMI是多少？",
        "100公里等于多少英里？",
        "上海今天天气怎么样？",
    ]

    for query in test_queries:
        print(f"\n{'🔸' * 25}")
        print(f"❓ 问题：{query}")
        print(f"{'🔸' * 25}")

        result = agent.invoke({"input": query})
        print(f"✅ 回答：{result['output']}\n")


if __name__ == "__main__":
    run_custom_tools_agent()
```

---

## 第6课：不同Agent类型对比

```python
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

load_dotenv()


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

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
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
```

---

## 第7课：带记忆的Agent

```python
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

load_dotenv()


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

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    # 🔑 创建记忆组件
    memory = ConversationBufferMemory(
        memory_key="chat_history",
        return_messages=True,
    )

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
```

---

## 第8课：综合实战项目

```python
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

load_dotenv()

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
        self.llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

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
```

---

## README.md

```markdown
# 🤖 LangChain Agent 教学项目

> 从零开始，8节课掌握 AI Agent 核心概念

## 知识地图

```
第1课 基础LLM         → 认识 LLM 的能力边界
  │
第2课 工具(Tools)      → 给 LLM 装上"手和脚"
  │
第3课 第一个Agent      → ReAct 模式初体验
  │
第4课 深入Agent        → 揭秘 Prompt + 调试技巧
  │
第5课 自定义工具       → @tool 装饰器 + StructuredTool
  │
第6课 Agent类型对比    → 选择最适合的 Agent
  │
第7课 记忆系统         → 多轮对话 + 上下文记忆
  │
第8课 综合实战         → 智能研究助手完整项目
```

## 核心概念速查

### Agent 的三要素

```
Agent = 大脑(LLM) + 工具(Tools) + 决策逻辑(ReAct)
```

### ReAct 循环

```
Question → Thought → Action → Observation → ... → Final Answer
  提问       思考      行动       观察                最终答案
```

### 工具的本质

```python
Tool = 函数(func) + 名称(name) + 描述(description)
#                                    ↑
#                          Agent 靠描述来决策！
```

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Key
cp .env.example .env
# 编辑 .env，填入你的 OPENAI_API_KEY

# 3. 从第1课开始
python 01_basic_llm.py
```

## 常见问题

| 问题 | 解决方案 |
|------|---------|
| Agent 陷入循环 | 设置 `max_iterations=5` |
| 工具调用出错 | 开启 `handle_parsing_errors=True` |
| 回答不稳定 | 设置 `temperature=0` |
| Token 消耗大 | 使用 `ConversationBufferWindowMemory(k=5)` |
```

---

**每课核心要点一图总结：**

```
┌────────────────────────────────────────────────────────────┐
│                    Agent 完整架构                           │
│                                                            │
│   👤 用户输入                                               │
│      │                                                     │
│      ▼                                                     │
│   ┌──────────────────────────────────────┐                 │
│   │           🧠 Agent (大脑)             │                 │
│   │                                      │                 │
│   │   ┌────────┐    ┌────────────────┐   │                 │
│   │   │  LLM   │    │  Prompt模板     │   │                 │
│   │   │gpt-4o  │    │  ReAct指令     │   │                 │
│   │   └───┬────┘    └────────────────┘   │                 │
│   │       │                              │                 │
│   │   Thought → Action → Observation     │  🧠 Memory      │
│   │       │         │         │          │  (对话记忆)      │
│   └───────┼─────────┼─────────┼──────────┘                 │
│           │         │         │                             │
│           │    ┌────┴────┐    │                             │
│           │    │  Tools  │    │                             │
│           │    ├─────────┤    │                             │
│           │    │🔍 搜索  │────┘                             │
│           │    │🧮 计算  │                                  │
│           │    │📝 笔记  │                                  │
│           │    │🕐 时间  │                                  │
│           │    └─────────┘                                  │
│           ▼                                                │
│      📤 最终回答                                            │
└────────────────────────────────────────────────────────────┘
```

按顺序从第1课学到第8课，每课运行代码并观察 `verbose=True` 输出的思考过程，就能彻底理解 Agent 的工作原理。