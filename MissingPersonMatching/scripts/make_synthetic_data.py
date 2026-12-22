"""Create synthetic sample data (no real people, no faces): CSV of fake records + pattern images.

Use it to try the upload-validation and 'no face detected' paths. These images contain no faces,
so real face registration will (correctly) reject them. For real face tests, add CONSENTED photos
(see docs/user_guide.md).
Run: python -m scripts.make_synthetic_data
"""
import csv
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "data" / "sample_synthetic"


def main(n: int = 5):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "records.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["full_name", "age", "last_known_location", "contact_info", "image"])
        for i in range(1, n + 1):
            rng = np.random.RandomState(i)
            arr = (np.kron(rng.rand(8, 8), np.ones((20, 20))) * 255).astype(np.uint8)
            Image.fromarray(np.stack([arr] * 3, -1)).save(OUT / f"synthetic_{i:02d}.png")
            w.writerow([f"Synthetic Person {i:02d}", 20 + i, "Example City", f"synthetic{i}@example.com", f"synthetic_{i:02d}.png"])
    print(f"Wrote {n} synthetic records to {OUT}")


if __name__ == "__main__":
    main()
