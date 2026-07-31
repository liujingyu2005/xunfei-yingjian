"""Local render job helpers for SOP video scripts."""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from rag_pipeline import config
from rag_pipeline.video_tts import (
    DEFAULT_TTS_RATE,
    DEFAULT_TTS_VOICE,
    generate_tts_tracks,
    get_tts_status,
    track_path,
    tts_available,
)


VIDEO_ROOT = config.PROJECT_ROOT / "data" / "video_jobs"
SCRIPT_ROOT = config.PROJECT_ROOT / "data" / "video_scripts"
OUTPUT_ROOT = config.PROJECT_ROOT / "data" / "video_outputs"
ASSET_ROOT = config.PROJECT_ROOT / "data" / "video_assets"
SUBTITLE_ROOT = config.PROJECT_ROOT / "data" / "video_subtitles"
SUPPORTED_VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".avi", ".webm", ".mkv"}
SUPPORTED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
SUPPORTED_ASSET_EXTS = SUPPORTED_VIDEO_EXTS | SUPPORTED_IMAGE_EXTS


def ensure_video_dirs() -> None:
    for path in (VIDEO_ROOT, SCRIPT_ROOT, OUTPUT_ROOT, ASSET_ROOT, SUBTITLE_ROOT):
        path.mkdir(parents=True, exist_ok=True)


def _clean_job_id(job_id: str) -> str:
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", job_id):
        raise ValueError("invalid job id")
    return job_id


def _safe_asset_name(name: str) -> str:
    candidate = Path((name or "").strip()).name
    if not candidate or candidate in {".", ".."}:
        raise ValueError("invalid asset name")
    if candidate != (name or "").strip():
        raise ValueError("asset name must not contain path separators")
    suffix = Path(candidate).suffix.lower()
    if suffix and suffix not in SUPPORTED_ASSET_EXTS:
        raise ValueError("unsupported asset extension")
    return candidate


def _asset_matches_expected(path: Path, expected_name: str) -> bool:
    expected = Path(expected_name)
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_ASSET_EXTS:
        return False
    return path.name == expected_name or path.stem == expected.stem


def _find_asset_file(asset_dir: Path, expected_name: str) -> Path | None:
    exact = asset_dir / expected_name
    if exact.exists() and exact.is_file():
        return exact
    candidates = [
        path
        for path in asset_dir.rglob("*")
        if path.is_file() and _asset_matches_expected(path, expected_name)
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda path: (len(path.relative_to(asset_dir).parts), path.name.lower()))
    return candidates[0]


def _iter_asset_files(asset_dir: Path) -> list[Path]:
    return sorted(
        (
            path
            for path in asset_dir.rglob("*")
            if path.is_file() and path.suffix.lower() in SUPPORTED_ASSET_EXTS
        ),
        key=lambda path: str(path.relative_to(asset_dir)).lower(),
    )


def _job_dir(job_id: str) -> Path:
    return VIDEO_ROOT / _clean_job_id(job_id)


def _job_script_path(job_id: str) -> Path:
    return SCRIPT_ROOT / f"{_clean_job_id(job_id)}.json"


def _asset_dir(job_id: str) -> Path:
    return ASSET_ROOT / _clean_job_id(job_id)


def _job_file_path(job_id: str) -> Path:
    return _job_dir(job_id) / "job.json"


def _video_only_path(job_id: str) -> Path:
    return _job_dir(job_id) / "video_only.mp4"


def _audio_track_path(job_id: str) -> Path:
    return _job_dir(job_id) / "narration.m4a"


def _subtitle_dir(job_id: str) -> Path:
    return SUBTITLE_ROOT / _clean_job_id(job_id)


def _subtitle_path(job_id: str) -> Path:
    return _subtitle_dir(job_id) / "captions.srt"


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("C:/Windows/Fonts/simsun.ttc"),
    ):
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return []
    lines: list[str] = []
    current = ""
    for char in text:
        trial = current + char
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = char
    if current:
        lines.append(current)
    return lines


def _scene_frame(script: dict[str, Any], scene: dict[str, Any], index: int, total: int) -> Image.Image:
    width, height = 1280, 720
    image = Image.new("RGB", (width, height), "#f7fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(50)
    text_font = _font(34)
    small_font = _font(24)

    draw.rectangle((0, 0, width, 86), fill="#102a43")
    draw.text((48, 24), script.get("product_model") or "科大讯飞硬件产品", font=small_font, fill="#d9e2ec")
    draw.text((width - 170, 24), f"{index}/{total}", font=small_font, fill="#d9e2ec")

    scene_type = scene.get("type") or "scene"
    label = {
        "title": "标题",
        "hardware_video": "操作画面",
        "warning": "注意事项",
        "result_check": "完成确认",
    }.get(scene_type, scene_type)
    draw.rounded_rectangle((48, 122, 222, 172), radius=10, fill="#1677ff")
    draw.text((76, 133), label, font=small_font, fill="#ffffff")

    headline = scene.get("subtitle") or scene.get("text") or script.get("title") or "视频分镜"
    y = 220
    for line in _wrap_text(draw, headline, title_font, 1060)[:3]:
        draw.text((88, y), line, font=title_font, fill="#1f2937")
        y += 68

    voice = scene.get("voice") or ""
    if voice:
        y += 20
        for line in _wrap_text(draw, voice, text_font, 1040)[:4]:
            draw.text((88, y), line, font=text_font, fill="#344054")
            y += 48

    overlay = scene.get("overlay") or scene.get("highlight_area") or ""
    if overlay:
        draw.rounded_rectangle((72, 592, 1208, 660), radius=8, fill="#e6f4ff", outline="#91caff", width=2)
        draw.text((96, 611), overlay[:48], font=small_font, fill="#0958d9")
    return image


def _write_preview_gif(script: dict[str, Any], job_dir: Path) -> Path:
    frames_dir = job_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    scenes = script.get("scenes") or []
    if not scenes:
        scenes = [{"type": "title", "text": script.get("title") or "视频预览"}]

    frames = []
    for index, scene in enumerate(scenes, start=1):
        frame = _scene_frame(script, scene, index, len(scenes))
        frame_path = frames_dir / f"frame_{index:03d}.png"
        frame.save(frame_path)
        frames.append(frame)

    gif_path = job_dir / "preview.gif"
    duration_ms = [max(1, int(scene.get("duration") or 4)) * 1000 for scene in scenes]
    frames[0].save(
        gif_path,
        save_all=True,
        append_images=frames[1:],
        duration=duration_ms,
        loop=0,
        optimize=False,
    )
    return gif_path


def _write_preview_html(script: dict[str, Any], job_dir: Path, gif_path: Path) -> Path:
    scenes = script.get("scenes") or []
    rows = []
    for index, scene in enumerate(scenes, start=1):
        rows.append(
            "<tr>"
            f"<td>{index}</td>"
            f"<td>{html.escape(str(scene.get('type') or ''))}</td>"
            f"<td>{html.escape(str(scene.get('duration') or ''))} 秒</td>"
            f"<td>{html.escape(str(scene.get('subtitle') or scene.get('text') or ''))}</td>"
            f"<td>{html.escape(str(scene.get('voice') or ''))}</td>"
            f"<td>{html.escape(str(scene.get('asset') or ''))}</td>"
            "</tr>"
        )

    html_text = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(script.get("title") or "视频预览")}</title>
  <style>
    body {{ margin: 0; font-family: "Microsoft YaHei", Arial, sans-serif; background: #f5f7fa; color: #1f2937; }}
    main {{ max-width: 1120px; margin: 0 auto; padding: 24px; }}
    h1 {{ font-size: 26px; margin: 0 0 16px; }}
    .preview {{ width: 100%; border: 1px solid #e5e7eb; background: #fff; border-radius: 8px; padding: 16px; box-sizing: border-box; }}
    .preview img {{ width: 100%; display: block; border-radius: 6px; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; margin-top: 18px; border-radius: 8px; overflow: hidden; }}
    th, td {{ border-bottom: 1px solid #edf2f7; padding: 10px 12px; text-align: left; vertical-align: top; font-size: 14px; }}
    th {{ background: #102a43; color: #fff; }}
  </style>
</head>
<body>
  <main>
    <h1>{html.escape(script.get("title") or "视频预览")}</h1>
    <div class="preview"><img src="{gif_path.name}" alt="视频动态预览" /></div>
    <table>
      <thead><tr><th>#</th><th>类型</th><th>时长</th><th>字幕</th><th>配音</th><th>素材</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table>
  </main>
</body>
</html>
"""
    preview_path = job_dir / "preview.html"
    preview_path.write_text(html_text, encoding="utf-8")
    return preview_path


def _relative(path: Path) -> str:
    try:
        return str(path.relative_to(config.PROJECT_ROOT))
    except ValueError:
        return str(path)


def _load_script(job_id: str) -> dict[str, Any]:
    path = _job_script_path(job_id)
    if not path.exists():
        raise FileNotFoundError(job_id)
    return json.loads(path.read_text(encoding="utf-8"))


def _load_existing_job(job_id: str) -> dict[str, Any]:
    path = _job_file_path(job_id)
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _expected_assets(script: dict[str, Any]) -> list[str]:
    names: list[str] = []
    for scene in script.get("scenes") or []:
        asset_name = (scene.get("asset") or "").strip()
        if asset_name and asset_name not in names:
            names.append(_safe_asset_name(asset_name))
    return names


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def _ffprobe_path() -> str | None:
    direct = shutil.which("ffprobe")
    if direct:
        return direct
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None
    candidate = str(Path(ffmpeg).with_name("ffprobe.exe"))
    return candidate if Path(candidate).exists() else None


def _probe_duration(path: Path) -> float:
    ffprobe = _ffprobe_path()
    if not ffprobe or not path.exists():
        return 0.0
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
        return max(0.0, float((result.stdout or "0").strip() or "0"))
    except Exception:
        return 0.0


def _resolve_tts_options(
    job_id: str,
    *,
    enable_tts: bool | None = None,
    tts_voice: str | None = None,
    tts_rate: str | None = None,
) -> tuple[bool, str, str]:
    existing = _load_existing_job(job_id)
    enabled = existing.get("tts_enabled", False) if enable_tts is None else bool(enable_tts)
    voice = existing.get("tts_voice") or DEFAULT_TTS_VOICE
    rate = existing.get("tts_rate") or DEFAULT_TTS_RATE
    if tts_voice:
        voice = tts_voice
    if tts_rate:
        rate = tts_rate
    return enabled, voice, rate


def get_asset_status(
    job_id: str,
    script: dict[str, Any] | None = None,
    *,
    tts_enabled: bool | None = None,
    tts_voice: str | None = None,
    tts_rate: str | None = None,
) -> dict[str, Any]:
    ensure_video_dirs()
    job_id = _clean_job_id(job_id)
    script = script or _load_script(job_id)
    asset_dir = _asset_dir(job_id)
    asset_dir.mkdir(parents=True, exist_ok=True)

    expected = _expected_assets(script)
    actual_files = _iter_asset_files(asset_dir)
    consumed_files: set[Path] = set()
    assets = []
    ready_assets = 0

    for asset_name in expected:
        path = _find_asset_file(asset_dir, asset_name)
        uploaded = path is not None
        if uploaded:
            ready_assets += 1
            consumed_files.add(path.resolve())
        assets.append(
            {
                "asset_name": asset_name,
                "expected": True,
                "uploaded": uploaded,
                "relative_path": _relative(path) if path else "",
                "absolute_path": str(path) if path else str(asset_dir / asset_name),
                "size_bytes": path.stat().st_size if path else 0,
            }
        )

    for path in actual_files:
        if path.resolve() in consumed_files:
            continue
        assets.append(
            {
                "asset_name": str(path.relative_to(asset_dir)),
                "expected": False,
                "uploaded": True,
                "relative_path": _relative(path),
                "absolute_path": str(path),
                "size_bytes": path.stat().st_size,
            }
        )

    enabled, voice, rate = _resolve_tts_options(job_id, enable_tts=tts_enabled, tts_voice=tts_voice, tts_rate=tts_rate)
    tts_status = get_tts_status(job_id, script, enabled=enabled, voice=voice, rate=rate)
    missing = [item["asset_name"] for item in assets if item["expected"] and not item["uploaded"]]

    return {
        "job_id": job_id,
        "asset_dir": str(asset_dir),
        "ffmpeg_available": ffmpeg_available(),
        "render_ready": ready_assets == len(expected) if expected else True,
        "total_expected_assets": len(expected),
        "ready_assets": ready_assets,
        "missing_assets": missing,
        "assets": assets,
        **tts_status,
        "subtitle_path": _relative(_subtitle_path(job_id)) if _subtitle_path(job_id).exists() else "",
        "subtitle_ready": _subtitle_path(job_id).exists(),
    }


def _build_job_payload(
    job_id: str,
    title: str,
    *,
    preview_path: Path,
    preview_gif_path: Path,
    script_path: Path,
    output_path: Path | None,
    status: str,
    message: str,
    used_real_assets: int,
    tts_enabled: bool,
    tts_voice: str,
    tts_rate: str,
) -> dict[str, Any]:
    asset_status = get_asset_status(
        job_id,
        tts_enabled=tts_enabled,
        tts_voice=tts_voice,
        tts_rate=tts_rate,
    )
    return {
        "job_id": job_id,
        "status": status,
        "title": title,
        "message": message,
        "script_path": _relative(script_path),
        "preview_path": _relative(preview_path),
        "preview_gif_path": _relative(preview_gif_path),
        "output_path": _relative(output_path) if output_path and output_path.exists() else "",
        "preview_url": f"/api/video-render/jobs/{job_id}/preview",
        "download_url": f"/api/video-render/jobs/{job_id}/download",
        "asset_dir": asset_status["asset_dir"],
        "ffmpeg_available": asset_status["ffmpeg_available"],
        "used_real_assets": used_real_assets,
        "total_expected_assets": asset_status["total_expected_assets"],
        "ready_assets": asset_status["ready_assets"],
        "missing_assets": asset_status["missing_assets"],
        "tts_available": asset_status["tts_available"],
        "tts_enabled": asset_status["tts_enabled"],
        "tts_ready": asset_status["tts_ready"],
        "tts_voice": asset_status["tts_voice"],
        "tts_rate": asset_status["tts_rate"],
        "tts_dir": asset_status["tts_dir"],
        "tts_tracks_ready": asset_status["tts_tracks_ready"],
        "tts_tracks_total": asset_status["tts_tracks_total"],
        "tts_engine": asset_status["tts_engine"],
        "tts_fallback_used": asset_status["tts_fallback_used"],
        "subtitle_path": _relative(_subtitle_path(job_id)) if _subtitle_path(job_id).exists() else "",
        "subtitle_ready": _subtitle_path(job_id).exists(),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }


def _write_job_file(job_dir: Path, job: dict[str, Any]) -> None:
    (job_dir / "job.json").write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")


def _build_segment_plan(job_id: str, script: dict[str, Any], *, enable_tts: bool) -> list[dict[str, Any]]:
    asset_dir = _asset_dir(job_id)
    scenes = script.get("scenes") or []
    plan: list[dict[str, Any]] = []
    for idx, scene in enumerate(scenes, start=1):
        base_duration = float(max(1, int(scene.get("duration") or 4)))
        asset_name = (scene.get("asset") or "").strip()
        asset_path = _find_asset_file(asset_dir, asset_name) if asset_name else None
        tts_path = track_path(job_id, idx)
        audio_path = tts_path if enable_tts and tts_path.exists() and tts_path.stat().st_size > 0 else None
        audio_duration = _probe_duration(audio_path) if audio_path else 0.0
        segment_duration = max(base_duration, audio_duration or 0.0, 1.0)
        plan.append(
            {
                "scene_index": idx,
                "scene": scene,
                "asset_path": asset_path if asset_path and asset_path.exists() else None,
                "audio_path": audio_path,
                "audio_duration": audio_duration,
                "segment_duration": segment_duration,
            }
        )
    return plan


def _render_video_only(job_id: str, script: dict[str, Any], segment_plan: list[dict[str, Any]]) -> tuple[Path | None, int, str]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None, 0, "未检测到 ffmpeg。"

    job_dir = _job_dir(job_id)
    frames_dir = job_dir / "frames"
    output_path = _video_only_path(job_id)
    log_path = job_dir / "render-video.log"
    cmd = [ffmpeg, "-y"]
    filters: list[str] = []
    concat_inputs: list[str] = []
    used_real_assets = 0

    for idx, item in enumerate(segment_plan):
        duration = item["segment_duration"]
        asset_path = item["asset_path"]
        if asset_path:
            if asset_path.suffix.lower() in SUPPORTED_IMAGE_EXTS:
                cmd.extend(["-loop", "1", "-t", f"{duration:.3f}", "-i", str(asset_path)])
            else:
                cmd.extend(["-i", str(asset_path)])
            used_real_assets += 1
        else:
            frame_path = frames_dir / f"frame_{idx + 1:03d}.png"
            if not frame_path.exists():
                frame = _scene_frame(script, item["scene"], idx + 1, len(segment_plan))
                frame.save(frame_path)
            cmd.extend(["-loop", "1", "-t", f"{duration:.3f}", "-i", str(frame_path)])

        filters.append(
            f"[{idx}:v]fps=25,"
            f"scale=1280:720:force_original_aspect_ratio=decrease,"
            f"pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=white,"
            "setsar=1,format=yuv420p,"
            f"tpad=stop_mode=clone:stop_duration={duration:.3f},"
            f"trim=duration={duration:.3f},setpts=PTS-STARTPTS[v{idx}]"
        )
        concat_inputs.append(f"[v{idx}]")

    filters.append("".join(concat_inputs) + f"concat=n={len(segment_plan)}:v=1:a=0[vout]")
    cmd.extend(
        [
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[vout]",
            "-an",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output_path),
        ]
    )

    try:
        result = subprocess.run(
            cmd,
            cwd=str(job_dir),
            check=True,
            capture_output=True,
            text=True,
            timeout=240,
        )
        log_path.write_text(result.stdout + "\n" + result.stderr, encoding="utf-8")
    except subprocess.CalledProcessError as exc:
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        log_path.write_text(
            "\n".join(
                [
                    f"returncode={exc.returncode}",
                    "COMMAND:",
                    " ".join(cmd),
                    "STDOUT:",
                    stdout,
                    "STDERR:",
                    stderr,
                ]
            ),
            encoding="utf-8",
        )
        tail = "\n".join((stderr or stdout or str(exc)).splitlines()[-8:])
        return None, used_real_assets, f"ffmpeg 视频渲染失败：{tail}"
    except Exception as exc:
        log_path.write_text(str(exc), encoding="utf-8")
        return None, used_real_assets, f"ffmpeg 视频渲染失败：{exc}"
    return (output_path if output_path.exists() else None), used_real_assets, ""


def _render_audio_track(job_id: str, segment_plan: list[dict[str, Any]]) -> tuple[Path | None, str]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None, "未检测到 ffmpeg。"
    if not any(item["audio_path"] for item in segment_plan):
        return None, "当前分镜没有可用的 TTS 音轨。"

    job_dir = _job_dir(job_id)
    output_path = _audio_track_path(job_id)
    log_path = job_dir / "render-audio.log"
    cmd = [ffmpeg, "-y"]
    filters: list[str] = []
    concat_inputs: list[str] = []

    for idx, item in enumerate(segment_plan):
        duration = item["segment_duration"]
        audio_path = item["audio_path"]
        if audio_path:
            cmd.extend(["-i", str(audio_path)])
        else:
            cmd.extend(["-f", "lavfi", "-t", f"{duration:.3f}", "-i", "anullsrc=r=24000:cl=mono"])
        filters.append(
            f"[{idx}:a]aresample=24000,apad=whole_dur={duration:.3f},"
            f"atrim=duration={duration:.3f},asetpts=PTS-STARTPTS[a{idx}]"
        )
        concat_inputs.append(f"[a{idx}]")

    filters.append("".join(concat_inputs) + f"concat=n={len(segment_plan)}:v=0:a=1[aout]")
    cmd.extend(
        [
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[aout]",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            str(output_path),
        ]
    )
    try:
        result = subprocess.run(
            cmd,
            cwd=str(job_dir),
            check=True,
            capture_output=True,
            text=True,
            timeout=240,
        )
        log_path.write_text(result.stdout + "\n" + result.stderr, encoding="utf-8")
    except Exception as exc:
        log_path.write_text(str(exc), encoding="utf-8")
        return None, f"ffmpeg 音轨合成失败：{exc}"
    return (output_path if output_path.exists() else None), ""


def _mux_video_streams(
    job_id: str,
    video_path: Path,
    *,
    audio_path: Path | None = None,
    subtitle_path: Path | None = None,
) -> tuple[Path | None, str]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None, "未检测到 ffmpeg。"
    output_path = OUTPUT_ROOT / f"{job_id}.mp4"
    log_path = _job_dir(job_id) / "render-mux.log"
    cmd = [ffmpeg, "-y", "-i", str(video_path)]
    input_count = 1
    if audio_path:
        cmd.extend(["-i", str(audio_path)])
        input_count += 1
    if subtitle_path and subtitle_path.exists():
        cmd.extend(["-i", str(subtitle_path)])
        input_count += 1

    cmd.extend(["-c:v", "copy"])
    if audio_path:
        cmd.extend(["-c:a", "aac", "-b:a", "128k"])
    if subtitle_path and subtitle_path.exists():
        cmd.extend(["-c:s", "mov_text", "-metadata:s:s:0", "language=zho"])
    if audio_path:
        cmd.append("-shortest")
    cmd.append(str(output_path))
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=240)
        log_path.write_text(result.stdout + "\n" + result.stderr, encoding="utf-8")
    except Exception as exc:
        log_path.write_text(str(exc), encoding="utf-8")
        return None, f"ffmpeg 音视频合成失败：{exc}"
    return (output_path if output_path.exists() else None), ""


def _ensure_preview_assets(job_id: str, script: dict[str, Any]) -> tuple[Path, Path]:
    job_dir = _job_dir(job_id)
    job_dir.mkdir(parents=True, exist_ok=True)
    gif_path = _write_preview_gif(script, job_dir)
    preview_path = _write_preview_html(script, job_dir, gif_path)
    return preview_path, gif_path


def _format_srt_time(seconds: float) -> str:
    total_ms = max(0, int(round(seconds * 1000)))
    hours = total_ms // 3_600_000
    total_ms %= 3_600_000
    minutes = total_ms // 60_000
    total_ms %= 60_000
    secs = total_ms // 1000
    millis = total_ms % 1000
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _write_subtitle_file(job_id: str, segment_plan: list[dict[str, Any]]) -> Path | None:
    subtitle_dir = _subtitle_dir(job_id)
    subtitle_dir.mkdir(parents=True, exist_ok=True)
    subtitle_path = _subtitle_path(job_id)

    cursor = 0.0
    lines: list[str] = []
    line_no = 1
    for item in segment_plan:
        subtitle = (item["scene"].get("subtitle") or item["scene"].get("text") or "").strip()
        duration = float(item["segment_duration"])
        start = cursor
        end = cursor + duration
        cursor = end
        if not subtitle:
            continue
        lines.extend(
            [
                str(line_no),
                f"{_format_srt_time(start)} --> {_format_srt_time(end)}",
                subtitle,
                "",
            ]
        )
        line_no += 1

    if not lines:
        if subtitle_path.exists():
            subtitle_path.unlink()
        return None

    subtitle_path.write_text("\n".join(lines), encoding="utf-8")
    return subtitle_path


def create_render_job(
    script: dict[str, Any],
    output_format: str = "auto",
    *,
    enable_tts: bool = False,
    tts_voice: str = DEFAULT_TTS_VOICE,
    tts_rate: str = DEFAULT_TTS_RATE,
) -> dict[str, Any]:
    ensure_video_dirs()
    job_id = str(uuid.uuid4())
    job_dir = _job_dir(job_id)
    job_dir.mkdir(parents=True, exist_ok=True)
    _asset_dir(job_id).mkdir(parents=True, exist_ok=True)

    script_path = _job_script_path(job_id)
    script_path.write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    (job_dir / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")

    preview_path, gif_path = _ensure_preview_assets(job_id, script)
    job = rerender_job(
        job_id,
        output_format=output_format,
        enable_tts=enable_tts,
        tts_voice=tts_voice,
        tts_rate=tts_rate,
    )
    if not preview_path.exists() or not gif_path.exists():
        job["preview_path"] = _relative(preview_path)
        job["preview_gif_path"] = _relative(gif_path)
        _write_job_file(job_dir, job)
    return job


def rerender_job(
    job_id: str,
    output_format: str = "auto",
    *,
    enable_tts: bool | None = None,
    tts_voice: str | None = None,
    tts_rate: str | None = None,
) -> dict[str, Any]:
    ensure_video_dirs()
    job_id = _clean_job_id(job_id)
    script = _load_script(job_id)
    preview_path, gif_path = _ensure_preview_assets(job_id, script)
    script_path = _job_script_path(job_id)

    enabled, voice, rate = _resolve_tts_options(job_id, enable_tts=enable_tts, tts_voice=tts_voice, tts_rate=tts_rate)
    tts_note = ""
    if enabled:
        if tts_available():
            try:
                tts_meta = generate_tts_tracks(job_id, script, voice=voice, rate=rate)
                if tts_meta.get("fallback_used"):
                    tts_note = "Edge TTS 未返回音频，已改用本机语音兜底。"
            except Exception as exc:
                enabled = False
                tts_note = f"TTS 生成失败，已回退到静音成片：{exc}"
        else:
            enabled = False
            tts_note = "当前环境未安装 edge-tts，已回退到静音成片。"

    segment_plan = _build_segment_plan(job_id, script, enable_tts=enabled)
    subtitle_path = _write_subtitle_file(job_id, segment_plan)
    output_path: Path | None = None
    used_real_assets = 0

    status = "preview_ready"
    message = "已生成审核预览。"
    if output_format in ("auto", "mp4") and ffmpeg_available():
        video_path, used_real_assets, err = _render_video_only(job_id, script, segment_plan)
        if video_path:
            output_path = video_path
            if enabled:
                audio_path, audio_err = _render_audio_track(job_id, segment_plan)
                if audio_path:
                    muxed_path, mux_err = _mux_video_streams(
                        job_id,
                        video_path,
                        audio_path=audio_path,
                        subtitle_path=subtitle_path,
                    )
                    if muxed_path:
                        output_path = muxed_path
                    else:
                        tts_note = mux_err
                elif audio_err:
                    tts_note = audio_err
            elif subtitle_path:
                muxed_path, mux_err = _mux_video_streams(
                    job_id,
                    video_path,
                    subtitle_path=subtitle_path,
                )
                if muxed_path:
                    output_path = muxed_path
                elif mux_err:
                    tts_note = mux_err
            total_expected = len(_expected_assets(script))
            if total_expected and used_real_assets < total_expected:
                status = "mp4_partial"
                message = f"已生成 MP4；{used_real_assets}/{total_expected} 个素材使用了真实素材，其余位置使用预览占位画面。"
            elif total_expected:
                status = "mp4_ready"
                message = "已生成 MP4 视频，全部操作素材已接入。"
            else:
                status = "mp4_ready"
                message = "已生成 MP4 视频预览。"
            if enabled:
                message += " 已接入 TTS 配音。"
                if tts_note:
                    message += f" {tts_note}"
            if subtitle_path:
                message += " 已附带字幕轨。"
        elif output_format == "mp4":
            status = "mp4_unavailable"
            message = err or "未能生成 MP4。"
        else:
            status = "preview_ready"
            message = err or "已生成审核预览。"
    elif output_format == "mp4":
        status = "mp4_unavailable"
        message = "未检测到 ffmpeg，暂未生成 MP4。"
    elif not ffmpeg_available():
        message = "已生成审核预览；本机未检测到 ffmpeg，暂未生成 MP4。"

    if tts_note:
        message = f"{message} {tts_note}".strip()

    job = _build_job_payload(
        job_id,
        script.get("title") or "视频预览",
        preview_path=preview_path,
        preview_gif_path=gif_path,
        script_path=script_path,
        output_path=output_path,
        status=status,
        message=message,
        used_real_assets=used_real_assets,
        tts_enabled=enabled,
        tts_voice=voice,
        tts_rate=rate,
    )
    _write_job_file(_job_dir(job_id), job)
    return job


def save_uploaded_asset(job_id: str, filename: str, content: bytes, asset_name: str = "") -> dict[str, Any]:
    ensure_video_dirs()
    job_id = _clean_job_id(job_id)
    script = _load_script(job_id)
    source_name = _safe_asset_name(filename)
    requested_name = _safe_asset_name(asset_name) if asset_name else source_name
    source_suffix = Path(source_name).suffix.lower()
    requested = Path(requested_name)
    target_name = requested_name
    if source_suffix in SUPPORTED_IMAGE_EXTS and requested.suffix.lower() in SUPPORTED_VIDEO_EXTS:
        target_name = f"{requested.stem}{source_suffix}"
    target_name = _safe_asset_name(target_name)
    expected = set(_expected_assets(script))
    if expected and not any(_asset_matches_expected(Path(target_name), expected_name) for expected_name in expected):
        raise ValueError(f"asset name must match expected names: {', '.join(sorted(expected))}")

    path = _asset_dir(job_id) / target_name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return get_asset_status(job_id, script)


def get_render_job(job_id: str) -> dict[str, Any]:
    ensure_video_dirs()
    job_id = _clean_job_id(job_id)
    job_path = _job_file_path(job_id)
    if not job_path.exists():
        raise FileNotFoundError(job_id)

    job = json.loads(job_path.read_text(encoding="utf-8"))
    asset_status = get_asset_status(
        job_id,
        tts_enabled=job.get("tts_enabled"),
        tts_voice=job.get("tts_voice"),
        tts_rate=job.get("tts_rate"),
    )
    job.update(
        {
            "asset_dir": asset_status["asset_dir"],
            "ffmpeg_available": asset_status["ffmpeg_available"],
            "total_expected_assets": asset_status["total_expected_assets"],
            "ready_assets": asset_status["ready_assets"],
            "missing_assets": asset_status["missing_assets"],
            "tts_available": asset_status["tts_available"],
            "tts_enabled": asset_status["tts_enabled"],
            "tts_ready": asset_status["tts_ready"],
            "tts_voice": asset_status["tts_voice"],
            "tts_rate": asset_status["tts_rate"],
        "tts_dir": asset_status["tts_dir"],
        "tts_tracks_ready": asset_status["tts_tracks_ready"],
        "tts_tracks_total": asset_status["tts_tracks_total"],
        "tts_engine": asset_status["tts_engine"],
        "tts_fallback_used": asset_status["tts_fallback_used"],
    }
    )
    return job


def get_preview_path(job_id: str) -> Path:
    job = get_render_job(job_id)
    path = config.PROJECT_ROOT / job["preview_path"]
    if not path.exists():
        raise FileNotFoundError(job_id)
    return path


def get_preview_gif_path(job_id: str) -> Path:
    job = get_render_job(job_id)
    path = config.PROJECT_ROOT / job["preview_gif_path"]
    if not path.exists():
        raise FileNotFoundError(job_id)
    return path


def get_download_path(job_id: str) -> Path:
    job = get_render_job(job_id)
    output_path = job.get("output_path")
    if output_path:
        path = config.PROJECT_ROOT / output_path
        if path.exists():
            return path
    preview_path = config.PROJECT_ROOT / job["preview_path"]
    if preview_path.exists():
        return preview_path
    raise FileNotFoundError(job_id)
