# Testing report (actual results)

Environment: Linux sandbox, Python 3.12.3, pytest. Docker was NOT available there, so containers were not built or run.

Command: `python -m pytest -q`  ->  **67 passed, 2 skipped**.

Skipped (need things the sandbox could not provide):
- `test_real_models_load`: needs the downloaded YuNet/SFace files (the sandbox could not reach the model host).
- `test_running_docker_services_are_healthy`: needs `RUN_DOCKER_TESTS=1` and a running stack.

Covered: database connection, password hashing, register/login, roles, deactivation, person CRUD and privacy rules, image validation (empty, garbage, wrong format, oversize), no-face, multiple faces, blur/small warnings, cosine similarity, ranking, top-5, no-candidates, configurable threshold, search photo not stored, admin verification, history visibility, audit log, retention purge, Swagger, the frontend API client against the real API, every Streamlit page (logged out, admin, blocked for non-admin), evaluation metric maths, Compose file consistency.

Limitation: AI-dependent tests use a FAKE detector/embedder and synthetic pattern images. They verify application logic, not face-recognition accuracy. No accuracy figure is claimed; measure it with `scripts/evaluate.py` on consented photos.

Also checked by hand: the container start command (`python -m scripts.start_backend`) boots, `/health` is ok, `/docs` loads, login works, and search returns a clear 503 when models are missing.
