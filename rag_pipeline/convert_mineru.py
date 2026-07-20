"""Convert documents to Markdown via MinerU Precision API."""

from __future__ import annotations

import argparse
import io
import json
import re
import time
import zipfile
from pathlib import Path
from typing import Any
from uuid import uuid4

import requests

from rag_pipeline import config

SUPPORTED_SUFFIXES = {
    ".pdf",
    ".doc",
    ".docx",
    ".ppt",
    ".pptx",
    ".xls",
    ".xlsx",
    ".png",
    ".jpg",
    ".jpeg",
    ".jp2",
    ".webp",
    ".gif",
    ".bmp",
    ".html",
    ".htm",
}


class MinerUError(RuntimeError):
    pass


def _headers() -> dict[str, str]:
    token = config.require_mineru_key()
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "*/*",
    }


def _safe_doc_id(name: str) -> str:
    stem = Path(name).stem
    cleaned = re.sub(r"[^\w\-.\u4e00-\u9fff]+", "_", stem).strip("_")
    return cleaned or uuid4().hex[:8]


def _extract_markdown_from_zip(zip_bytes: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        candidates = [n for n in zf.namelist() if n.endswith("full.md")]
        if not candidates:
            md_files = [n for n in zf.namelist() if n.lower().endswith(".md")]
            if not md_files:
                raise MinerUError("Zip result has no Markdown file (full.md).")
            candidates = md_files
        # Prefer root-level full.md
        preferred = sorted(
            candidates,
            key=lambda n: (0 if n.endswith("full.md") else 1, n.count("/"), len(n)),
        )
        with zf.open(preferred[0]) as f:
            return f.read().decode("utf-8", errors="replace")


def convert_local_file(
    file_path: Path,
    *,
    output_dir: Path | None = None,
    model_version: str | None = None,
) -> Path:
    """Upload a local file to MinerU and save Markdown to data/markdown."""
    file_path = Path(file_path).resolve()
    if not file_path.is_file():
        raise FileNotFoundError(file_path)
    if file_path.suffix.lower() not in SUPPORTED_SUFFIXES:
        raise MinerUError(f"Unsupported file type: {file_path.suffix}")

    config.ensure_data_dirs()
    output_dir = Path(output_dir or config.DATA_MARKDOWN)
    output_dir.mkdir(parents=True, exist_ok=True)

    model_version = model_version or config.MINERU_MODEL_VERSION
    if file_path.suffix.lower() in {".html", ".htm"}:
        model_version = "MinerU-HTML"

    data_id = _safe_doc_id(file_path.name)
    batch_payload: dict[str, Any] = {
        "files": [{"name": file_path.name, "data_id": data_id}],
        "model_version": model_version,
        "enable_formula": True,
        "enable_table": True,
        "language": "ch",
    }

    apply_url = f"{config.MINERU_BASE_URL}/file-urls/batch"
    resp = requests.post(apply_url, headers=_headers(), json=batch_payload, timeout=60)
    if resp.status_code != 200:
        raise MinerUError(f"Apply upload URL failed HTTP {resp.status_code}: {resp.text}")
    body = resp.json()
    if body.get("code") != 0:
        raise MinerUError(f"Apply upload URL failed: {body.get('msg')}")

    batch_id = body["data"]["batch_id"]
    file_urls = body["data"]["file_urls"]
    if not file_urls:
        raise MinerUError("No file_urls returned from MinerU.")

    with open(file_path, "rb") as f:
        put_resp = requests.put(file_urls[0], data=f, timeout=300)
    if put_resp.status_code not in (200, 201):
        raise MinerUError(f"File upload failed HTTP {put_resp.status_code}: {put_resp.text}")

    result = _poll_batch(batch_id, data_id=data_id)
    zip_url = result.get("full_zip_url")
    if not zip_url:
        raise MinerUError(f"No full_zip_url in result: {result}")

    zip_resp = requests.get(zip_url, timeout=300)
    zip_resp.raise_for_status()
    markdown = _extract_markdown_from_zip(zip_resp.content)

    out_path = output_dir / f"{data_id}.md"
    out_path.write_text(markdown, encoding="utf-8")

    meta_path = output_dir / f"{data_id}.meta.json"
    meta_path.write_text(
        json.dumps(
            {
                "source": file_path.name,
                "source_path": str(file_path),
                "data_id": data_id,
                "batch_id": batch_id,
                "model_version": model_version,
                "markdown_path": str(out_path),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return out_path


def convert_url(
    url: str,
    *,
    output_name: str | None = None,
    output_dir: Path | None = None,
    model_version: str | None = None,
) -> Path:
    """Parse a remote public URL with MinerU single-task API."""
    config.ensure_data_dirs()
    output_dir = Path(output_dir or config.DATA_MARKDOWN)
    output_dir.mkdir(parents=True, exist_ok=True)
    model_version = model_version or config.MINERU_MODEL_VERSION

    data_id = _safe_doc_id(output_name or Path(url.split("?")[0]).name or uuid4().hex)
    payload = {
        "url": url,
        "model_version": model_version,
        "data_id": data_id,
        "enable_formula": True,
        "enable_table": True,
        "language": "ch",
    }
    create_url = f"{config.MINERU_BASE_URL}/extract/task"
    resp = requests.post(create_url, headers=_headers(), json=payload, timeout=60)
    if resp.status_code != 200:
        raise MinerUError(f"Create task failed HTTP {resp.status_code}: {resp.text}")
    body = resp.json()
    if body.get("code") != 0:
        raise MinerUError(f"Create task failed: {body.get('msg')}")

    task_id = body["data"]["task_id"]
    result = _poll_task(task_id)
    zip_url = result.get("full_zip_url")
    if not zip_url:
        raise MinerUError(f"No full_zip_url in task result: {result}")

    zip_resp = requests.get(zip_url, timeout=300)
    zip_resp.raise_for_status()
    markdown = _extract_markdown_from_zip(zip_resp.content)

    out_path = output_dir / f"{data_id}.md"
    out_path.write_text(markdown, encoding="utf-8")
    return out_path


def _poll_batch(batch_id: str, data_id: str | None = None) -> dict[str, Any]:
    url = f"{config.MINERU_BASE_URL}/extract-results/batch/{batch_id}"
    deadline = time.time() + config.MINERU_POLL_TIMEOUT
    while time.time() < deadline:
        resp = requests.get(url, headers=_headers(), timeout=60)
        if resp.status_code != 200:
            raise MinerUError(f"Poll batch failed HTTP {resp.status_code}: {resp.text}")
        body = resp.json()
        if body.get("code") != 0:
            raise MinerUError(f"Poll batch failed: {body.get('msg')}")

        extract_list = body.get("data", {}).get("extract_result") or []
        if isinstance(extract_list, dict):
            extract_list = [extract_list]

        item = None
        if data_id:
            for er in extract_list:
                if er.get("data_id") == data_id:
                    item = er
                    break
        if item is None and extract_list:
            item = extract_list[0]
        if item is None:
            time.sleep(config.MINERU_POLL_INTERVAL)
            continue

        state = item.get("state")
        if state == "done":
            return item
        if state == "failed":
            raise MinerUError(f"MinerU parse failed: {item.get('err_msg')}")
        time.sleep(config.MINERU_POLL_INTERVAL)

    raise MinerUError(f"Poll batch timed out after {config.MINERU_POLL_TIMEOUT}s")


def _poll_task(task_id: str) -> dict[str, Any]:
    url = f"{config.MINERU_BASE_URL}/extract/task/{task_id}"
    deadline = time.time() + config.MINERU_POLL_TIMEOUT
    while time.time() < deadline:
        resp = requests.get(url, headers=_headers(), timeout=60)
        if resp.status_code != 200:
            raise MinerUError(f"Poll task failed HTTP {resp.status_code}: {resp.text}")
        body = resp.json()
        if body.get("code") != 0:
            raise MinerUError(f"Poll task failed: {body.get('msg')}")
        data = body.get("data") or {}
        state = data.get("state")
        if state == "done":
            return data
        if state == "failed":
            raise MinerUError(f"MinerU parse failed: {data.get('err_msg')}")
        time.sleep(config.MINERU_POLL_INTERVAL)
    raise MinerUError(f"Poll task timed out after {config.MINERU_POLL_TIMEOUT}s")


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert document to Markdown with MinerU")
    parser.add_argument("--input", required=True, help="Local file path or http(s) URL")
    parser.add_argument("--output-dir", default=None)
    args = parser.parse_args()

    target = args.input
    if target.startswith("http://") or target.startswith("https://"):
        path = convert_url(target, output_dir=args.output_dir)
    else:
        path = convert_local_file(Path(target), output_dir=args.output_dir)
    print(f"Markdown saved: {path}")


if __name__ == "__main__":
    main()
