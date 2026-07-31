"""TTS helpers for video render jobs."""

from __future__ import annotations

import asyncio
import json
import shutil
import subprocess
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
    return edge_tts is not None or shutil.which("powershell") is not None


def job_tts_dir(job_id: str) -> Path:
    ensure_tts_root()
    return TTS_ROOT / job_id


def _track_path(job_id: str, index: int) -> Path:
    return job_tts_dir(job_id) / f"scene_{index:02d}.mp3"


def _wav_track_path(job_id: str, index: int) -> Path:
    return job_tts_dir(job_id) / f"scene_{index:02d}.wav"


def track_path(job_id: str, index: int) -> Path:
    mp3_path = _track_path(job_id, index)
    if mp3_path.exists() and mp3_path.stat().st_size > 0:
        return mp3_path
    wav_path = _wav_track_path(job_id, index)
    if wav_path.exists() and wav_path.stat().st_size > 0:
        return wav_path
    return mp3_path


def _meta_path(job_id: str) -> Path:
    return job_tts_dir(job_id) / "tts_meta.json"


def _ps_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _generate_sapi_track(job_id: str, index: int, text: str) -> Path:
    powershell = shutil.which("powershell")
    if not powershell:
        raise RuntimeError("Windows SAPI fallback requires powershell")
    tts_dir = job_tts_dir(job_id)
    tts_dir.mkdir(parents=True, exist_ok=True)
    text_path = tts_dir / f"scene_{index:02d}.txt"
    wav_path = _wav_track_path(job_id, index)
    text_path.write_text(text, encoding="utf-8")
    script = "\n".join(
        [
            "$ErrorActionPreference = 'Stop'",
            f"$text = Get-Content -LiteralPath {_ps_quote(str(text_path))} -Raw -Encoding UTF8",
            "$voice = New-Object -ComObject SAPI.SpVoice",
            "$stream = New-Object -ComObject SAPI.SpFileStream",
            f"$stream.Open({_ps_quote(str(wav_path))}, 3, $false)",
            "$voice.AudioOutputStream = $stream",
            "[void]$voice.Speak($text)",
            "$stream.Close()",
        ]
    )
    subprocess.run(
        [powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
        check=True,
        capture_output=True,
        text=True,
        timeout=90,
    )
    if not wav_path.exists() or wav_path.stat().st_size <= 0:
        raise RuntimeError("Windows SAPI produced an empty audio file")
    if text_path.exists():
        text_path.unlink()
    return wav_path


async def _generate_tracks_async(
    job_id: str,
    script: dict[str, Any],
    *,
    voice: str,
    rate: str,
) -> dict[str, Any]:
    if edge_tts is None:
        edge_note = "edge-tts is not installed"
    else:
        edge_note = ""

    tts_dir = job_tts_dir(job_id)
    tts_dir.mkdir(parents=True, exist_ok=True)
    scenes = script.get("scenes") or []
    tracks = []
    ready = 0
    fallback_used = False

    for index, scene in enumerate(scenes, start=1):
        text = (scene.get("voice") or "").strip()
        path = _track_path(job_id, index)
        if text:
            try:
                if edge_tts is not None:
                    communicator = edge_tts.Communicate(text, voice=voice, rate=rate)
                    await communicator.save(str(path))
                else:
                    raise RuntimeError(edge_note or "edge-tts is not installed")
                if path.exists() and path.stat().st_size > 0:
                    ready += 1
            except Exception:
                fallback_used = True
                fallback_path = _generate_sapi_track(job_id, index, text)
                path = fallback_path
                if path.exists() and path.stat().st_size > 0:
                    ready += 1
        else:
            for candidate in (_track_path(job_id, index), _wav_track_path(job_id, index)):
                if candidate.exists():
                    candidate.unlink()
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
        "fallback_used": fallback_used,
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
    fallback_used = False
    for index, scene in enumerate(scenes, start=1):
        text = (scene.get("voice") or "").strip()
        if not text:
            continue
        path = track_path(job_id, index)
        if path.exists() and path.stat().st_size > 0:
            ready += 1

    meta_path = _meta_path(job_id)
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            voice = meta.get("voice") or voice
            rate = meta.get("rate") or rate
            fallback_used = bool(meta.get("fallback_used", False))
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
        "tts_engine": "edge_tts" if edge_tts is not None and not fallback_used else "windows_sapi",
        "tts_fallback_used": fallback_used,
    }
