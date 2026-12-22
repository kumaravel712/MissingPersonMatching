import streamlit as st

from components import api, ui

token = ui.setup("Admin Verification Panel", admin_only=True)
st.warning(ui.DISCLAIMER)
tab_review, tab_settings, tab_audit = st.tabs(["Review candidates", "Threshold & retention", "Audit log"])

with tab_review:
    flt = st.selectbox("Filter", ["pending", "needs_review", "verified", "rejected", "all"])
    try:
        matches = api.admin_matches(token, None if flt == "all" else flt)
    except Exception as exc:
        ui.show_error(exc)
        matches = []
    if not matches:
        st.info("Nothing to show.")
    for m in matches:
        p = m["person"]
        with st.container(border=True):
            c1, c2 = st.columns([1, 3])
            if p:
                try:
                    c1.image(ui._photo(token, p["id"]), use_container_width=True)
                except Exception:
                    c1.caption("Photo unavailable")
            c2.write(f"**{p['full_name'] if p else 'Record removed'}** · search {m['search_reference']} · rank {m['rank']} · "
                     f"score {m['similarity']:.3f} · {ui.STATUS_LABEL.get(m['review_status'])}")
            if p:
                c2.write(f"Age {p['age']} · {p['last_known_location']} · Contact: {p.get('contact_info')}")
            note = c2.text_input("Reviewer note", value=m.get("review_note") or "", key=f"note{m['id']}")
            b1, b2, b3 = c2.columns(3)
            for col, (label, status) in zip((b1, b2, b3), (("Mark verified", "verified"), ("Reject", "rejected"), ("Needs review", "needs_review"))):
                if col.button(label, key=f"{status}{m['id']}"):
                    try:
                        api.review_match(token, m["id"], status, note or None)
                        st.rerun()
                    except Exception as exc:
                        ui.show_error(exc)

with tab_settings:
    try:
        cfg = api.get_settings(token)
        thr = st.slider("Review threshold (cosine similarity)", 0.0, 1.0, float(cfg["review_threshold"]), 0.01)
        st.caption("Candidates at or above the threshold are highlighted. This is a review aid, not an identity decision.")
        if st.button("Save threshold"):
            api.set_threshold(token, thr)
            st.success("Saved.")
        st.divider()
        days = st.number_input("Delete search history older than (days)", 0, 3650, int(cfg["search_retention_days"]))
        if st.button("Purge old searches"):
            st.success(f"Deleted {api.purge(token, int(days))['deleted_searches']} search(es).")
    except Exception as exc:
        ui.show_error(exc)

with tab_audit:
    try:
        st.dataframe(api.audit_logs(token), use_container_width=True, hide_index=True)
    except Exception as exc:
        ui.show_error(exc)
