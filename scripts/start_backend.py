"""Container start-up: try to fetch the AI models (never blocks start), then run the API.

Written in Python (not a .sh file) so Windows line endings can never break it.
"""
import os

import uvicorn

from scripts import download_models

if __name__ == "__main__":
    try:
        download_models.MODEL_DIR.mkdir(parents=True, exist_ok=True)
        allow = os.environ.get("ALLOW_UNVERIFIED_MODELS", "false").lower() == "true"
        for name, info in download_models.MODELS.items():
            download_models.fetch(name, info, allow)
    except Exception as exc:  # the API must still start; search will report "models unavailable"
        print(f"Model download skipped: {exc}")
    uvicorn.run("backend.main:app", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
