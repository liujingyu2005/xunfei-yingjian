"""Markdown-aware intelligent chunking."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from uuid import uuid4

from rag_pipeline import config

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)


@dataclass
class TextChunk:
    chunk_id: str
    text: str
    source: str
    heading_path: str


def _split_by_separators(text: str, chunk_size: int, overlap: int) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    separators = ["\n\n", "\n", "。", "！", "？", ".", "!", "?", "；", ";", " ", ""]
    return _recursive_split(text, separators, chunk_size, overlap)


def _recursive_split(
    text: str, separators: list[str], chunk_size: int, overlap: int
) -> list[str]:
    if len(text) <= chunk_size:
        return [text] if text.strip() else []

    sep = separators[0]
    rest = separators[1:] if len(separators) > 1 else [""]

    if sep == "":
        chunks: list[str] = []
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            piece = text[start:end].strip()
            if piece:
                chunks.append(piece)
            if end >= len(text):
                break
            start = max(0, end - overlap)
        return chunks

    parts = text.split(sep)
    merged: list[str] = []
    current = ""
    for part in parts:
        candidate = part if not current else f"{current}{sep}{part}"
        if len(candidate) <= chunk_size:
            current = candidate
            continue
        if current.strip():
            merged.append(current.strip())
        if len(part) > chunk_size:
            merged.extend(_recursive_split(part, rest, chunk_size, overlap))
            current = ""
        else:
            current = part
    if current.strip():
        merged.append(current.strip())

    # Apply overlap across sibling pieces when needed
    if overlap <= 0 or len(merged) <= 1:
        return merged

    overlapped: list[str] = []
    for i, piece in enumerate(merged):
        if i == 0:
            overlapped.append(piece)
            continue
        prev_tail = overlapped[-1][-overlap:]
        combined = f"{prev_tail}{piece}" if not piece.startswith(prev_tail) else piece
        if len(combined) > chunk_size * 2:
            overlapped.append(piece)
        else:
            overlapped.append(combined[:chunk_size] if len(combined) > chunk_size else combined)
    return overlapped


def _iter_sections(markdown: str) -> list[tuple[str, str]]:
    """Return list of (heading_path, section_body)."""
    matches = list(HEADING_RE.finditer(markdown))
    if not matches:
        return [("", markdown.strip())]

    sections: list[tuple[str, str]] = []
    stack: list[tuple[int, str]] = []

    # Preamble before first heading
    pre = markdown[: matches[0].start()].strip()
    if pre:
        sections.append(("", pre))

    for i, match in enumerate(matches):
        level = len(match.group(1))
        title = match.group(2).strip()
        while stack and stack[-1][0] >= level:
            stack.pop()
        stack.append((level, title))
        heading_path = " > ".join(t for _, t in stack)

        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(markdown)
        body = markdown[start:end].strip()
        # Keep heading text in chunk for context
        content = f"{'#' * level} {title}\n\n{body}".strip()
        sections.append((heading_path, content))

    return sections


def chunk_markdown(
    markdown: str,
    *,
    source: str = "",
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[TextChunk]:
    chunk_size = chunk_size or config.CHUNK_SIZE
    chunk_overlap = chunk_overlap or config.CHUNK_OVERLAP

    chunks: list[TextChunk] = []
    for heading_path, section in _iter_sections(markdown):
        pieces = _split_by_separators(section, chunk_size, chunk_overlap)
        for piece in pieces:
            chunks.append(
                TextChunk(
                    chunk_id=uuid4().hex,
                    text=piece,
                    source=source,
                    heading_path=heading_path,
                )
            )
    return chunks


def chunk_file(
    md_path: Path,
    *,
    output_dir: Path | None = None,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> Path:
    config.ensure_data_dirs()
    md_path = Path(md_path)
    text = md_path.read_text(encoding="utf-8")
    chunks = chunk_markdown(
        text,
        source=md_path.name,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    output_dir = Path(output_dir or config.DATA_CHUNKS)
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / f"{md_path.stem}.json"
    payload = [asdict(c) for c in chunks]
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Smart-chunk Markdown for RAG")
    parser.add_argument("--input", required=True, help="Path to .md file")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--chunk-size", type=int, default=None)
    parser.add_argument("--chunk-overlap", type=int, default=None)
    args = parser.parse_args()

    out = chunk_file(
        Path(args.input),
        output_dir=args.output_dir,
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
    )
    data = json.loads(out.read_text(encoding="utf-8"))
    print(f"Chunks saved: {out} ({len(data)} chunks)")


if __name__ == "__main__":
    main()
