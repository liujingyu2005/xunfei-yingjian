import os
import requests
import json
import time

# API 地址
API_BASE_URL = os.getenv("LOCAL_LLM_BASE_URL", "http://localhost:8001")
CHAT_COMPLETIONS_URL = f"{API_BASE_URL}/v1/chat/completions"

def test_health_check():
    """测试健康检查"""
    print("=" * 50)
    print("1. 测试健康检查...")
    try:
        response = requests.get(API_BASE_URL, timeout=5)
        print(f"状态码: {response.status_code}")
        print(f"响应: {response.json()}")
        print("✓ 健康检查通过\n")
        return True
    except Exception as e:
        print(f"✗ 健康检查失败: {e}\n")
        return False

def test_chat_completion():
    """测试对话完成 API"""
    print("=" * 50)
    print("2. 测试对话完成 API...")

    headers = {
        "Content-Type": "application/json"
    }

    payload = {
        "model": "local-model",
        "messages": [
            {"role": "system", "content": "You are Qwen, created by Alibaba Cloud."},
            {"role": "user", "content": "你好，请用一句话介绍你自己。"}
        ],
        "temperature": 0.7,
        "max_tokens": 100,
        "stream": False
    }

    try:
        start_time = time.time()
        response = requests.post(
            CHAT_COMPLETIONS_URL,
            headers=headers,
            json=payload,
            timeout=60
        )
        end_time = time.time()

        print(f"状态码: {response.status_code}")
        print(f"耗时: {end_time - start_time:.2f}秒")

        if response.status_code == 200:
            result = response.json()
            print(f"\n请求ID: {result['id']}")
            print(f"模型: {result['model']}")
            print(f"Token使用: {result['usage']['prompt_tokens']} (提示) + {result['usage']['completion_tokens']} (完成) = {result['usage']['total_tokens']} (总计)")
            print(f"\n回答:\n{result['choices'][0]['message']['content']}")
            print("✓ 对话测试通过\n")
            return result
        else:
            print(f"✗ 请求失败: {response.text}\n")
            return None

    except Exception as e:
        print(f"✗ 对话测试失败: {e}\n")
        return None

def test_multi_turn_chat():
    """测试多轮对话"""
    print("=" * 50)
    print("3. 测试多轮对话...")

    headers = {
        "Content-Type": "application/json"
    }

    # 多轮对话历史
    conversation = [
        {"role": "system", "content": "You are Qwen, created by Alibaba Cloud."},
        {"role": "user", "content": "什么是Python？"},
        {"role": "assistant", "content": "Python是一种高级编程语言。"},
        {"role": "user", "content": "那什么是机器学习呢？"}
    ]

    payload = {
        "model": "local-model",
        "messages": conversation,
        "temperature": 0.7,
        "max_tokens": 150
    }

    try:
        response = requests.post(
            CHAT_COMPLETIONS_URL,
            headers=headers,
            json=payload,
            timeout=60
        )

        if response.status_code == 200:
            result = response.json()
            print(f"\n回答:\n{result['choices'][0]['message']['content']}")
            print("✓ 多轮对话测试通过\n")
            return True
        else:
            print(f"✗ 多轮对话测试失败: {response.text}\n")
            return False

    except Exception as e:
        print(f"✗ 多轮对话测试失败: {e}\n")
        return False

def test_with_openai_client():
    """使用 OpenAI 客户端格式测试"""
    print("=" * 50)
    print("4. 使用 OpenAI 格式测试...")

    try:
        from openai import OpenAI

        client = OpenAI(
            base_url=API_BASE_URL + "/v1",
            api_key="not-needed"  # 本地 API 不需要真实 key
        )

        response = client.chat.completions.create(
            model="local-model",
            messages=[
                {"role": "system", "content": "You are Qwen, created by Alibaba Cloud."},
                {"role": "user", "content": "1+1等于几？"}
            ],
            temperature=0.7,
            max_tokens=50
        )

        print(f"回答: {response.choices[0].message.content}")
        print("✓ OpenAI 客户端测试通过\n")
        return True

    except ImportError:
        print("⚠ 未安装 openai 库，跳过此测试\n")
        return None
    except Exception as e:
        print(f"✗ OpenAI 客户端测试失败: {e}\n")
        return False

def test_long_text():
    """测试长文本输入"""
    print("=" * 50)
    print("5. 测试长文本输入...")

    headers = {
        "Content-Type": "application/json"
    }

    long_prompt = """请详细介绍一下人工智能的发展历史，包括以下方面：
1. 人工智能的起源
2. 早期发展阶段
3. 现代AI的突破
4. 未来的发展趋势

请用简洁的语言总结。"""

    payload = {
        "model": "local-model",
        "messages": [
            {"role": "system", "content": "你是一个知识渊博的助手。"},
            {"role": "user", "content": long_prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 300
    }

    try:
        start_time = time.time()
        response = requests.post(
            CHAT_COMPLETIONS_URL,
            headers=headers,
            json=payload,
            timeout=120
        )
        end_time = time.time()

        if response.status_code == 200:
            result = response.json()
            print(f"耗时: {end_time - start_time:.2f}秒")
            print(f"\n回答:\n{result['choices'][0]['message']['content']}")
            print("✓ 长文本测试通过\n")
            return True
        else:
            print(f"✗ 长文本测试失败: {response.text}\n")
            return False

    except Exception as e:
        print(f"✗ 长文本测试失败: {e}\n")
        return False

if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("开始测试本地 LLM API")
    print("=" * 50 + "\n")

    # 运行所有测试
    results = []

    results.append(("健康检查", test_health_check()))

    if results[-1][1]:  # 如果健康检查通过
        results.append(("基础对话", test_chat_completion()))
        results.append(("多轮对话", test_multi_turn_chat()))
        results.append(("OpenAI客户端", test_with_openai_client()))
        results.append(("长文本", test_long_text()))

    # 汇总结果
    print("\n" + "=" * 50)
    print("测试结果汇总")
    print("=" * 50)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{name}: {status}")

    print(f"\n总计: {passed}/{total} 通过")
    print("=" * 50)
