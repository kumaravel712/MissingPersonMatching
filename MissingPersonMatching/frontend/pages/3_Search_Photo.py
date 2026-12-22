import streamlit as st

from components import api, ui

token = ui.setup("Upload Photograph and Search")
st.warning(ui.DISCLAIMER)
st.caption("The search photo is analysed in memory and is not saved by the server.")
photo = st.file_uploader("Photograph to search (JPEG/PNG, max 5 MB)", type=["jpg", "jpeg", "png"])
if photo:
    st.image(photo.getvalue(), width=240)
if st.button("Search for possible matches", disabled=photo is None):
    try:
        with st.spinner("Analysing..."):
            result = api.search(token, photo.name, photo.getvalue(), photo.type or "image/jpeg")
        st.session_state["last_search"] = result
        st.success("Search complete. Results below (also on the Matching Results page).")
        ui.render_search(token, result)
    except Exception as exc:
        ui.show_error(exc)
