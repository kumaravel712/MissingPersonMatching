import streamlit as st

from components import api, ui

token = ui.setup("Register Missing Person")
st.caption("Use only photos you are legally authorized to use. For the demo, use synthetic or consented images.")
with st.form("register_person", clear_on_submit=True):
    name = st.text_input("Full name *", max_chars=120)
    c1, c2 = st.columns(2)
    age = c1.number_input("Age *", min_value=0, max_value=120, value=18)
    gender = c2.selectbox("Gender (optional)", ["", "Female", "Male", "Other"])
    location = st.text_input("Last known location *", max_chars=255)
    seen = st.date_input("Date last seen", value=None)
    contact = st.text_input("Contact information *", max_chars=255)
    desc = st.text_area("Additional description", max_chars=2000)
    photo = st.file_uploader("Photograph (JPEG/PNG, max 5 MB) *", type=["jpg", "jpeg", "png"])
    consent = st.checkbox("I confirm I am authorized to register this record and photograph.")
    submitted = st.form_submit_button("Register")

if submitted:
    if not (name and location and contact and photo):
        st.error("Please fill all required fields (*) and upload a photograph.")
    else:
        fields = {"full_name": name, "age": int(age), "last_known_location": location,
                  "contact_info": contact, "consent_confirmed": str(consent).lower()}
        if gender: fields["gender"] = gender
        if seen: fields["date_last_seen"] = seen.isoformat()
        if desc: fields["description"] = desc
        try:
            with st.spinner("Detecting face and registering..."):
                rec = api.register_person(token, fields, photo.name, photo.getvalue(), photo.type or "image/jpeg")
            st.success(f"Record #{rec['id']} registered.")
        except Exception as exc:
            ui.show_error(exc)
