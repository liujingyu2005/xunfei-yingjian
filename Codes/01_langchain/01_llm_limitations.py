"""
=============================================================
第1课：大模型的局限性 —— 为什么需要 LangChain？
=============================================================

🎯 学习目标：
   - 亲手验证 LLM 的三大硬伤
   - 理解 LangChain 存在的意义

💡 核心观点：
   LLM 很强大，但它不是万能的。
   LangChain 的作用 = 弥补 LLM 的短板。

   ┌─────────────────────────────────────────────┐
   │          LLM 的三大硬伤                       │
   │                                              │
   │  ❌ 知识截止  │  训练数据有截止日期             │
   │  ❌ 无法计算  │  数学运算经常出错               │
   │  ❌ 无法访问  │  不能读取你的私有文档            │
   │                                              │
   │          LangChain 的解法                     │
   │                                              │
   │  ✅ 搜索工具  │  接入搜索引擎获取实时信息        │
   │  ✅ 计算工具  │  调用计算器精确计算              │
   │  ✅ RAG      │  检索私有文档再生成答案           │
   └─────────────────────────────────────────────┘
=============================================================
"""

from config import get_llm, print_header, print_step


def main():
    print_header("第1课：大模型的局限性", "🔍")

    llm = get_llm()

    # ==================== 测试1：常识问答 ✅ ====================
    print_step(1, "常识问答 —— LLM 擅长的领域")
    response = llm.invoke("用一句话解释什么是二叉树")
    print(f"   ✅ 回答：{response.content}")
    print(f"   📌 结论：对于训练数据中包含的知识，LLM 表现优秀")

    # ==================== 测试2：实时信息 ❌ ====================
    print_step(2, "实时信息 —— LLM 的知识有截止日期")
    response = llm.invoke("今天是几号？今天的热搜新闻是什么？")
    print(f"   ❌ 回答：{response.content}")
    print(f"   📌 结论：LLM 不联网，不知道 '今天' 发生了什么")
    print(f"   💡 解法：LangChain 接入搜索工具 → 第6课 Agents")

    # ==================== 测试3：精确计算 ❌ ====================
    print_step(3, "复杂数学计算 —— LLM 不是计算器")
    response = llm.invoke(
        "请精确计算：7654.321 × 1234.567 = ？只给出数字结果"
    )
    correct = 7654.321 * 1234.567
    print(f"   ❌ LLM 的答案  ：{response.content}")
    print(f"   ✅ Python 精确值：{correct}")
    print(f"   📌 结论：LLM 做数学靠 '猜'，不靠 '算'")
    print(f"   💡 解法：LangChain 接入计算工具 → 第6课 Agents")

    # ==================== 测试4：私有数据 ❌ ====================
    print_step(4, "私有数据访问 —— LLM 没读过你的文件")
    response = llm.invoke("请总结 sample.txt 文件的内容")
    print(f"   ❌ 回答：{response.content[:150]}...")
    print(f"   📌 结论：LLM 无法读取你本地的任何文件")
    print(f"   💡 解法：LangChain RAG 技术 → 第7课 RAG")

    # ==================== 总结 ====================
    print(f"\n{'=' * 60}")
    print("📖 本课总结：")
    print()
    print("   LLM 的本质 = 超级强大的 '文字接龙' 机器")
    print("   它擅长：理解语义、生成文本、翻译、总结")
    print("   它不能：联网搜索、精确计算、读取文件")
    print()
    print("   LangChain = 给 LLM 装上手和脚的工具箱")
    print("   接下来我们逐个学习 LangChain 的四大核心组件：")
    print("   Models → Prompts → Chains → Agents")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
