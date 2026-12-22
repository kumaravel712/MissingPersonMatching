import streamlit as st

from components import api, ui

token = ui.setup("Person Records")
try:
    persons = api.list_persons(token)
except Exception as exc:
    ui.show_error(exc)
    st.stop()
if not persons:
    st.info("No records yet.")
    st.stop()
st.dataframe([{k: p[k] for k in ("id", "full_name", "age", "last_known_location", "status", "created_at")} for p in persons],
             use_container_width=True, hide_index=True)
chosen = st.selectbox("Open record", persons, format_func=lambda p: f"#{p['id']} · {p['full_name']}")
if chosen:
    c1, c2 = st.columns([1, 3])
    try:
        c1.image(ui._photo(token, chosen["id"]), use_container_width=True)
    except Exception:
        c1.caption("Photo unavailable")
    rec = api.get_person(token, chosen["id"])
    c2.json(rec)
    with st.expander("Edit record"):
        with st.form("edit"):
            loc = st.text_input("Last known location", rec["last_known_location"])
            status = st.selectbox("Status", ["active", "closed"], index=0 if rec["status"] == "active" else 1)
            if st.form_submit_button("Save"):
                try:
                    api.update_person(token, rec["id"], {"last_known_location": loc, "status": status})
                    st.success("Saved.")
                except Exception as exc:
                    ui.show_error(exc)
    if ui.is_admin():
        with st.expander("Delete record (admin)"):
            if st.checkbox("I understand this permanently deletes the record, photo and face data.") and st.button("Delete"):
                try:
                    api.delete_person(token, rec["id"])
                    st.success("Deleted.")
                    st.rerun()
                except Exception as exc:
                    ui.show_error(exc)
