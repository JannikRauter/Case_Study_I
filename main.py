import streamlit as st
import ui_devices
from devices import Device

st.set_page_config(
    page_title="Geräteverwaltung (Mockup)",
    layout="wide",
)

st.title("Hochschul-Geräteverwaltung")
st.caption("UI-Mockup mit temporären Session-Daten (ohne Datenbank-Persistenz)")

if "users" not in st.session_state:
    st.session_state.users = [
        "max.mustermann@mci.edu",
        "anna.muster@mci.edu",
    ]

if "devices" not in st.session_state:
    st.session_state.devices = [
        Device("3D-Drucker", "max.mustermann@mci.edu"),
        Device("Laser-Cutter", "anna.muster@mci.edu"),
    ]

ui_devices.run()