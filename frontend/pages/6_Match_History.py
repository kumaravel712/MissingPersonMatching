import streamlit as st

from components import api, ui

token = ui.setup("Match History")
try:
    searches = api.list_searches(token)
    if not searches:
        st.info("No searches yet.")
        st.stop()
    st.dataframe(searches, use_container_width=True, hide_index=True)
    ref = st.selectbox("Open search", [s["reference"] for s in searches])
    if ref:
        ui.render_search(token, api.get_search(token, ref))
except Exception as exc:
    ui.show_error(exc)
