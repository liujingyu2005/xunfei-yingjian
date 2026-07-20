from pathlib import Path
from docx import Document


TEMPLATE = Path(r"C:\Users\888888\Desktop\changsha\团队实训周报模板-26年.docx")
OUTPUT = Path(r"D:\ai_voice_project\report\weekly_report_filled.docx")


def set_paragraph(paragraph, text):
    paragraph.text = text


def main():
    doc = Document(str(TEMPLATE))

    if len(doc.paragraphs) >= 5:
        set_paragraph(doc.paragraphs[1], "第 1 周 ｜ 2026年7月13日—2026年7月19日")
        set_paragraph(
            doc.paragraphs[4],
            "本周总体完成度：100%    本周关键成果：完成 RAG 知识库联调、本地模型迁移、启动脚本重构和 LangChain 演示",
        )

    t0 = doc.tables[0]
    t0.cell(0, 1).text = "讯飞星火智能硬件产品助理"
    t0.cell(0, 3).text = "第三组"
    t0.cell(1, 1).text = "姓名：刘靖宇  学号：23120030138"
    t0.cell(1, 3).text = "2026年7月18日"
    t0.cell(2, 1).text = "杨嘉伟2312030159"
    t0.cell(2, 3).text = "李进丽"

    t1 = doc.tables[1]
    rows_1 = [
        (
            "1",
            "完成 RAG 知识库底座搭建与前后端联调",
            "刘靖宇",
            "100%",
            "完成 FastAPI 后端、Vue 前端、Milvus Lite、BGE 嵌入模型集成，知识库成功入库并可检索问答",
            "☑完成 □进行中 □未完成",
        ),
        (
            "2",
            "完成本地模型迁移与启动流程整理",
            "刘靖宇",
            "100%",
            "将 BGE 和 Qwen 模型迁移到 D 盘项目目录，统一模型路径，重构 start.bat 与 start-local-llm.bat",
            "☑完成 □进行中 □未完成",
        ),
        (
            "3",
            "完成检索策略与流式问答增强",
            "刘靖宇",
            "100%",
            "新增 /api/qa-stream、HyDE / Rewrite / Multi-Query 策略和推理过程展示，问答体验进一步完善",
            "☑完成 □进行中 □未完成",
        ),
    ]
    for i, vals in enumerate(rows_1, start=1):
        for j, text in enumerate(vals):
            t1.cell(i, j).text = text

    t2 = doc.tables[2]
    issues = [
        (
            "前端曾出现 ERR_CONNECTION_REFUSED，页面无法连接后端",
            "切换到 ai_voice conda 环境并使用 python -m uvicorn 重启后端，确认 8000 端口正常监听",
            "措施：将启动脚本固定为环境内启动并增加端口检查\n负责人：刘靖宇",
            "无",
        ),
        (
            "本地模型与路径兼容性问题，曾出现模型加载和缓存依赖的兼容报错",
            "将模型迁移到 D 盘项目目录，统一解析本地快照路径，并清理 C 盘残留缓存",
            "措施：继续补齐 Qwen 本地聊天回归测试\n负责人：刘靖宇",
            "无",
        ),
    ]
    for i, vals in enumerate(issues, start=1):
        for j, text in enumerate(vals):
            t2.cell(i, j).text = text

    t3 = doc.tables[3]
    plans = [
        (
            "1",
            "完成本地 Qwen 模型聊天功能回归测试",
            "刘靖宇",
            "7月20日",
            "本地模型可直接启动并回答，且不依赖讯飞云端 API",
        ),
        (
            "2",
            "补充前后端接口与入库功能回归测试",
            "刘靖宇",
            "7月22日",
            "上传、URL 入库、检索测试、问答页面均可稳定返回，无 500 / 连接错误",
        ),
        (
            "3",
            "更新项目使用说明与一键启动文档",
            "刘靖宇",
            "7月24日",
            "README 和启动脚本说明完整，能按步骤完成环境、模型和服务启动",
        ),
    ]
    for i, vals in enumerate(plans, start=1):
        for j, text in enumerate(vals):
            t3.cell(i, j).text = text

    t4 = doc.tables[4]
    t4.cell(0, 1).text = (
        "完成 RAG 全链路从入库、检索、问答到前端展示的联调，进一步掌握了 Milvus Lite、本地模型路径管理、流式响应和 LangChain 链式调用的实践方法。"
    )
    t4.cell(1, 1).text = (
        "后续需要把模型校验、端口自检、日志输出和错误提示做得更完整，减少服务器报错对功能判断的干扰。\n"
        "同时继续补齐本地 Qwen 聊天的稳定性测试，保证前后端与模型侧都能独立验证。"
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUTPUT))
    print(OUTPUT)


if __name__ == "__main__":
    main()
