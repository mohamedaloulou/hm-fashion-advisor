"""
ingest.py  —  One-time ingestion script
Reads ready_file.json → embeds text → upserts vectors to Pinecone.

Run once before starting the Streamlit app:
    python ingest.py
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from pinecone import Pinecone
from sentence_transformers import SentenceTransformer

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
load_dotenv()

# ── Config (must match app2.py) ───────────────────────────────────────────────
JSON_PATH         = os.getenv("JSON_PATH", "./ready_file.json")
PINECONE_INDEX    = os.getenv("PINECONE_INDEX", "hm-products")
PINECONE_NAMESPACE = os.getenv("PINECONE_NAMESPACE", "products")
EMBEDDING_MODEL   = os.getenv("EMBEDDING_MODEL", "sentence-transformers/paraphrase-MiniLM-L3-v2")
EMBEDDING_DEVICE  = os.getenv("EMBEDDING_DEVICE", "cpu")
BATCH_SIZE        = int(os.getenv("BATCH_SIZE", "32"))


def load_documents(json_path: str) -> list[dict]:
    raw = json.loads(Path(json_path).read_text(encoding="utf-8"))
    docs = []
    for row in raw:
        docs.append(
            {
                "text": row.get("text", ""),
                "metadata": row.get("metadata", {}),
            }
        )
    print(f"✅ Loaded {len(docs)} documents from {json_path}")
    return docs


def get_embedding_model() -> SentenceTransformer:
    return SentenceTransformer(EMBEDDING_MODEL, device=EMBEDDING_DEVICE)


def get_pinecone_client() -> Pinecone:
    api_key = os.getenv("PINECONE_API_KEY")
    if not api_key:
        raise RuntimeError("PINECONE_API_KEY is not set")
    return Pinecone(api_key=api_key)


def get_index():
    client = get_pinecone_client()
    return client.Index(PINECONE_INDEX)


def ingest(docs: list[dict]) -> None:
    print(f"⏳ Loading embedding model: {EMBEDDING_MODEL}")
    model = get_embedding_model()

    print(f"⏳ Upserting into Pinecone index '{PINECONE_INDEX}' ...")
    index = get_index()

    for start in range(0, len(docs), BATCH_SIZE):
        batch = docs[start : start + BATCH_SIZE]
        payloads = [(doc, (doc.get("text", "") or "").strip()) for doc in batch]
        payloads = [(doc, text) for doc, text in payloads if text]
        if not payloads:
            continue

        texts = [text for _, text in payloads]
        embeddings = model.encode(
            texts,
            batch_size=min(16, len(texts)),
            convert_to_numpy=True,
            normalize_embeddings=False,
            show_progress_bar=False,
        )

        vectors = []
        for offset, ((doc, text), embedding) in enumerate(zip(payloads, embeddings)):
            metadata = dict(doc.get("metadata", {}) or {})
            metadata["text"] = text
            vectors.append(
                {
                    "id": str(start + offset),
                    "values": embedding.tolist(),
                    "metadata": metadata,
                }
            )

        if vectors:
            index.upsert(vectors=vectors, namespace=PINECONE_NAMESPACE)

        print(f"   → Upserted {min(start + BATCH_SIZE, len(docs))} / {len(docs)}")

    print(f"✅ Done! Vectors are in Pinecone index '{PINECONE_INDEX}'")


if __name__ == "__main__":
    documents = load_documents(JSON_PATH)
    ingest(documents)
