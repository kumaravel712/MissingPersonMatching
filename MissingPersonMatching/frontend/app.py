"""Login page (entry point). Run: streamlit run frontend/app.py"""
import streamlit as st

from components import api, ui

st.set_page_config(page_title="Missing Person Matching", page_icon="🔍", layout="wide")
st.title("🔍 Missing Person Matching")
st.caption("AI-assisted facial similarity search with mandatory human verification. Educational prototype.")

if "token" in st.session_state:
    ui.sidebar()
    st.success(f"Welcome, {st.session_state['username']}! Use the sidebar to open a page.")
    st.warning(ui.DISCLAIMER)
    st.stop()

if not api.health():
    st.error("The backend is not reachable yet. Wait a few seconds and refresh.")

login_tab, register_tab = st.tabs(["Log in", "Create account"])
with login_tab:
    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Log in"):
            try:
                data = api.login(username, password)
                profile = api.me(data["access_token"])
                st.session_state.update(token=data["access_token"], role=data["role"], username=profile["username"])
                st.rerun()
            except Exception as exc:
                ui.show_error(exc)

with register_tab:
    st.caption("New accounts are standard users. An administrator can change roles.")
    with st.form("register"):
        r_user = st.text_input("Username (letters, digits, _ . -)")
        r_email = st.text_input("Email")
        r_pass = st.text_input("Password (10+ characters, letters and digits)", type="password")
        if st.form_submit_button("Create account"):
            try:
                api.register_user(r_user, r_email, r_pass)
                st.success("Account created. You can now log in.")
            except Exception as exc:
                ui.show_error(exc)
