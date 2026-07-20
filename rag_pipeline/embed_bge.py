"""BGE embedding via ModelScope / sentence-transformers."""

from __future__ import annotations

from typing import Sequence

import numpy as np

from rag_pipeline import config
from rag_pipeline.model_paths import resolve_local_snapshot


class BGEEmbedder:
    """Load BAAI/bge-large-zh-v1.5 (1024-d) for document/query encoding."""

    def __init__(
        self,
        model_id: str | None = None,
        device: str | None = None,
    ) -> None:
        self.model_id = model_id or config.BGE_MODEL_ID
        self.device = device if device is not None else (config.BGE_DEVICE or None)
        self._model = None

    def _load(self):
        if self._model is not None:
            return self._model

        model_path = resolve_local_snapshot(self.model_id)
        if model_path is None:
            # Prefer ModelScope snapshot so downloads stay in CN ecosystem.
            model_path = self.model_id
            try:
                from modelscope import snapshot_download

                model_path = snapshot_download(self.model_id)
            except Exception:
                # Fallback: let sentence-transformers resolve the id (HF / local cache).
                pass

        from sentence_transformers import SentenceTransformer

        kwargs = {}
        if self.device:
            kwargs["device"] = self.device
        self._model = SentenceTransformer(str(model_path), **kwargs)
        return self._model

    @property
    def dim(self) -> int:
        return config.BGE_DIM

    def encode_documents(self, texts: Sequence[str], batch_size: int = 32) -> np.ndarray:
        model = self._load()
        vectors = model.encode(
            list(texts),
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=len(texts) > 8,
        )
        return np.asarray(vectors, dtype=np.float32)

    def encode_queries(self, queries: Sequence[str], batch_size: int = 32) -> np.ndarray:
        model = self._load()
        prefixed = [f"{config.BGE_QUERY_INSTRUCTION}{q}" for q in queries]
        vectors = model.encode(
            prefixed,
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype=np.float32)
