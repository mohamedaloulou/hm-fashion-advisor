from __future__ import annotations

from typing import Any, Sequence


def build_pinecone_vector(doc: dict[str, Any], index: int, embedding: Sequence[float]) -> dict[str, Any]:
    metadata = dict(doc.get("metadata", {}) or {})
    metadata["text"] = doc.get("text", "")
    return {
        "id": str(index),
        "values": [float(value) for value in embedding],
        "metadata": metadata,
    }


def format_pinecone_hits(matches: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    for match in matches:
        metadata = dict(match.get("metadata", {}) or {})
        text = metadata.pop("text", "")
        docs.append({"text": text, "metadata": metadata})
    return docs
