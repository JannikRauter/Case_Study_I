import streamlit as st
import ui_devices
import ui_users
from devices import Device
from users import User

st.set_page_config(
    page_title="Geräte- & Nutzerverwaltung (Mockup)",
    layout="wide",
)

st.title("Hochschul-Geräteverwaltung")
st.caption("UI-Mockup mit temporären Session-Daten (ohne Datenbank-Persistenz)")

if "users" not in st.session_state:
    st.session_state.users = [
        User(id="max.mustermann@mci.edu", name="Max Mustermann", role="Geräteverantwortlicher"),
        User(id="anna.muster@mci.edu", name="Anna Muster", role="Geräteverantwortlicher"),
    ]

if "devices" not in st.session_state:
    st.session_state.devices = [
        Device("3D-Drucker", "max.mustermann@mci.edu"),
        Device("Laser-Cutter", "anna.muster@mci.edu"),
    ]

tab_devices, tab_users = st.tabs(["Geräteverwaltung", "Nutzerverwaltung"])

with tab_devices:
    ui_devices.run()

with tab_users:
    ui_users.run()