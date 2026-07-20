"""Query Milvus for relevant knowledge chunks."""

from __future__ import annotations

import argparse
import json

from rag_pipeline.embed_bge import BGEEmbedder
from rag_pipeline.store_milvus import search


def main() -> None:
    parser = argparse.ArgumentParser(description="Retrieve from RAG knowledge base")
    parser.add_argument("--query", required=True, help="Natural language query")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    embedder = BGEEmbedder()
    hits = search(args.query, top_k=args.top_k, embedder=embedder)
    print(json.dumps(hits, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
