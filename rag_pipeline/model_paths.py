"""Helpers for resolving locally stored model snapshots."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOCAL_MODEL_ROOT = PROJECT_ROOT / "models"


def _candidate_snapshot_paths(model_id: str) -> list[Path]:
    model_dir_name = str(model_id).replace("/", "--")
    return [
        LOCAL_MODEL_ROOT / model_dir_name / "snapshots" / "master",
        LOCAL_MODEL_ROOT / "models" / model_dir_name / "snapshots" / "master",
    ]


def resolve_local_snapshot(model_id: str) -> Path | None:
    """Return the first matching local snapshot path for a ModelScope model ID."""
    for candidate in _candidate_snapshot_paths(model_id):
        if candidate.is_dir():
            return candidate
    return None
