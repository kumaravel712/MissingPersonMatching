import streamlit as st

from components import ui

token = ui.setup("Matching Results")
result = st.session_state.get("last_search")
if result:
    ui.render_search(token, result)
else:
    st.info("Run a search first, or open an older search from Match History.")
