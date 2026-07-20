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
from pydantic import BaseModel, Field

load_dotenv(override=True)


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

    llm = ChatOpenAI(model="deepseek-chat", temperature=0)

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
        agent=AgentType.STRUCTURED_CHAT_ZERO_SHOT_REACT_DESCRIPTION,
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