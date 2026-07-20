"""End-to-end ingest: document -> Markdown -> chunks -> vectors -> Milvus."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from rag_pipeline import config
from rag_pipeline.chunking import TextChunk, chunk_file
from rag_pipeline.convert_mineru import SUPPORTED_SUFFIXES, convert_local_file, convert_url
from rag_pipeline.embed_bge import BGEEmbedder
from rag_pipeline.store_milvus import upsert_chunks


def _is_url(s: str) -> bool:
    return s.startswith("http://") or s.startswith("https://")


def ingest_one(
    input_path: str,
    *,
    skip_mineru: bool = False,
    recreate_collection: bool = False,
    embedder: BGEEmbedder | None = None,
) -> dict:
    config.ensure_data_dirs()

    if skip_mineru:
        md_path = Path(input_path)
        if not md_path.is_file():
            raise FileNotFoundError(md_path)
    elif _is_url(input_path):
        md_path = convert_url(input_path)
    else:
        path = Path(input_path)
        if path.suffix.lower() == ".md":
            md_path = path
        else:
            md_path = convert_local_file(path)

    chunks_path = chunk_file(md_path)
    raw_chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
    chunks = [TextChunk(**c) for c in raw_chunks]

    embedder = embedder or BGEEmbedder()
    if recreate_collection:
        from rag_pipeline.store_milvus import ensure_collection

        ensure_collection(recreate=True)

    vectors = embedder.encode_documents([c.text for c in chunks])
    n = upsert_chunks(chunks, vectors.tolist())

    return {
        "markdown": str(md_path),
        "chunks_file": str(chunks_path),
        "num_chunks": n,
        "collection": config.MILVUS_COLLECTION,
    }


def ingest_path(target: str, **kwargs) -> list[dict]:
    if _is_url(target):
        return [ingest_one(target, **kwargs)]

    path = Path(target)
    if path.is_file():
        return [ingest_one(str(path), **kwargs)]

    if not path.is_dir():
        raise FileNotFoundError(path)

    results = []
    files = sorted(
        p
        for p in path.rglob("*")
        if p.is_file() and p.suffix.lower() in SUPPORTED_SUFFIXES.union({".md"})
    )
    embedder = BGEEmbedder()
    first = True
    for f in files:
        print(f"Ingesting: {f}")
        results.append(
            ingest_one(
                str(f),
                recreate_collection=kwargs.get("recreate_collection", False) and first,
                skip_mineru=kwargs.get("skip_mineru", False) or f.suffix.lower() == ".md",
                embedder=embedder,
            )
        )
        first = False
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="RAG ingest pipeline")
    parser.add_argument("--input", required=True, help="File, directory, or public URL")
    parser.add_argument(
        "--skip-mineru",
        action="store_true",
        help="Treat input as Markdown already (no MinerU)",
    )
    parser.add_argument(
        "--recreate-collection",
        action="store_true",
        help="Drop and recreate Milvus collection before first insert",
    )
    args = parser.parse_args()

    results = ingest_path(
        args.input,
        skip_mineru=args.skip_mineru,
        recreate_collection=args.recreate_collection,
    )
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
