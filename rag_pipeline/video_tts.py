"""TTS helpers for video render jobs."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from rag_pipeline import config

try:
    import edge_tts
except Exception:  # pragma: no cover - graceful fallback when dependency missing
    edge_tts = None


TTS_ROOT = config.PROJECT_ROOT / "data" / "video_tts"
DEFAULT_TTS_VOICE = "zh-CN-XiaoxiaoNeural"
DEFAULT_TTS_RATE = "+0%"


def ensure_tts_root() -> None:
    TTS_ROOT.mkdir(parents=True, exist_ok=True)


def tts_available() -> bool:
    return edge_tts is not None


def job_tts_dir(job_id: str) -> Path:
    ensure_tts_root()
    return TTS_ROOT / job_id


def _track_path(job_id: str, index: int) -> Path:
    return job_tts_dir(job_id) / f"scene_{index:02d}.mp3"


def track_path(job_id: str, index: int) -> Path:
    return _track_path(job_id, index)


def _meta_path(job_id: str) -> Path:
    return job_tts_dir(job_id) / "tts_meta.json"


async def _generate_tracks_async(
    job_id: str,
    script: dict[str, Any],
    *,
    voice: str,
    rate: str,
) -> dict[str, Any]:
    if edge_tts is None:
        raise RuntimeError("edge-tts is not installed")

    tts_dir = job_tts_dir(job_id)
    tts_dir.mkdir(parents=True, exist_ok=True)
    scenes = script.get("scenes") or []
    tracks = []
    ready = 0

    for index, scene in enumerate(scenes, start=1):
        text = (scene.get("voice") or "").strip()
        path = _track_path(job_id, index)
        if text:
            communicator = edge_tts.Communicate(text, voice=voice, rate=rate)
            await communicator.save(str(path))
            if path.exists() and path.stat().st_size > 0:
                ready += 1
        else:
            if path.exists():
                path.unlink()
        tracks.append(
            {
                "scene_index": index,
                "text": text,
                "path": str(path),
                "exists": path.exists(),
                "size_bytes": path.stat().st_size if path.exists() else 0,
            }
        )

    meta = {
        "job_id": job_id,
        "voice": voice,
        "rate": rate,
        "tracks_ready": ready,
        "tracks_total": sum(1 for scene in scenes if (scene.get("voice") or "").strip()),
        "tracks": tracks,
    }
    _meta_path(job_id).write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def generate_tts_tracks(
    job_id: str,
    script: dict[str, Any],
    *,
    voice: str = DEFAULT_TTS_VOICE,
    rate: str = DEFAULT_TTS_RATE,
) -> dict[str, Any]:
    return asyncio.run(_generate_tracks_async(job_id, script, voice=voice, rate=rate))


def get_tts_status(
    job_id: str,
    script: dict[str, Any] | None = None,
    *,
    enabled: bool = False,
    voice: str = DEFAULT_TTS_VOICE,
    rate: str = DEFAULT_TTS_RATE,
) -> dict[str, Any]:
    ensure_tts_root()
    tts_dir = job_tts_dir(job_id)
    tts_dir.mkdir(parents=True, exist_ok=True)
    scenes = script.get("scenes") or [] if script else []
    total = sum(1 for scene in scenes if (scene.get("voice") or "").strip()) if scenes else 0
    ready = 0
    for index, scene in enumerate(scenes, start=1):
        text = (scene.get("voice") or "").strip()
        if not text:
            continue
        path = _track_path(job_id, index)
        if path.exists() and path.stat().st_size > 0:
            ready += 1

    meta_path = _meta_path(job_id)
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            voice = meta.get("voice") or voice
            rate = meta.get("rate") or rate
        except Exception:
            pass

    return {
        "tts_available": tts_available(),
        "tts_enabled": enabled,
        "tts_ready": ready == total if total else enabled is False,
        "tts_voice": voice,
        "tts_rate": rate,
        "tts_dir": str(tts_dir),
        "tts_tracks_ready": ready,
        "tts_tracks_total": total,
    }
