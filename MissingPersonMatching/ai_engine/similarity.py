"""Cosine similarity and ranking."""
import numpy as np


def to_bytes(vec: np.ndarray) -> bytes:
    return np.asarray(vec, dtype=np.float32).tobytes()


def from_bytes(data: bytes) -> np.ndarray:
    return np.frombuffer(data, dtype=np.float32)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def rank_candidates(query: np.ndarray, gallery: list[tuple[int, np.ndarray]], top_k: int = 5):
    """gallery = [(person_id, vector)]. Returns [(person_id, score)] best first.

    A person with several embeddings is represented by their best score.
    """
    best: dict[int, float] = {}
    for pid, vec in gallery:
        s = cosine_similarity(query, vec)
        if pid not in best or s > best[pid]:
            best[pid] = s
    return sorted(best.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
