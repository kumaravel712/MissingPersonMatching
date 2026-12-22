import streamlit as st

from components import ui

ui.setup("About the Project")
st.markdown("""
**Missing Person Matching** is an **educational prototype** that shows how facial embeddings and
cosine similarity can suggest *possible* candidates among registered records.

**How it works:** photo → validation → face detection (YuNet) → 128-number embedding (SFace) →
cosine similarity against stored embeddings → ranked candidates → **human review**.

**Important limits**
- A similarity score is not a probability and not proof of identity.
- Face matching can be wrong, and error rates differ between groups of people and photo conditions.
- It must not be used with real missing-person data without legal authorization, privacy review,
  a security audit and trained human reviewers.

**Privacy:** search photos are not stored; embeddings are never returned by the API; photos are served only to
logged-in users; admins can purge history and delete records.

**Models:** YuNet (MIT) and SFace (Apache-2.0) from OpenCV Zoo.
""")
st.warning(ui.DISCLAIMER)
