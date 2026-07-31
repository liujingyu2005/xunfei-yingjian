"""RAG QA: retrieve from Milvus, rerank with cross-encoder, then call LLM."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

import requests

from rag_pipeline import config
from rag_pipeline.embed_bge import BGEEmbedder
from rag_pipeline.model_paths import resolve_local_snapshot
from rag_pipeline.store_milvus import search
from rag_pipeline.query_transform import (
    get_hyde_generator,
    get_query_rewriter,
    get_multi_query_expander,
    merge_results,
)

SYSTEM_PROMPT = (
    "你是智能产品知识库助手。请仅依据给定「检索上下文」回答用户问题。"
    "若上下文不足以回答，明确说明「知识库中未找到相关信息」。"
    "回答使用简洁中文，必要时分点列出，并标明信息来源文件名。"
)


def _preview(value: Any, limit: int = 160) -> str:
    text = str(value or "").replace("\n", " ").strip()
    return text if len(text) <= limit else f"{text[:limit]}..."


def _add_trace(
    trace: list[dict[str, str]],
    *,
    stage: str,
    thought: str,
    action: str,
    observation: str,
) -> None:
    trace.append(
        {
            "stage": stage,
            "thought": thought,
            "action": action,
            "observation": observation,
        }
    )


def _print_reasoning_trace(trace: list[dict[str, str]]) -> None:
    print("\n=== Agent Reasoning Trace ===", file=sys.stdout)
    for idx, step in enumerate(trace, 1):
        print(f"[{idx}] {step['stage']}", file=sys.stdout)
        print(f"Thought(思考): {step['thought']}", file=sys.stdout)
        print(f"Action(行动): {step['action']}", file=sys.stdout)
        print(f"Observation(观察): {step['observation']}", file=sys.stdout)
    print("=== End Agent Reasoning Trace ===\n", file=sys.stdout)


def _llm_action_label() -> str:
    api_key = (
        os.getenv("LLM_API_KEY")
        or os.getenv("OPENAI_API_KEY")
        or os.getenv("DASHSCOPE_API_KEY")
        or ""
    ).strip()
    model = os.getenv("LLM_MODEL", "qwen-plus")
    if api_key:
        return f"llm.chat_completions[model={model}]"
    return "local_fallback[missing_llm_api_key]"


def build_conversation_context(conversation_history: list[dict[str, str]]) -> str:
    """构建对话历史上下文，用于上下文感知的查询重写"""
    if not conversation_history:
        return ""
    lines = []
    for msg in conversation_history:
        role = "用户" if msg.get("role") == "user" else "助手"
        lines.append(f"{role}: {msg.get('content', '')}")
    return "\n".join(lines)


def compress_conversation(conversation_history: list[dict[str, str]], max_messages: int = 10) -> list[dict[str, str]]:
    """压缩对话历史，保留最近的N条消息"""
    if len(conversation_history) <= max_messages:
        return conversation_history
    return conversation_history[-max_messages:]


def build_context(hits: list[dict[str, Any]]) -> str:
    parts = []
    for i, h in enumerate(hits, 1):
        parts.append(
            f"[{i}] 来源: {h.get('source')} | 章节: {h.get('heading_path') or '无'}\n"
            f"{h.get('text')}"
        )
    return "\n\n".join(parts)


class Reranker:
    """Cross-encoder reranker for reordering retrieval results."""

    def __init__(self, model_id: str | None = None):
        self.model_id = model_id or config.RERANKER_MODEL
        self._model = None

    def _load(self):
        if self._model is not None:
            return self._model
        from sentence_transformers import CrossEncoder
        model_path = resolve_local_snapshot(self.model_id)
        if model_path is None:
            model_path = self.model_id
            try:
                from modelscope import snapshot_download
                model_path = snapshot_download(self.model_id)
            except Exception:
                pass
        self._model = CrossEncoder(str(model_path))
        return self._model

    def rerank(self, query: str, hits: list[dict[str, Any]], top_n: int) -> list[dict[str, Any]]:
        if not hits:
            return []
        model = self._load()
        pairs = [(query, hit["text"]) for hit in hits]
        scores = model.predict(pairs)
        scored = list(zip(hits, scores))
        scored.sort(key=lambda x: x[1], reverse=True)
        return [hit for hit, _ in scored[:top_n]]


_reranker: Reranker | None = None


def get_reranker() -> Reranker:
    global _reranker
    if _reranker is None:
        _reranker = Reranker()
    return _reranker


def call_llm(question: str, context: str) -> str:
    """Call OpenAI-compatible chat API if configured; otherwise return template answer."""
    api_key = (
        os.getenv("LLM_API_KEY")
        or os.getenv("OPENAI_API_KEY")
        or os.getenv("DASHSCOPE_API_KEY")
        or ""
    ).strip()
    base_url = (
        os.getenv("LLM_BASE_URL")
        or os.getenv("OPENAI_BASE_URL")
        or "https://dashscope.aliyuncs.com/compatible-mode/v1"
    ).rstrip("/")
    model = os.getenv("LLM_MODEL", "qwen-plus")

    if not api_key:
        return (
            "【未配置 LLM，仅返回检索结果摘要】\n"
            "请在 .env 设置 LLM_API_KEY（或 OPENAI_API_KEY / DASHSCOPE_API_KEY）后启用生成回答。\n\n"
            f"问题: {question}\n\n相关片段:\n{context[:3000]}"
        )

    url = f"{base_url}/chat/completions"
    payload = {
        "model": model,
        "user": "rag_user",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"检索上下文:\n{context}\n\n用户问题: {question}",
            },
        ],
        "temperature": 0.2,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except Exception as exc:
        return (
            "【本地 LLM 暂时不可用，已返回检索结果摘要】\n"
            f"原因: {exc}\n\n"
            f"问题: {question}\n\n"
            f"相关片段:\n{context[:3000]}"
        )


def ask_stream(
    question: str,
    *,
    top_k: int = config.TOP_K_RECALL,
    top_n: int = config.TOP_N_RERANK,
    embedder: BGEEmbedder | None = None,
    strategy: str = config.QUERY_STRATEGY,
    conversation_history: list[dict[str, str]] | None = None,
):
    hits: list[dict[str, Any]] = []
    transformed_query = question
    queries_used: list[str] = [question]
    conversation_history = conversation_history or []

    yield json.dumps({
        "type": "trace",
        "stage": "Plan-and-Solve",
        "thought": "先明确用户问题、检索参数和上下文，再按策略完成召回、重排和生成回答。",
        "action": f"plan[question={_preview(question)}, strategy={strategy}, top_k={top_k}, top_n={top_n}]",
        "observation": f"收到问题；对话历史 {len(conversation_history)} 条，准备进入检索流程。",
    }, ensure_ascii=False)

    enriched_question = question
    if conversation_history:
        compressed_history = compress_conversation(conversation_history)
        conv_context = build_conversation_context(compressed_history)
        enriched_question = f"基于以下对话历史，请回答用户的最新问题：\n\n对话历史：\n{conv_context}\n\n最新问题：{question}"
        yield json.dumps({
            "type": "trace",
            "stage": "Plan-and-Solve",
            "thought": "问题依赖前文时，需要把最近对话压缩进检索问题，避免只按当前短句检索。",
            "action": f"compress_conversation[max_messages=10, input_count={len(conversation_history)}]",
            "observation": f"保留 {len(compressed_history)} 条历史消息，并生成上下文感知查询。",
        }, ensure_ascii=False)

    if strategy == "hyde":
        try:
            hyde = get_hyde_generator()
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "HyDE 会先生成一个假设答案文档，再用它做向量检索，以补足短问题的信息量。",
                "action": f"hyde.generate[query={_preview(enriched_question)}]",
                "observation": "开始调用查询改写大模型生成假设文档。",
            }, ensure_ascii=False)
            hyde_doc = hyde.generate(enriched_question)
            if hyde_doc:
                transformed_query = hyde_doc
                yield json.dumps({
                    "type": "trace",
                    "stage": "ReAct",
                    "thought": "假设文档已生成，用它作为检索语义输入。",
                    "action": f"vector_search[query={_preview(transformed_query)}, top_k={top_k}]",
                    "observation": f"HyDE 文档长度 {len(hyde_doc)} 字，准备向量召回。",
                }, ensure_ascii=False)
                hits = search(transformed_query, top_k=top_k, embedder=embedder)
            else:
                yield json.dumps({
                    "type": "trace",
                    "stage": "ReAct",
                    "thought": "HyDE 未生成有效内容，回退到原始上下文问题检索。",
                    "action": f"vector_search[query={_preview(enriched_question)}, top_k={top_k}]",
                    "observation": "HyDE 返回为空。",
                }, ensure_ascii=False)
                hits = search(enriched_question, top_k=top_k, embedder=embedder)
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "检查向量库召回数量，决定是否继续重排。",
                "action": "observe_vector_search_results[]",
                "observation": f"向量库返回 {len(hits)} 条候选片段。",
            }, ensure_ascii=False)
        except Exception as e:
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "HyDE 调用失败时不能中断问答，应回退到普通检索。",
                "action": f"vector_search[query={_preview(enriched_question)}, top_k={top_k}]",
                "observation": f"HyDE 失败：{_preview(e)}；已执行普通检索。",
            }, ensure_ascii=False)
            hits = search(enriched_question, top_k=top_k, embedder=embedder)

    elif strategy == "rewrite":
        try:
            rewriter = get_query_rewriter()
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "先把用户问题改写成更适合知识库检索的表达。",
                "action": f"query_rewrite[query={_preview(enriched_question)}]",
                "observation": "开始调用查询改写大模型。",
            }, ensure_ascii=False)
            transformed_query = rewriter.rewrite(enriched_question)
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "使用改写后的查询进行向量召回。",
                "action": f"vector_search[query={_preview(transformed_query)}, top_k={top_k}]",
                "observation": f"改写结果：{_preview(transformed_query)}",
            }, ensure_ascii=False)
            hits = search(transformed_query, top_k=top_k, embedder=embedder)
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "检查向量库召回数量，决定是否继续重排。",
                "action": "observe_vector_search_results[]",
                "observation": f"向量库返回 {len(hits)} 条候选片段。",
            }, ensure_ascii=False)
        except Exception as e:
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "改写失败时回退到原始问题检索，保证问答链路继续。",
                "action": f"vector_search[query={_preview(enriched_question)}, top_k={top_k}]",
                "observation": f"改写失败：{_preview(e)}；已执行普通检索。",
            }, ensure_ascii=False)
            hits = search(enriched_question, top_k=top_k, embedder=embedder)

    elif strategy == "multi_query":
        try:
            expander = get_multi_query_expander()
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "多查询策略会从不同说法召回资料，提升模糊问题的覆盖率。",
                "action": f"multi_query.expand[query={_preview(enriched_question)}]",
                "observation": "开始调用查询扩展大模型。",
            }, ensure_ascii=False)
            queries = expander.expand(enriched_question)
            queries_used = queries
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "对每个查询变体分别检索，再合并去重。",
                "action": f"parallel_vector_search[queries={len(queries)}, top_k={top_k}]",
                "observation": f"生成 {len(queries)} 个查询：{_preview(' | '.join(queries))}",
            }, ensure_ascii=False)
            all_hits = []
            for q in queries:
                q_hits = search(q, top_k=top_k, embedder=embedder)
                all_hits.append(q_hits)
            hits = merge_results(all_hits)[:top_k * 2]
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "使用 RRF 合并多路召回结果，减少重复片段。",
                "action": "merge_results[method=reciprocal_rank_fusion]",
                "observation": f"多路检索合并后得到 {len(hits)} 条候选片段。",
            }, ensure_ascii=False)
        except Exception as e:
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "多查询扩展失败时回退到原始问题检索。",
                "action": f"vector_search[query={_preview(enriched_question)}, top_k={top_k}]",
                "observation": f"多查询失败：{_preview(e)}；已执行普通检索。",
            }, ensure_ascii=False)
            hits = search(enriched_question, top_k=top_k, embedder=embedder)

    else:
        yield json.dumps({
            "type": "trace",
            "stage": "ReAct",
            "thought": "未选择查询变换策略，直接用用户问题进行向量召回。",
            "action": f"vector_search[query={_preview(enriched_question)}, top_k={top_k}]",
            "observation": "开始从向量知识库检索相关片段。",
        }, ensure_ascii=False)
        hits = search(enriched_question, top_k=top_k, embedder=embedder)
        yield json.dumps({
            "type": "trace",
            "stage": "ReAct",
            "thought": "检查向量库召回数量，决定是否继续重排。",
            "action": "observe_vector_search_results[]",
            "observation": f"向量库返回 {len(hits)} 条候选片段。",
        }, ensure_ascii=False)

    reranked = False
    if hits:
        try:
            reranker = get_reranker()
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "粗召回结果需要按问题相关性重新排序，再截取最适合送入大模型的片段。",
                "action": f"reranker.rerank[candidates={len(hits)}, top_n={top_n}]",
                "observation": "开始调用重排模型。",
            }, ensure_ascii=False)
            hits = reranker.rerank(enriched_question, hits, top_n=top_n)
            reranked = True
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "重排完成后，只把最相关的资料片段放入生成上下文。",
                "action": "observe_rerank_results[]",
                "observation": f"重排成功，保留 {len(hits)} 条片段。",
            }, ensure_ascii=False)
        except Exception as e:
            hits = hits[:top_n]
            yield json.dumps({
                "type": "trace",
                "stage": "ReAct",
                "thought": "重排失败时使用粗召回前 top_n，避免整次问答失败。",
                "action": f"fallback_top_n[top_n={top_n}]",
                "observation": f"重排失败：{_preview(e)}；保留 {len(hits)} 条片段。",
            }, ensure_ascii=False)

    context = build_context(hits)
    if hits:
        yield json.dumps({
            "type": "trace",
            "stage": "ReAct",
            "thought": "把重排后的检索上下文和用户问题交给本地大模型，要求回答只依据资料。",
            "action": _llm_action_label(),
            "observation": f"生成上下文长度 {len(context)} 字，来源片段 {len(hits)} 条。",
        }, ensure_ascii=False)
        answer = call_llm(enriched_question, context)
        yield json.dumps({
            "type": "trace",
            "stage": "ReAct",
            "thought": "本地大模型回答生成完成，准备做结果自检。",
            "action": "observe_answer[]",
            "observation": f"回答长度 {len(answer)} 字。",
        }, ensure_ascii=False)
    else:
        answer = "知识库中未检索到相关内容。"
        yield json.dumps({
            "type": "trace",
            "stage": "ReAct",
            "thought": "没有检索到可用资料，不能编造答案。",
            "action": "no_answer_without_context[]",
            "observation": "返回未检索到相关内容。",
        }, ensure_ascii=False)

    yield json.dumps({
        "type": "trace",
        "stage": "Reflection",
        "thought": "检查是否有来源、是否经过重排、是否使用了期望的检索策略，并把这些信息展示给用户。",
        "action": "self_check[answer, hits, strategy]",
        "observation": f"最终回答已生成；来源 {len(hits)} 条；重排={'是' if reranked else '否'}；策略={strategy}。",
    }, ensure_ascii=False)

    yield json.dumps({
        "type": "finish",
        "question": question,
        "answer": answer,
        "hits": hits,
        "reranked": reranked,
        "strategy": strategy,
        "transformed_query": transformed_query,
    }, ensure_ascii=False)


def ask(
    question: str,
    *,
    top_k: int = config.TOP_K_RECALL,
    top_n: int = config.TOP_N_RERANK,
    embedder: BGEEmbedder | None = None,
    strategy: str = config.QUERY_STRATEGY,
    conversation_history: list[dict[str, str]] | None = None,
) -> dict:
    hits: list[dict[str, Any]] = []
    transformed_query = question
    queries_used: list[str] = [question]
    conversation_history = conversation_history or []
    reasoning_trace: list[dict[str, str]] = []

    _add_trace(
        reasoning_trace,
        stage="Plan-and-Solve",
        thought="先明确用户问题、检索参数和上下文，再按策略完成召回、重排和生成回答。",
        action=f"plan[question={_preview(question)}, strategy={strategy}, top_k={top_k}, top_n={top_n}]",
        observation=f"收到问题；对话历史 {len(conversation_history)} 条，准备进入检索流程。",
    )

    enriched_question = question
    if conversation_history:
        compressed_history = compress_conversation(conversation_history)
        conv_context = build_conversation_context(compressed_history)
        enriched_question = f"基于以下对话历史，请回答用户的最新问题：\n\n对话历史：\n{conv_context}\n\n最新问题：{question}"
        _add_trace(
            reasoning_trace,
            stage="Plan-and-Solve",
            thought="问题依赖前文时，需要把最近对话压缩进检索问题，避免只按当前短句检索。",
            action=f"compress_conversation[max_messages=10, input_count={len(conversation_history)}]",
            observation=f"保留 {len(compressed_history)} 条历史消息，并生成上下文感知查询。",
        )

    if strategy == "hyde":
        try:
            hyde = get_hyde_generator()
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="HyDE 会先生成一个假设答案文档，再用它做向量检索，以补足短问题的信息量。",
                action=f"hyde.generate[query={_preview(enriched_question)}]",
                observation="开始调用查询改写大模型生成假设文档。",
            )
            hyde_doc = hyde.generate(enriched_question)
            if hyde_doc:
                transformed_query = hyde_doc
                _add_trace(
                    reasoning_trace,
                    stage="ReAct",
                    thought="假设文档已生成，用它作为检索语义输入。",
                    action=f"vector_search[query={_preview(transformed_query)}, top_k={top_k}]",
                    observation=f"HyDE 文档长度 {len(hyde_doc)} 字，准备向量召回。",
                )
                hits = search(transformed_query, top_k=top_k, embedder=embedder)
            else:
                _add_trace(
                    reasoning_trace,
                    stage="ReAct",
                    thought="HyDE 未生成有效内容，回退到原始上下文问题检索。",
                    action=f"vector_search[query={_preview(enriched_question)}, top_k={top_k}]",
                    observation="HyDE 返回为空。",
                )
                hits = search(enriched_question, top_k=top_k, embedder=embedder)
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="检查向量库召回数量，决定是否继续重排。",
                action="observe_vector_search_results[]",
                observation=f"向量库返回 {len(hits)} 条候选片段。",
            )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"HyDE failed, falling back to normal search: {e}")
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="HyDE 调用失败时不能中断问答，应回退到普通检索。",
                action=f"vector_search[query={_preview(enriched_question)}, top_k={top_k}]",
                observation=f"HyDE 失败：{_preview(e)}；已执行普通检索。",
            )
            hits = search(enriched_question, top_k=top_k, embedder=embedder)

    elif strategy == "rewrite":
        try:
            rewriter = get_query_rewriter()
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="先把用户问题改写成更适合知识库检索的表达。",
                action=f"query_rewrite[query={_preview(enriched_question)}]",
                observation="开始调用查询改写大模型。",
            )
            transformed_query = rewriter.rewrite(enriched_question)
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="使用改写后的查询进行向量召回。",
                action=f"vector_search[query={_preview(transformed_query)}, top_k={top_k}]",
                observation=f"改写结果：{_preview(transformed_query)}",
            )
            hits = search(transformed_query, top_k=top_k, embedder=embedder)
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="检查向量库召回数量，决定是否继续重排。",
                action="observe_vector_search_results[]",
                observation=f"向量库返回 {len(hits)} 条候选片段。",
            )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Query rewrite failed, falling back to normal search: {e}")
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="改写失败时回退到原始问题检索，保证问答链路继续。",
                action=f"vector_search[query={_preview(enriched_question)}, top_k={top_k}]",
                observation=f"改写失败：{_preview(e)}；已执行普通检索。",
            )
            hits = search(enriched_question, top_k=top_k, embedder=embedder)

    elif strategy == "multi_query":
        try:
            expander = get_multi_query_expander()
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="多查询策略会从不同说法召回资料，提升模糊问题的覆盖率。",
                action=f"multi_query.expand[query={_preview(enriched_question)}]",
                observation="开始调用查询扩展大模型。",
            )
            queries = expander.expand(enriched_question)
            queries_used = queries
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="对每个查询变体分别检索，再合并去重。",
                action=f"parallel_vector_search[queries={len(queries)}, top_k={top_k}]",
                observation=f"生成 {len(queries)} 个查询：{_preview(' | '.join(queries))}",
            )
            all_hits = []
            for q in queries:
                q_hits = search(q, top_k=top_k, embedder=embedder)
                all_hits.append(q_hits)
            hits = merge_results(all_hits)[:top_k * 2]
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="使用 RRF 合并多路召回结果，减少重复片段。",
                action="merge_results[method=reciprocal_rank_fusion]",
                observation=f"多路检索合并后得到 {len(hits)} 条候选片段。",
            )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Multi-query failed, falling back to normal search: {e}")
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="多查询扩展失败时回退到原始问题检索。",
                action=f"vector_search[query={_preview(enriched_question)}, top_k={top_k}]",
                observation=f"多查询失败：{_preview(e)}；已执行普通检索。",
            )
            hits = search(enriched_question, top_k=top_k, embedder=embedder)

    else:
        _add_trace(
            reasoning_trace,
            stage="ReAct",
            thought="未选择查询变换策略，直接用用户问题进行向量召回。",
            action=f"vector_search[query={_preview(enriched_question)}, top_k={top_k}]",
            observation="开始从向量知识库检索相关片段。",
        )
        hits = search(enriched_question, top_k=top_k, embedder=embedder)
        _add_trace(
            reasoning_trace,
            stage="ReAct",
            thought="检查向量库召回数量，决定是否继续重排。",
            action="observe_vector_search_results[]",
            observation=f"向量库返回 {len(hits)} 条候选片段。",
        )

    reranked = False
    if hits:
        try:
            reranker = get_reranker()
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="粗召回结果需要按问题相关性重新排序，再截取最适合送入大模型的片段。",
                action=f"reranker.rerank[candidates={len(hits)}, top_n={top_n}]",
                observation="开始调用重排模型。",
            )
            hits = reranker.rerank(enriched_question, hits, top_n=top_n)
            reranked = True
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="重排完成后，只把最相关的资料片段放入生成上下文。",
                action="observe_rerank_results[]",
                observation=f"重排成功，保留 {len(hits)} 条片段。",
            )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Reranking failed, falling back to top_n: {e}")
            hits = hits[:top_n]
            _add_trace(
                reasoning_trace,
                stage="ReAct",
                thought="重排失败时使用粗召回前 top_n，避免整次问答失败。",
                action=f"fallback_top_n[top_n={top_n}]",
                observation=f"重排失败：{_preview(e)}；保留 {len(hits)} 条片段。",
            )

    context = build_context(hits)
    if hits:
        _add_trace(
            reasoning_trace,
            stage="ReAct",
            thought="把检索上下文和用户问题交给回答生成模块，要求回答只依据资料。",
            action=_llm_action_label(),
            observation=f"生成上下文长度 {len(context)} 字，来源片段 {len(hits)} 条。",
        )
        answer = call_llm(enriched_question, context)
        _add_trace(
            reasoning_trace,
            stage="ReAct",
            thought="回答生成完成，准备做结果自检。",
            action="observe_answer[]",
            observation=f"回答长度 {len(answer)} 字。",
        )
    else:
        answer = "知识库中未检索到相关内容。"
        _add_trace(
            reasoning_trace,
            stage="ReAct",
            thought="没有检索到可用资料，不能编造答案。",
            action="no_answer_without_context[]",
            observation="返回未检索到相关内容。",
        )

    _add_trace(
        reasoning_trace,
        stage="Reflection",
        thought="检查是否有来源、是否经过重排、是否使用了期望的检索策略，并把这些信息展示给用户。",
        action="self_check[answer, hits, strategy]",
        observation=(
            f"最终回答已生成；来源 {len(hits)} 条；"
            f"重排={'是' if reranked else '否'}；策略={strategy}。"
        ),
    )
    _print_reasoning_trace(reasoning_trace)
    return {
        "question": question,
        "answer": answer,
        "hits": hits,
        "reranked": reranked,
        "strategy": strategy,
        "transformed_query": transformed_query,
        "queries_used": queries_used,
        "conversation_history_count": len(conversation_history),
        "reasoning_trace": reasoning_trace,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="RAG question answering")
    parser.add_argument("--query", required=True, help="User question")
    parser.add_argument("--top-k", type=int, default=config.TOP_K_RECALL)
    parser.add_argument("--top-n", type=int, default=config.TOP_N_RERANK)
    parser.add_argument("--strategy", type=str, default=config.QUERY_STRATEGY,
                        choices=["none", "hyde", "rewrite", "multi_query"],
                        help="Query transformation strategy")
    args = parser.parse_args()

    result = ask(args.query, top_k=args.top_k, top_n=args.top_n, strategy=args.strategy)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
