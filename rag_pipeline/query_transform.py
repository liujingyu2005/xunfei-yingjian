"""Query transformation strategies for RAG: HyDE, Query Rewrite, Multi-Query Expansion."""

from __future__ import annotations

import os
from typing import Any, List

import requests

from rag_pipeline import config


def call_llm_simple(prompt: str, max_tokens: int = 300, temperature: float = 0.7) -> str:
    """Call LLM with a simple prompt, returning raw text. Used for query transformations."""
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
        return ""

    url = f"{base_url}/chat/completions"
    payload = {
        "model": model,
        "user": "rag_query_transform",
        "messages": [
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


class HyDEGenerator:
    """Generate hypothetical document embedding for retrieval.
    
    HyDE (Hypothetical Document Embeddings) generates a fake answer document
    based on the query, then uses that document's embedding for retrieval.
    This bridges the semantic gap between short queries and long documents.
    """

    def generate(self, query: str) -> str:
        """Generate a hypothetical document for the query."""
        prompt = (
            "请为以下问题生成一个可能的答案。这个答案将用于文档检索，"
            "所以应该包含该主题的专业术语和关键词，并且格式与知识库中的文档相似。\n\n"
            f"问题：{query}\n\n"
            "请直接给出答案，不要添加'我认为'等主观表述，保持回答简洁明了。"
        )
        try:
            return call_llm_simple(prompt, max_tokens=400, temperature=0.5).strip()
        except Exception:
            return ""


class QueryRewriter:
    """Rewrite user queries to improve retrieval effectiveness.
    
    Reformulates the original query to be more suitable for vector search,
    including: adding domain-specific terminology, expanding abbreviations,
    and clarifying ambiguous references.
    """

    def rewrite(self, query: str) -> str:
        """Rewrite the query to be more effective for retrieval."""
        prompt = (
            "请将以下用户查询改写成一个更适合文档检索的版本。\n\n"
            "要求：\n"
            "1. 添加相关的专业术语和关键词\n"
            "2. 展开缩写和简称\n"
            "3. 保持原意不变，但使其更加明确和完整\n"
            "4. 直接输出改写后的查询，不要解释\n\n"
            f"原始查询：{query}"
        )
        try:
            rewritten = call_llm_simple(prompt, max_tokens=200, temperature=0.3).strip()
            return rewritten if rewritten else query
        except Exception:
            return query


class MultiQueryExpander:
    """Generate multiple query variations for broader retrieval coverage.
    
    Multi-Query Expansion creates several rephrasings of the original query,
    retrieves documents for each, and merges the results. This improves
    recall for vague or ambiguous queries.
    """

    def __init__(self, num_queries: int = 3):
        self.num_queries = num_queries

    def expand(self, query: str) -> List[str]:
        """Generate multiple query variations."""
        prompt = (
            f"请将以下问题重新表述为{self.num_queries}个不同版本。\n\n"
            "要求：\n"
            f"1. 每个版本使用不同的关键词或视角，以覆盖更广的检索范围\n"
            "2. 保持核心意图不变\n"
            "3. 直接输出每个版本，每行一个，不需要编号或解释\n\n"
            f"原始问题：{query}"
        )
        try:
            response = call_llm_simple(prompt, max_tokens=400, temperature=0.7).strip()
            lines = [line.strip() for line in response.split("\n") if line.strip()]
            queries = [query] + lines[:self.num_queries]
            return list(dict.fromkeys(queries))
        except Exception:
            return [query]


def merge_results(all_hits: List[List[dict[str, Any]]]) -> List[dict[str, Any]]:
    """Merge results from multiple queries, deduplicating by chunk_id and applying RRF.
    
    Uses Reciprocal Rank Fusion (RRF) to combine scores from different queries:
    RRF_score = sum(1 / (k + rank)) for each occurrence across queries
    
    Args:
        all_hits: List of hit lists from different queries
    """
    chunk_scores: dict[str, float] = {}
    chunk_data: dict[str, dict[str, Any]] = {}
    k = 60

    for query_hits in all_hits:
        for rank, hit in enumerate(query_hits, 1):
            chunk_id = hit.get("chunk_id") or hit.get("text", "")[:100]
            if chunk_id not in chunk_data:
                chunk_data[chunk_id] = hit
            chunk_scores[chunk_id] = chunk_scores.get(chunk_id, 0.0) + (1.0 / (k + rank))

    merged = []
    for chunk_id, score in chunk_scores.items():
        hit = chunk_data[chunk_id].copy()
        hit["score"] = score
        merged.append(hit)

    merged.sort(key=lambda x: x["score"], reverse=True)
    return merged


_hyde_generator: HyDEGenerator | None = None
_query_rewriter: QueryRewriter | None = None
_multi_query_expander: MultiQueryExpander | None = None


def get_hyde_generator() -> HyDEGenerator:
    global _hyde_generator
    if _hyde_generator is None:
        _hyde_generator = HyDEGenerator()
    return _hyde_generator


def get_query_rewriter() -> QueryRewriter:
    global _query_rewriter
    if _query_rewriter is None:
        _query_rewriter = QueryRewriter()
    return _query_rewriter


def get_multi_query_expander() -> MultiQueryExpander:
    global _multi_query_expander
    if _multi_query_expander is None:
        _multi_query_expander = MultiQueryExpander(num_queries=config.MULTI_QUERY_COUNT)
    return _multi_query_expander
