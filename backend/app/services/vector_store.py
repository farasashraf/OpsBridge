"""Hybrid semantic + pgvector-compatible SOP retrieval store."""

import hashlib
import math
import re
from typing import Any

from sqlalchemy.orm import Session

from app.models import SopDocument

EMBEDDING_DIM = 128

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "in", "is", "it", "of", "on", "or", "that", "the", "to", "was", "with",
    "this", "will", "can", "all", "any", "if", "not", "no", "per",
}


def _tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w for w in words if w not in _STOPWORDS and len(w) > 1]


def embed_text(text: str, dim: int = EMBEDDING_DIM) -> list[float]:
    """Generate a deterministic L2-normalized embedding from unigrams, bigrams, and 3-char subwords."""
    vec = [0.0] * dim
    tokens = _tokenize(text)
    if not tokens:
        return vec

    features: list[tuple[str, float]] = []
    for tok in tokens:
        features.append((f"w:{tok}", 1.5))
        if len(tok) >= 4:
            for i in range(len(tok) - 2):
                features.append((f"c:{tok[i:i+3]}", 0.4))
    for i in range(len(tokens) - 1):
        features.append((f"b:{tokens[i]}_{tokens[i+1]}", 1.8))

    for feat, weight in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [round(v / norm, 6) for v in vec]
    return vec


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two equal-length vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return max(0.0, min(1.0, dot / (na * nb)))


def search_sops(
    db: Session,
    tenant_id: int,
    query: str,
    top_k: int = 3,
) -> list[dict[str, Any]]:
    """Retrieve the most relevant SOP documents for a tenant using semantic + lexical scoring."""
    docs = db.query(SopDocument).filter(SopDocument.tenant_id == tenant_id).all()
    if not docs:
        return []

    q_vec = embed_text(query)
    q_tokens = set(_tokenize(query))

    scored: list[tuple[float, SopDocument]] = []
    for doc in docs:
        doc_vec = doc.embedding_json or embed_text(f"{doc.title} {doc.category} {doc.content}")
        sem_score = cosine_similarity(q_vec, doc_vec)

        doc_tokens = set(_tokenize(f"{doc.title} {doc.category} {doc.content}"))
        lexical = (len(q_tokens & doc_tokens) / max(1, len(q_tokens))) if q_tokens else 0.0

        combined = round(min(0.99, 0.65 * sem_score + 0.35 * lexical + 0.12), 4)
        scored.append((combined, doc))

    scored.sort(key=lambda item: item[0], reverse=True)

    results: list[dict[str, Any]] = []
    for score, doc in scored[:top_k]:
        excerpt = doc.content[:240].strip()
        if len(doc.content) > 240:
            excerpt += "..."
        results.append(
            {
                "doc_code": doc.doc_code,
                "title": doc.title,
                "category": doc.category,
                "score": score,
                "excerpt": excerpt,
            }
        )
    return results
