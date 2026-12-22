import streamlit as st

from components import api, ui

token = ui.setup("User Management", admin_only=True)
try:
    users = api.admin_users(token)
    st.dataframe(users, use_container_width=True, hide_index=True)
    u = st.selectbox("User", users, format_func=lambda x: f"#{x['id']} · {x['username']} ({x['role']})")
    role = st.selectbox("Role", ["user", "admin"], index=0 if u["role"] == "user" else 1)
    active = st.checkbox("Account active", value=u["is_active"])
    if st.button("Update user"):
        api.update_user(token, u["id"], {"role": role, "is_active": active})
        st.success("Updated.")
        st.rerun()
except Exception as exc:
    ui.show_error(exc)
