"""Milvus storage via MilvusClient (supports Docker Milvus and Milvus Lite .db)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

from pymilvus import DataType, MilvusClient

from rag_pipeline import config
from rag_pipeline.chunking import TextChunk
from rag_pipeline.embed_bge import BGEEmbedder


def _patch_milvus_lite_search() -> None:
    """Workaround: milvus-lite 3.0 search translator accesses request.function_score
    unconditionally, which raises AttributeError with newer pymilvus request objects.
    Patch the source file at import time. Safe no-op if already patched / not writable.
    Production deployments should prefer Docker Milvus over milvus-lite.
    """
    try:
        import milvus_lite

        search_file = (
            Path(milvus_lite.__file__).parent
            / "adapter"
            / "grpc"
            / "translators"
            / "search.py"
        )
        if not search_file.exists():
            return
        text = search_file.read_text(encoding="utf-8")
        bad = "decode_hybrid_function_score(request.function_score)"
        good = 'decode_hybrid_function_score(getattr(request, "function_score", None))'
        if bad in text:
            search_file.write_text(text.replace(bad, good), encoding="utf-8")
    except Exception:
        pass


_patch_milvus_lite_search()

_client: MilvusClient | None = None


def get_client(uri: str | None = None) -> MilvusClient:
    global _client
    uri = str(uri or config.MILVUS_URI)
    # Local file URI -> ensure parent dir exists (Milvus Lite)
    if uri.endswith(".db") or (not uri.startswith("http") and "://" not in uri):
        path = Path(uri)
        if not path.is_absolute():
            path = config.PROJECT_ROOT / path
        path.parent.mkdir(parents=True, exist_ok=True)
        uri = str(path)
    if _client is None:
        _client = MilvusClient(uri=uri)
    return _client


def reset_client() -> None:
    global _client
    _client = None


def ensure_collection(
    name: str | None = None,
    dim: int | None = None,
    *,
    recreate: bool = False,
) -> str:
    client = get_client()
    name = name or config.MILVUS_COLLECTION
    dim = dim or config.BGE_DIM

    if client.has_collection(name):
        if recreate:
            client.drop_collection(name)
        else:
            try:
                client.load_collection(name)
            except Exception:
                pass
            return name

    schema = MilvusClient.create_schema(auto_id=False, enable_dynamic_field=False)
    schema.add_field(field_name="id", datatype=DataType.VARCHAR, is_primary=True, max_length=64)
    schema.add_field(field_name="vector", datatype=DataType.FLOAT_VECTOR, dim=dim)
    schema.add_field(field_name="text", datatype=DataType.VARCHAR, max_length=65535)
    schema.add_field(field_name="source", datatype=DataType.VARCHAR, max_length=512)
    schema.add_field(field_name="heading_path", datatype=DataType.VARCHAR, max_length=1024)
    schema.add_field(field_name="chunk_id", datatype=DataType.VARCHAR, max_length=64)

    index_params = client.prepare_index_params()
    index_params.add_index(
        field_name="vector",
        index_type="IVF_FLAT",
        metric_type="COSINE",
        params={"nlist": config.MILVUS_NLIST},
    )
    client.create_collection(collection_name=name, schema=schema, index_params=index_params)
    try:
        client.load_collection(name)
    except Exception:
        pass
    return name


def upsert_chunks(
    chunks: Sequence[TextChunk],
    vectors: Sequence[Sequence[float]],
    *,
    collection_name: str | None = None,
) -> int:
    if len(chunks) != len(vectors):
        raise ValueError("chunks and vectors length mismatch")
    if not chunks:
        return 0

    name = ensure_collection(collection_name)
    client = get_client()
    rows = []
    for chunk, vector in zip(chunks, vectors):
        rows.append(
            {
                "id": chunk.chunk_id,
                "vector": list(vector),
                "text": chunk.text[:65000],
                "source": chunk.source[:500],
                "heading_path": chunk.heading_path[:1000],
                "chunk_id": chunk.chunk_id,
            }
        )
    client.upsert(collection_name=name, data=rows)
    return len(rows)


def search(
    query: str,
    *,
    top_k: int = config.TOP_K_RECALL,
    collection_name: str | None = None,
    embedder: BGEEmbedder | None = None,
) -> list[dict[str, Any]]:
    embedder = embedder or BGEEmbedder()
    name = ensure_collection(collection_name)
    client = get_client()
    qvec = embedder.encode_queries([query])[0].tolist()

    results = client.search(
        collection_name=name,
        data=[qvec],
        limit=top_k,
        output_fields=["text", "source", "heading_path", "chunk_id"],
        search_params={
            "metric_type": "COSINE",
            "params": {"nprobe": config.MILVUS_NPROBE},
        },
    )

    hits: list[dict[str, Any]] = []
    for hit in results[0]:
        entity = hit.get("entity") or {}
        hits.append(
            {
                "score": float(hit.get("distance", hit.get("score", 0.0))),
                "text": entity.get("text"),
                "source": entity.get("source"),
                "heading_path": entity.get("heading_path"),
                "chunk_id": entity.get("chunk_id"),
            }
        )
    return hits


def count(collection_name: str | None = None) -> int:
    """Total chunk count in the collection."""
    name = ensure_collection(collection_name)
    client = get_client()
    try:
        stats = client.get_collection_stats(name)
        return int(stats.get("row_count", 0))
    except Exception:
        return 0


def list_sources(collection_name: str | None = None) -> list[dict[str, Any]]:
    """List distinct source files and their chunk counts."""
    from collections import Counter

    try:
        name = ensure_collection(collection_name)
        client = get_client()
        rows = client.query(
            collection_name=name,
            filter="",
            output_fields=["source"],
            limit=16384,
        )
    except Exception:
        return []
    counter: Counter[str] = Counter(r.get("source", "") for r in rows)
    return [{"source": s, "chunks": c} for s, c in sorted(counter.items())]


def delete_by_source(source: str, collection_name: str | None = None) -> int:
    """Delete all chunks of a given source file. Returns deleted count."""
    name = ensure_collection(collection_name)
    client = get_client()
    deleted = 0
    try:
        rows = client.query(
            collection_name=name,
            filter=f'source == "{source}"',
            output_fields=["chunk_id"],
            limit=16384,
        )
        deleted = len(rows)
    except Exception:
        deleted = 0
    client.delete(collection_name=name, filter=f'source == "{source}"')
    return deleted
