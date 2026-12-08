"""Text chunking and content hashing for embedding documents."""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TextChunk:
    """One text chunk ready for embedding."""

    chunk_index: int
    text: str
    content_hash: str


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def stable_doc_id(
    source_type: str,
    source_id: str,
    chunk_index: int,
    embedding_version: str,
) -> str:
    material = f"emb:{source_type}:{source_id}:{chunk_index}:{embedding_version}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, material))


def chunk_text(text: str, *, chunk_size: int, chunk_overlap: int) -> list[TextChunk]:
    """Split text into overlapping character windows on paragraph/sentence boundaries when possible."""

    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [TextChunk(chunk_index=0, text=cleaned, content_hash=content_hash(cleaned))]

    chunks: list[TextChunk] = []
    start = 0
    index = 0
    while start < len(cleaned):
        end = min(start + chunk_size, len(cleaned))
        if end < len(cleaned):
            # Prefer breaking on sentence/space near the window end.
            window = cleaned[start:end]
            break_at = max(window.rfind(". "), window.rfind(" "))
            if break_at > chunk_size // 3:
                end = start + break_at + 1
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(TextChunk(chunk_index=index, text=piece, content_hash=content_hash(piece)))
            index += 1
        if end >= len(cleaned):
            break
        start = max(end - chunk_overlap, start + 1)
    return chunks
