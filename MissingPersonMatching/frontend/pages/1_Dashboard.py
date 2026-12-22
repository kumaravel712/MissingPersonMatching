import streamlit as st

from components import api, ui

token = ui.setup("Dashboard")
try:
    persons = api.list_persons(token)
    searches = api.list_searches(token)
    c1, c2, c3 = st.columns(3)
    c1.metric("Registered records", len(persons))
    c2.metric("Searches", len(searches))
    if ui.is_admin():
        pending = [m for m in api.admin_matches(token, "pending")]
        c3.metric("Candidates awaiting review", len(pending))
    st.warning(ui.DISCLAIMER)
    st.subheader("Recent searches")
    if searches:
        st.dataframe(searches[:10], use_container_width=True, hide_index=True)
    else:
        st.info("No searches yet.")
except Exception as exc:
    ui.show_error(exc)
