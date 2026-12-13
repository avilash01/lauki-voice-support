"""Lightweight retrieval over the project's Lauki support PDFs."""

from __future__ import annotations

import math
import re
from functools import lru_cache
from pathlib import Path

import fitz

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = PROJECT_ROOT / "docs"
TOKEN_PATTERN = re.compile(r"[a-z0-9]+", re.IGNORECASE)
CHUNK_SIZE = 950
CHUNK_OVERLAP = 120


def _split_text(text: str) -> list[str]:
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + CHUNK_SIZE, len(normalized))
        if end < len(normalized):
            boundary = normalized.rfind(" ", start + CHUNK_SIZE // 2, end)
            if boundary > start:
                end = boundary
        chunks.append(normalized[start:end].strip())
        if end == len(normalized):
            break
        start = max(end - CHUNK_OVERLAP, start + 1)
    return chunks


@lru_cache(maxsize=1)
def _load_chunks() -> tuple[dict[str, object], ...]:
    records: list[dict[str, object]] = []
    for path in sorted(DOCS_DIR.glob("*.pdf")):
        try:
            with fitz.open(path) as pdf:
                for page_number, page in enumerate(pdf, start=1):
                    for text in _split_text(page.get_text()):
                        terms = [item.lower() for item in TOKEN_PATTERN.findall(text)]
                        if terms:
                            records.append(
                                {
                                    "source": path.name,
                                    "page": page_number,
                                    "text": text,
                                    "terms": terms,
                                }
                            )
        except (OSError, fitz.FileDataError):
            continue
    return tuple(records)


def search_documents(query: str, limit: int = 4) -> str:
    """Return the most relevant passages with citations."""
    chunks = _load_chunks()
    query_terms = [item.lower() for item in TOKEN_PATTERN.findall(query)]
    if not chunks or not query_terms:
        return "I couldn't find matching information in the Lauki support documents."

    document_frequency: dict[str, int] = {}
    for chunk in chunks:
        for term in set(chunk["terms"]):
            document_frequency[term] = document_frequency.get(term, 0) + 1

    total = len(chunks)
    scored: list[tuple[float, dict[str, object]]] = []
    for chunk in chunks:
        terms = chunk["terms"]
        length_norm = math.sqrt(max(len(terms), 1))
        score = 0.0
        for term in query_terms:
            frequency = terms.count(term)
            if frequency:
                inverse_frequency = math.log(1 + total / (1 + document_frequency.get(term, 0)))
                score += inverse_frequency * (1 + math.log(frequency)) / length_norm
        if score:
            scored.append((score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    if not scored:
        return "I couldn't find that information in the Lauki support documents."

    return "\n\n".join(
        f"Source: {chunk['source']} · Page {chunk['page']}\n{chunk['text']}"
        for _, chunk in scored[:limit]
    )

