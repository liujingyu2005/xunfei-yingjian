"""Central configuration loaded from environment / .env."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_MARKDOWN = PROJECT_ROOT / "data" / "markdown"
DATA_CHUNKS = PROJECT_ROOT / "data" / "chunks"

MINERU_API_KEY = os.getenv("MINERU_API_KEY", "").strip()
MINERU_BASE_URL = os.getenv("MINERU_BASE_URL", "https://mineru.net/api/v4").rstrip("/")
MINERU_MODEL_VERSION = os.getenv("MINERU_MODEL_VERSION", "vlm")
MINERU_POLL_INTERVAL = float(os.getenv("MINERU_POLL_INTERVAL", "3"))
MINERU_POLL_TIMEOUT = float(os.getenv("MINERU_POLL_TIMEOUT", "600"))

BGE_MODEL_ID = os.getenv("BGE_MODEL_ID", "BAAI/bge-large-zh-v1.5")
BGE_DEVICE = os.getenv("BGE_DEVICE", "")  # empty -> auto
BGE_DIM = 1024
BGE_QUERY_INSTRUCTION = "为这个句子生成表示以用于检索相关文章："

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "80"))

# Default: Milvus Lite local file (no Docker required).
# Override with RAG_MILVUS_URI. Do NOT use bare MILVUS_URI for .db paths
# (pymilvus itself also reads MILVUS_URI and expects http://...).
_DEFAULT_LITE = str(PROJECT_ROOT / "data" / "milvus.db")
MILVUS_URI = (
    os.getenv("RAG_MILVUS_URI")
    or os.getenv("MILVUS_LITE_PATH")
    or (
        os.getenv("MILVUS_URI")
        if (os.getenv("MILVUS_URI") or "").startswith("http")
        else None
    )
    or _DEFAULT_LITE
)
MILVUS_COLLECTION = os.getenv("MILVUS_COLLECTION", "rag_knowledge")
MILVUS_NLIST = int(os.getenv("MILVUS_NLIST", "128"))
MILVUS_NPROBE = int(os.getenv("MILVUS_NPROBE", "16"))

# RAG retrieval and reranking parameters
# top_k (粗召回): vector DB returns top_k results for initial recall
# top_n (精排): after reranking, top_n results are sent to LLM
#
# 推荐取值参考：
# - 小型知识库（万级文本块以内）: TOP_K_RECALL=20~50, TOP_N_RERANK=3~5
# - 常规企业级（十万～百万级）: TOP_K_RECALL=50~100, TOP_N_RERANK=3~5
# - 大体量知识库（百万级以上）: TOP_K_RECALL=100~200, TOP_N_RERANK=3~5
# - 高实时性场景: TOP_K_RECALL=30~50, TOP_N_RERANK=3~5
# - 高精准度专业场景（法律/医疗/金融）: TOP_K_RECALL=100~200, TOP_N_RERANK=3~5
TOP_K_RECALL = int(os.getenv("TOP_K_RECALL", "20"))
TOP_N_RERANK = int(os.getenv("TOP_N_RERANK", "3"))
RERANKER_MODEL = os.getenv("RERANKER_MODEL", "BAAI/bge-reranker-large")

# Query transformation strategies (pre-retrieval optimizations)
# 可选策略: none, hyde, rewrite, multi_query
# - hyde: 生成假设文档，用假设文档的embedding进行检索
# - rewrite: 对原始查询进行改写，使其更适合检索
# - multi_query: 生成多个查询变体，并行检索后合并去重
QUERY_STRATEGY = os.getenv("QUERY_STRATEGY", "none")
MULTI_QUERY_COUNT = int(os.getenv("MULTI_QUERY_COUNT", "3"))

# QA engine selection:
# - agent: use rag_pipeline.langchain_agent by default
# - rag: use the original hand-written RAG flow
RAG_QA_ENGINE = os.getenv("RAG_QA_ENGINE", "agent").strip().lower()
AGENT_LLM_TIMEOUT = float(os.getenv("AGENT_LLM_TIMEOUT", "120"))
AGENT_MAX_TOKENS = int(os.getenv("AGENT_MAX_TOKENS", "512"))
AGENT_TEMPERATURE = float(os.getenv("AGENT_TEMPERATURE", "0.2"))


def ensure_data_dirs() -> None:
    for path in (DATA_RAW, DATA_MARKDOWN, DATA_CHUNKS):
        path.mkdir(parents=True, exist_ok=True)


def require_mineru_key() -> str:
    if not MINERU_API_KEY:
        raise RuntimeError(
            "MINERU_API_KEY is not set. Copy .env.example to .env and fill your token."
        )
    return MINERU_API_KEY
