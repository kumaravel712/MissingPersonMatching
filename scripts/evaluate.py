"""Evaluation of the matching pipeline on a CONSENTED test set. Reports measured numbers only.

Folder layout (you must supply the images; keep them separate from real records):
  eval_data/enrolled/<person_label>/*.jpg    >=2 images per person; the FIRST (sorted) is enrolled
                                             as the gallery photo, the rest are genuine queries.
  eval_data/impostors/*.jpg                  photos of people who are NOT enrolled (for false matches).

Run:  python -m scripts.evaluate --data eval_data --threshold 0.363
Never tune the threshold on the same images you report results on (data leakage).
"""
import argparse
import time
from pathlib import Path

import numpy as np

from ai_engine.similarity import rank_candidates


def compute_metrics(gallery, genuine_queries, impostor_queries, threshold, top_k=5):
    """gallery: [(label, vec)]; genuine_queries: [(label, vec)]; impostor_queries: [vec]."""
    top1 = top5 = 0
    for label, vec in genuine_queries:
        ranked = [pid for pid, _ in rank_candidates(vec, gallery, top_k)]
        top1 += bool(ranked and ranked[0] == label)
        top5 += label in ranked
    false_matches = 0
    for vec in impostor_queries:
        ranked = rank_candidates(vec, gallery, 1)
        false_matches += bool(ranked and ranked[0][1] >= threshold)
    n_g, n_i = len(genuine_queries), len(impostor_queries)
    return {"genuine_queries": n_g, "impostor_queries": n_i, "threshold": threshold,
            "top1_rate": top1 / n_g if n_g else None, "top5_rate": top5 / n_g if n_g else None,
            "false_match_rate": false_matches / n_i if n_i else None}


def _images(folder: Path):
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})


def main():
    from ai_engine.face_matching import NoFaceError, extract_embedding
    from ai_engine.model_loader import get_detector, get_embedder
    from ai_engine.preprocessing import validate_image
    from backend.config import get_settings

    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--threshold", type=float, default=get_settings().default_review_threshold)
    args = ap.parse_args()
    s, det, emb = get_settings(), get_detector(), get_embedder()
    times, skipped = [], 0

    def embed(path: Path):
        nonlocal skipped
        t0 = time.perf_counter()
        try:
            img = validate_image(path.read_bytes(), s.max_upload_mb * 1024 * 1024)
            vec = extract_embedding(img, det, emb, s.min_face_px, s.blur_threshold).embedding
        except (NoFaceError, ValueError):
            skipped += 1
            return None
        times.append(time.perf_counter() - t0)
        return vec

    gallery, genuine, impostors = [], [], []
    for person_dir in sorted(p for p in (args.data / "enrolled").iterdir() if p.is_dir()):
        imgs = _images(person_dir)
        if len(imgs) < 2:
            continue
        v0 = embed(imgs[0])
        if v0 is None:
            continue
        gallery.append((person_dir.name, v0))
        genuine += [(person_dir.name, v) for v in map(embed, imgs[1:]) if v is not None]
    imp_dir = args.data / "impostors"
    if imp_dir.exists():
        impostors = [v for v in map(embed, _images(imp_dir)) if v is not None]

    result = compute_metrics(gallery, genuine, impostors, args.threshold)
    print(f"Detector: {det.name} | Embedder: {emb.model_id}")
    print(f"Enrolled people: {len(gallery)} | skipped images (no face/invalid): {skipped}")
    for k, v in result.items():
        print(f"{k}: {v:.3f}" if isinstance(v, float) else f"{k}: {v}")
    if times:
        print(f"Mean processing time per image: {1000 * np.mean(times):.1f} ms (CPU)")
    print("NOTE: results apply only to this dataset; they are not real-world identification accuracy.")


if __name__ == "__main__":
    main()
