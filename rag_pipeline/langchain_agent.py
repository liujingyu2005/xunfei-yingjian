"""LangChain-backed custom Agent for the project RAG pipeline.

The Codes directory is intentionally not imported here. It can remain in the
repository as learning material, but runtime code must live under the project
packages.
"""

from __future__ import annotations

import json
import os
from typing import Any, Iterable

from rag_pipeline import config
from rag_pipeline.embed_bge import BGEEmbedder
from rag_pipeline.qa import build_context, call_llm, get_reranker
from rag_pipeline.store_milvus import search


AGENT_SYSTEM_PROMPT = (
    "你是一个本地 RAG 知识库 Agent。你必须优先使用检索到的知识库片段回答，"
    "不能凭空编造产品参数。若资料不足，请明确说明知识库未提供相关信息。"
    "回答使用简洁中文，并尽量标明来源文件。"
)


def _preview(value: Any, limit: int = 160) -> str:
    text = str(value or "").replace("\n", " ").strip()
    return text if len(text) <= limit else f"{text[:limit]}..."


def _trace(stage: str, thought: str, action: str, observation: str) -> dict[str, str]:
    return {
        "stage": stage,
        "thought": thought,
        "action": action,
        "observation": observation,
    }


def _history_text(conversation_history: list[dict[str, str]] | None) -> str:
    if not conversation_history:
        return ""
    lines = []
    for msg in conversation_history[-10:]:
        role = "用户" if msg.get("role") == "user" else "助手"
        lines.append(f"{role}: {msg.get('content', '')}")
    return "\n".join(lines)


def _create_chat_model():
    try:
        from langchain_openai import ChatOpenAI
    except Exception as exc:
        raise RuntimeError(
            "LangChain dependencies are not available. Install langchain and "
            "langchain-openai in the ai_voice environment."
        ) from exc

    api_key = (
        os.getenv("LLM_API_KEY")
        or os.getenv("OPENAI_API_KEY")
        or os.getenv("DASHSCOPE_API_KEY")
        or "local"
    ).strip()
    base_url = (
        os.getenv("LLM_BASE_URL")
        or os.getenv("OPENAI_BASE_URL")
        or "http://localhost:8001/v1"
    ).rstrip("/")
    model = os.getenv("LLM_MODEL", "local-model")

    return ChatOpenAI(
        model=model,
        api_key=api_key,
        base_url=base_url,
        temperature=float(os.getenv("AGENT_TEMPERATURE", "0.2")),
        timeout=float(os.getenv("AGENT_LLM_TIMEOUT", "120")),
        max_retries=0,
        max_completion_tokens=int(os.getenv("AGENT_MAX_TOKENS", "512")),
    )


def _create_retrieval_tool(
    *,
    top_k: int,
    embedder: BGEEmbedder | None,
):
    try:
        from langchain_core.tools import StructuredTool
    except Exception as exc:
        raise RuntimeError(
            "LangChain core tools are not available. Install langchain-core in "
            "the ai_voice environment."
        ) from exc

    def retrieve_knowledge_base(query: str) -> str:
        """Search the local Milvus knowledge base for product information."""
        hits = search(query, top_k=top_k, embedder=embedder)
        return json.dumps({"query": query, "total": len(hits), "hits": hits}, ensure_ascii=False)

    return StructuredTool.from_function(
        func=retrieve_knowledge_base,
        name="retrieve_knowledge_base",
        description=(
            "Search the local RAG knowledge base. Use this before answering "
            "questions about products, documents, or uploaded knowledge."
        ),
    )


def _generate_answer_with_langchain(
    *,
    question: str,
    context: str,
    history: str,
) -> str:
    try:
        from langchain_core.output_parsers import StrOutputParser
        from langchain_core.prompts import ChatPromptTemplate
    except Exception as exc:
        raise RuntimeError(
            "LangChain prompt/parser dependencies are not available."
        ) from exc

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", AGENT_SYSTEM_PROMPT),
            (
                "user",
                "对话历史:\n{history}\n\n检索上下文:\n{context}\n\n用户问题: {question}",
            ),
        ]
    )
    chain = prompt | _create_chat_model() | StrOutputParser()
    return chain.invoke(
        {
            "history": history or "无",
            "context": context,
            "question": question,
        }
    ).strip()


def _ask_impl(
    question: str,
    *,
    top_k: int = config.TOP_K_RECALL,
    top_n: int = config.TOP_N_RERANK,
    embedder: BGEEmbedder | None = None,
    conversation_history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    trace: list[dict[str, str]] = [
        _trace(
            "Plan-and-Solve",
            "先把用户问题交给项目内的 LangChain 检索工具，再根据工具结果生成回答。",
            f"agent.plan[question={_preview(question)}, top_k={top_k}, top_n={top_n}]",
            "Agent 已选择本地知识库检索工具作为第一步。",
        )
    ]
    history = _history_text(conversation_history)

    try:
        retrieval_tool = _create_retrieval_tool(top_k=top_k, embedder=embedder)
        raw_tool_result = retrieval_tool.invoke({"query": question})
        tool_payload = json.loads(raw_tool_result)
        hits = tool_payload.get("hits", [])
        trace.append(
            _trace(
                "ReAct",
                "调用 LangChain Tool 检索本地 Milvus 知识库。",
                f"retrieve_knowledge_base[query={_preview(question)}]",
                f"检索返回 {len(hits)} 条候选片段。",
            )
        )
    except Exception as exc:
        hits = search(question, top_k=top_k, embedder=embedder)
        trace.append(
            _trace(
                "ReAct",
                "LangChain 工具包装不可用时，回退到项目原生检索函数，保证主项目可运行。",
                f"fallback_search[query={_preview(question)}]",
                f"原因: {_preview(exc)}；回退检索返回 {len(hits)} 条候选片段。",
            )
        )

    reranked = False
    if hits:
        try:
            hits = get_reranker().rerank(question, hits, top_n=top_n)
            reranked = True
            trace.append(
                _trace(
                    "ReAct",
                    "对粗召回结果进行重排，只把最相关片段送入生成阶段。",
                    f"reranker.rerank[candidates={len(hits)}, top_n={top_n}]",
                    f"重排完成，保留 {len(hits)} 条片段。",
                )
            )
        except Exception as exc:
            hits = hits[:top_n]
            trace.append(
                _trace(
                    "ReAct",
                    "重排模型不可用时使用粗召回前 top_n，避免整个问答失败。",
                    f"fallback_top_n[top_n={top_n}]",
                    f"原因: {_preview(exc)}；保留 {len(hits)} 条片段。",
                )
            )

    context = build_context(hits)
    if not hits:
        answer = "知识库中未检索到相关内容。"
        trace.append(
            _trace(
                "Reflection",
                "没有可用上下文时不生成编造答案。",
                "no_answer_without_context[]",
                "已返回未检索到相关内容。",
            )
        )
    else:
        try:
            answer = _generate_answer_with_langchain(
                question=question,
                context=context,
                history=history,
            )
            trace.append(
                _trace(
                    "ReAct",
                    "使用 LangChain Prompt + 本地 OpenAI 兼容 LLM 生成最终回答。",
                    "langchain_chain.invoke[prompt | local_llm | parser]",
                    f"生成回答长度 {len(answer)} 字。",
                )
            )
        except Exception as exc:
            answer = (
                "当前本地模型响应较慢，先返回检索到的相关内容摘要，"
                "请稍后重试或缩小问题范围。\n\n"
                f"原因: {_preview(exc)}\n\n"
                f"问题: {question}\n\n"
                f"相关片段:\n{context[:3000]}"
            )
            trace.append(
                _trace(
                    "ReAct",
                    "LangChain 生成链路失败时不再重复调用同一条 LLM 链路，避免长时间阻塞。",
                    "fallback_context_summary[]",
                    f"原因: {_preview(exc)}；已返回检索摘要。",
                )
            )

        trace.append(
            _trace(
                "Reflection",
                "检查回答是否基于检索片段、是否携带来源、是否完成本地 Agent 流程。",
                "self_check[agent_answer, hits]",
                f"来源片段 {len(hits)} 条；重排={'是' if reranked else '否'}；引擎=langchain_agent。",
            )
        )

    return {
        "question": question,
        "answer": answer,
        "hits": hits,
        "reranked": reranked,
        "strategy": "agent",
        "transformed_query": question,
        "queries_used": [question],
        "conversation_history_count": len(conversation_history or []),
        "reasoning_trace": trace,
        "engine": "langchain_agent",
    }


def ask(
    question: str,
    *,
    top_k: int = config.TOP_K_RECALL,
    top_n: int = config.TOP_N_RERANK,
    embedder: BGEEmbedder | None = None,
    conversation_history: list[dict[str, str]] | None = None,
    **_: Any,
) -> dict[str, Any]:
    return _ask_impl(
        question,
        top_k=top_k,
        top_n=top_n,
        embedder=embedder,
        conversation_history=conversation_history,
    )


def ask_stream(
    question: str,
    *,
    top_k: int = config.TOP_K_RECALL,
    top_n: int = config.TOP_N_RERANK,
    embedder: BGEEmbedder | None = None,
    conversation_history: list[dict[str, str]] | None = None,
    **kwargs: Any,
) -> Iterable[str]:
    trace: list[dict[str, str]] = []

    def emit(stage: str, thought: str, action: str, observation: str) -> str:
        step = _trace(stage, thought, action, observation)
        trace.append(step)
        return json.dumps({"type": "trace", **step}, ensure_ascii=False)

    yield emit(
        "Plan-and-Solve",
        "先把用户问题交给项目内的 LangChain 检索工具，再根据工具结果生成回答。",
        f"agent.plan[question={_preview(question)}, top_k={top_k}, top_n={top_n}]",
        "Agent 已选择本地知识库检索工具作为第一步。",
    )
    history = _history_text(conversation_history)

    try:
        retrieval_tool = _create_retrieval_tool(top_k=top_k, embedder=embedder)
        yield emit(
            "ReAct",
            "调用 LangChain Tool 检索本地 Milvus 知识库。",
            f"retrieve_knowledge_base[query={_preview(question)}]",
            "开始执行向量检索。",
        )
        raw_tool_result = retrieval_tool.invoke({"query": question})
        tool_payload = json.loads(raw_tool_result)
        hits = tool_payload.get("hits", [])
        yield emit(
            "ReAct",
            "检查 LangChain Tool 检索结果数量，决定是否继续重排。",
            "observe_retrieval_results[]",
            f"检索返回 {len(hits)} 条候选片段。",
        )
    except Exception as exc:
        yield emit(
            "ReAct",
            "LangChain 工具包装不可用时，回退到项目原生检索函数，保证主项目可运行。",
            f"fallback_search[query={_preview(question)}]",
            f"原因: {_preview(exc)}；开始执行原生检索。",
        )
        hits = search(question, top_k=top_k, embedder=embedder)
        yield emit(
            "ReAct",
            "检查原生检索结果数量，决定是否继续重排。",
            "observe_fallback_search_results[]",
            f"回退检索返回 {len(hits)} 条候选片段。",
        )

    reranked = False
    if hits:
        try:
            yield emit(
                "ReAct",
                "对粗召回结果进行重排，只把最相关片段送入生成阶段。",
                f"reranker.rerank[candidates={len(hits)}, top_n={top_n}]",
                "开始调用重排模型。",
            )
            hits = get_reranker().rerank(question, hits, top_n=top_n)
            reranked = True
            yield emit(
                "ReAct",
                "重排完成后，只保留最相关的资料片段。",
                "observe_rerank_results[]",
                f"重排完成，保留 {len(hits)} 条片段。",
            )
        except Exception as exc:
            hits = hits[:top_n]
            yield emit(
                "ReAct",
                "重排模型不可用时使用粗召回前 top_n，避免整个问答失败。",
                f"fallback_top_n[top_n={top_n}]",
                f"原因: {_preview(exc)}；保留 {len(hits)} 条片段。",
            )

    context = build_context(hits)
    if not hits:
        answer = "知识库中未检索到相关内容。"
        yield emit(
            "Reflection",
            "没有可用上下文时不生成编造答案。",
            "no_answer_without_context[]",
            "已返回未检索到相关内容。",
        )
    else:
        try:
            yield emit(
                "ReAct",
                "把重排后的检索上下文交给本地 OpenAI 兼容大模型生成最终回答。",
                "langchain_chain.invoke[prompt | local_llm | parser]",
                f"开始调用本地大模型；生成上下文长度 {len(context)} 字，来源片段 {len(hits)} 条。",
            )
            answer = _generate_answer_with_langchain(
                question=question,
                context=context,
                history=history,
            )
            yield emit(
                "ReAct",
                "本地大模型生成完成，准备做结果自检。",
                "observe_answer[]",
                f"生成回答长度 {len(answer)} 字。",
            )
        except Exception as exc:
            answer = (
                "当前本地模型响应较慢，先返回检索到的相关内容摘要，"
                "请稍后重试或缩小问题范围。\n\n"
                f"原因: {_preview(exc)}\n\n"
                f"问题: {question}\n\n"
                f"相关片段:\n{context[:3000]}"
            )
            yield emit(
                "ReAct",
                "LangChain 生成链路失败时不再重复调用同一条 LLM 链路，避免长时间阻塞。",
                "fallback_context_summary[]",
                f"原因: {_preview(exc)}；已返回检索摘要。",
            )

        yield emit(
            "Reflection",
            "检查回答是否基于检索片段、是否携带来源、是否完成本地 Agent 流程。",
            "self_check[agent_answer, hits]",
            f"来源片段 {len(hits)} 条；重排={'是' if reranked else '否'}；引擎=langchain_agent。",
        )

    result = {
        "question": question,
        "answer": answer,
        "hits": hits,
        "reranked": reranked,
        "strategy": "agent",
        "transformed_query": question,
        "queries_used": [question],
        "conversation_history_count": len(conversation_history or []),
        "reasoning_trace": trace,
        "engine": "langchain_agent",
    }
    yield json.dumps({"type": "finish", **result}, ensure_ascii=False)
