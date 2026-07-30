"""Build structured SOP and video-scene JSON from RAG search results."""

from __future__ import annotations

import re
from typing import Any

from rag_pipeline import config
from rag_pipeline.embed_bge import BGEEmbedder
from rag_pipeline.qa import get_reranker
from rag_pipeline.store_milvus import search


STEP_VERBS = ("打开", "点击", "选择", "连接", "输入", "确认", "进入", "设置", "检查", "重启", "扫描")


def _compact(text: str, limit: int = 90) -> str:
    text = re.sub(r"\s+", " ", text or "").strip(" -#\t\r\n")
    return text if len(text) <= limit else text[:limit].rstrip() + "..."


def _is_wifi_task(task_goal: str) -> bool:
    q = task_goal.lower()
    return any(key in q for key in ("wi-fi", "wifi", "无线", "网络", "联网"))


def _source_refs(hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    refs = []
    for hit in hits[:6]:
        refs.append(
            {
                "source": hit.get("source"),
                "heading_path": hit.get("heading_path"),
                "score": float(hit.get("score") or 0),
                "text": _compact(hit.get("text") or "", 220),
            }
        )
    return refs


def _candidate_lines(hits: list[dict[str, Any]], task_goal: str) -> list[str]:
    keywords = [w for w in re.split(r"[\s,，。/]+", task_goal) if len(w) >= 2]
    if _is_wifi_task(task_goal):
        keywords.extend(["Wi-Fi", "wifi", "无线", "网络", "连接", "设置"])

    lines: list[str] = []
    for hit in hits:
        text = (hit.get("text") or "").replace("\r", "\n")
        for raw in re.split(r"[\n。；;]", text):
            line = _compact(raw, 120)
            if len(line) < 4:
                continue
            if any(k.lower() in line.lower() for k in keywords) or any(v in line for v in STEP_VERBS):
                if line not in lines:
                    lines.append(line)
    return lines[:8]


def _steps_from_hits(task_goal: str, product_model: str, hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if _is_wifi_task(task_goal):
        source = hits[0].get("source") if hits else None
        return [
            {
                "step_no": 1,
                "action": "打开设备并进入设置页面",
                "target": product_model or "目标设备",
                "expected_result": "页面显示网络或连接相关设置入口",
                "screen_requirement": "需要录制进入设置页面的真实操作画面",
                "voice_text": "首先，打开设备并进入设置页面。",
                "subtitle": "第一步：打开设置",
                "source": source,
            },
            {
                "step_no": 2,
                "action": "进入网络设置并选择 Wi-Fi",
                "target": "Wi-Fi 或无线网络入口",
                "expected_result": "系统显示可用无线网络列表",
                "screen_requirement": "需要录制选择 Wi-Fi 菜单和网络列表的画面",
                "voice_text": "然后，进入网络设置，选择需要连接的 Wi-Fi。",
                "subtitle": "第二步：选择 Wi-Fi",
                "source": source,
            },
            {
                "step_no": 3,
                "action": "选择目标无线网络并输入密码",
                "target": "目标 Wi-Fi 网络",
                "expected_result": "设备开始发起连接",
                "screen_requirement": "需要录制选择网络和输入密码过程，密码画面需脱敏",
                "voice_text": "选择目标无线网络，按提示输入密码。",
                "subtitle": "第三步：输入密码",
                "source": source,
            },
            {
                "step_no": 4,
                "action": "确认连接状态",
                "target": "网络状态提示",
                "expected_result": "设备显示已连接或可正常访问网络功能",
                "screen_requirement": "需要录制连接成功提示或网络状态图标",
                "voice_text": "最后，确认设备显示已连接，或网络功能可以正常使用。",
                "subtitle": "第四步：确认连接",
                "source": source,
            },
        ]

    lines = _candidate_lines(hits, task_goal)
    steps: list[dict[str, Any]] = []
    for idx, line in enumerate(lines[:6], start=1):
        action = line
        steps.append(
            {
                "step_no": idx,
                "action": action,
                "target": product_model or "目标产品",
                "expected_result": "完成该步骤后进入下一操作环节",
                "screen_requirement": "需要补充对应的真实操作素材或录屏素材",
                "voice_text": f"第{idx}步，{action}",
                "subtitle": f"第{idx}步：{_compact(action, 18)}",
                "source": hits[0].get("source") if hits else None,
            }
        )

    if steps:
        return steps

    return [
        {
            "step_no": 1,
            "action": f"根据资料确认“{task_goal}”的操作入口",
            "target": product_model or "目标产品",
            "expected_result": "确认可执行的操作路径",
            "screen_requirement": "需要人工补充操作素材",
            "voice_text": f"首先，确认{task_goal}的操作入口。",
            "subtitle": "第一步：确认入口",
            "source": hits[0].get("source") if hits else None,
        }
    ]


def _common_errors(task_goal: str) -> list[dict[str, str]]:
    if _is_wifi_task(task_goal):
        return [
            {"symptom": "搜索不到 Wi-Fi", "solution": "确认路由器已开启，并让设备靠近路由器后重新搜索"},
            {"symptom": "密码输入后连接失败", "solution": "检查密码大小写和网络频段，必要时重启设备后重试"},
        ]
    return [
        {"symptom": "找不到对应入口", "solution": "确认产品型号和系统版本，并回到主界面重新进入功能菜单"},
    ]


def generate_sop(
    task_goal: str,
    *,
    product_model: str = "",
    top_k: int = config.TOP_K_RECALL,
    top_n: int = 5,
    embedder: BGEEmbedder | None = None,
) -> dict[str, Any]:
    query = f"{product_model} {task_goal} 操作步骤 设置 方法 常见问题".strip()
    hits = search(query, top_k=top_k, embedder=embedder)
    reranked = False
    if hits:
        try:
            hits = get_reranker().rerank(query, hits, top_n=top_n)
            reranked = True
        except Exception:
            hits = hits[:top_n]

    steps = _steps_from_hits(task_goal, product_model, hits)
    confidence = "high" if reranked and len(hits) >= 3 else "medium" if hits else "low"
    preconditions = [
        "已确认产品型号和系统版本",
        "设备电量充足并处于可操作状态",
        "已准备真实操作素材或录屏素材",
    ]
    if _is_wifi_task(task_goal):
        preconditions.append("已确认目标 Wi-Fi 可用，并准备好网络密码")

    return {
        "task_title": task_goal,
        "product_model": product_model,
        "preconditions": preconditions,
        "steps": steps,
        "expected_result": f"用户可以按步骤完成“{task_goal}”，并看到明确的完成状态",
        "common_errors": _common_errors(task_goal),
        "safety_notes": [
            "涉及账号、密码、二维码、序列号等敏感信息时，视频画面需要脱敏",
            "所有步骤必须经过人工审核后再进入视频生成流程",
        ],
        "sources": _source_refs(hits),
        "confidence": confidence,
    }


def build_video_script(sop: dict[str, Any]) -> dict[str, Any]:
    title = sop["task_title"]
    product_model = sop.get("product_model", "")
    scenes: list[dict[str, Any]] = [
        {
            "type": "title",
            "duration": 3,
            "text": title,
            "voice": f"本视频演示{title}。",
            "subtitle": title,
            "transition": "fade",
        }
    ]

    for step in sop.get("steps", []):
        step_no = int(step.get("step_no") or len(scenes))
        scenes.append(
            {
                "type": "hardware_video",
                "duration": 8,
                "asset": f"step_{step_no:02d}.mp4",
                "voice": step.get("voice_text") or f"第{step_no}步，{step.get('action', '')}",
                "subtitle": step.get("subtitle") or f"第{step_no}步",
                "transition": "cut",
                "overlay": step.get("expected_result") or None,
                "highlight_area": step.get("screen_requirement") or None,
            }
        )

    for note in sop.get("safety_notes", [])[:1]:
        scenes.append(
            {
                "type": "warning",
                "duration": 5,
                "text": note,
                "voice": f"注意，{note}",
                "subtitle": "注意事项",
                "transition": "fade",
            }
        )

    scenes.append(
        {
            "type": "result_check",
            "duration": 5,
            "text": sop.get("expected_result", "操作完成"),
            "voice": sop.get("expected_result", "操作完成"),
            "subtitle": "完成状态确认",
            "transition": "fade",
        }
    )

    return {
        "title": title,
        "product_model": product_model,
        "scenes": scenes,
        "sop": sop,
        "render_status": "script_ready",
        "notes": [
            "当前已生成可审核的 OpenMAIC 风格 scene JSON",
            "MP4 导出需要继续接入 render-service、TTS 和真实操作素材",
        ],
    }
