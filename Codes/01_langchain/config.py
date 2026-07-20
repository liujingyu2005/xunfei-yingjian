"""
=============================================================
公共配置模块 —— DeepSeek 连接管理
=============================================================
所有课程文件都从这里导入 LLM 实例，
修改模型只需改这一个文件。
=============================================================
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()


def get_llm(temperature: float = 0, model: str = "lite") -> ChatOpenAI:
    """
    获取讯飞星火 LLM 实例

    讯飞星火兼容 OpenAI API 格式，所以直接用 ChatOpenAI 类，
    只需要把 base_url 指向讯飞星火的服务器即可。

    ┌────────────────────────────────────────────┐
    │  OpenAI API 格式（行业标准）                  │
    │                                             │
    │  ChatOpenAI ──→ api.openai.com   (OpenAI)   │
    │  ChatOpenAI ──→ spark-api-open.xf-yun.com   │  ← 我们用这个
    │  ChatOpenAI ──→ 其他兼容服务器               │
    └────────────────────────────────────────────┘
    """
    return ChatOpenAI(
        model=model,
        api_key="UkGqDHjRtnWSwBXdrqQX:gaNAFqYmLAnOrotmUZoR",
        base_url="https://spark-api-open.xf-yun.com/v1",
        temperature=temperature,
    )


def print_header(title: str, emoji: str = "📘"):
    """打印统一格式的课程标题"""
    print(f"\n{'=' * 60}")
    print(f"{emoji} {title}")
    print(f"{'=' * 60}\n")


def print_step(step_num: int, desc: str):
    """打印步骤标题"""
    print(f"\n{'─' * 50}")
    print(f"📌 Step {step_num}：{desc}")
    print(f"{'─' * 50}")
