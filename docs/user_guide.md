# User guide

1. Log in at http://localhost:8501 (admin credentials are the ones in your `.env`).
2. **Register Missing Person**: fill the form, upload a clear front-facing JPEG/PNG, tick the authorization box.
3. **Upload Photograph and Search**: upload a query photo. You get up to 5 ranked candidates.
4. Scores are cosine similarity, **not probabilities**. The default review threshold (0.363) is OpenCV's published value for SFace, and is only a review aid.
5. **Admin Verification Panel**: open candidates, add a note, mark verified / rejected / needs review. This is a human decision recorded in the audit log.
6. **Match History**, **Person Records**, **User Management**, **Threshold & retention** (purge old searches), **Audit log**.

## Using test photos responsibly
Only use synthetic images or photos of people who gave **written consent** for this test. Do not scrape photos and do not use real missing-person data. Keep evaluation photos in a separate folder from the application's records.

## Evaluation (measured, not claimed)
```
eval_data/enrolled/person_a/1.jpg 2.jpg 3.jpg   (1st = enrolled, rest = queries)
eval_data/impostors/*.jpg                        (people NOT enrolled)
python -m scripts.evaluate --data eval_data --threshold 0.363
```
Reports Top-1, Top-5, false-match rate and time per image. Results describe only your test set. Choose the threshold on one set and report on a different one (avoid data leakage).

## Data retention and deletion
Search photos are never stored. Admins can purge search history older than N days and delete a record (which deletes its photo and embeddings).
