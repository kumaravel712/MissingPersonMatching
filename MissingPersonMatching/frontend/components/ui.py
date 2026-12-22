"""Shared Streamlit helpers: login guard, sidebar, result rendering."""
import streamlit as st

from components import api

DISCLAIMER = ("Similarity scores are NOT proof of identity and are NOT probabilities. "
              "Every candidate must be verified by an authorized human reviewer.")

STATUS_LABEL = {"pending": "🕒 Pending review", "verified": "✅ Verified by reviewer",
                "rejected": "❌ Rejected", "needs_review": "🔎 Needs further review"}


def setup(title: str, admin_only: bool = False):
    """Call at the top of every page. Stops the page if the user is not allowed."""
    st.set_page_config(page_title=f"{title} · Missing Person Matching", page_icon="🔍", layout="wide")
    if "token" not in st.session_state:
        st.warning("Please log in first (open the **app** page from the sidebar).")
        st.stop()
    sidebar()
    if admin_only and st.session_state.get("role") != "admin":
        st.error("Administrator access required.")
        st.stop()
    st.title(title)
    return st.session_state["token"]


def sidebar():
    with st.sidebar:
        st.caption(f"Signed in as **{st.session_state.get('username', '?')}** ({st.session_state.get('role', '?')})")
        if st.button("Log out"):
            st.session_state.clear()
            st.rerun()
        st.caption("Educational prototype. Not for real law-enforcement use.")


def is_admin() -> bool:
    return st.session_state.get("role") == "admin"


def show_error(exc: Exception):
    if isinstance(exc, api.ApiError):
        st.error(str(exc))
    else:
        st.error("Something went wrong. Please try again.")


@st.cache_data(ttl=60, show_spinner=False)
def _photo(token: str, pid: int):
    return api.person_photo(token, pid)


def render_search(token: str, search: dict):
    st.warning(search.get("disclaimer", DISCLAIMER))
    st.caption(f"Search reference **{search['reference']}** · status: {search['status']} · "
               f"review threshold used: {search['threshold_used']}")
    for w in search.get("warnings", []):
        st.info(w)
    if search["status"] == "no_face":
        st.error("No usable face was found in the photo.")
        return
    if not search["matches"]:
        st.info("No registered records to compare against.")
        return
    if not any(m["above_threshold"] for m in search["matches"]):
        st.info("No candidate reached the review threshold. Lower-ranked results are shown for reference only.")
    for m in search["matches"]:
        p = m["person"]
        with st.container(border=True):
            c1, c2, c3 = st.columns([1, 3, 2])
            with c1:
                if p:
                    try:
                        st.image(_photo(token, p["id"]), use_container_width=True)
                    except Exception:
                        st.caption("Photo unavailable")
            with c2:
                st.subheader(f"#{m['rank']} · {p['full_name'] if p else 'Record removed'}")
                if p:
                    st.write(f"Age: {p['age']} · Last known location: {p['last_known_location']}")
                    if p.get("contact_info"):
                        st.write(f"Contact: {p['contact_info']}")
            with c3:
                st.metric("Similarity score (cosine)", f"{m['similarity']:.3f}")
                st.write("Above review threshold ✔" if m["above_threshold"] else "Below review threshold")
                st.write(STATUS_LABEL.get(m["review_status"], m["review_status"]))
