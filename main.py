import streamlit as st
import ui_devices
import ui_reservations
import ui_users
<<<<<<< HEAD
from devices import Device
from users import User

st.set_page_config(
    page_title="Hochschul-Geräteverwaltung",
    layout="wide",
)
=======
import ui_maintenance
from devices import Device
from users import User
from maintenance import MaintenanceService
>>>>>>> 7502a71 (Restlicher Teil der Case Study II)

st.title("Hochschul-Geräteverwaltung")
st.caption("Geräte-, Nutzer- und Reservierungsverwaltung (Case Study II)")

<<<<<<< HEAD
=======
st.set_page_config(
    page_title="Hochschul-Geräteverwaltung",
    layout="wide",
)

st.title("Hochschul-Geräteverwaltung")
st.caption("Geräte-, Nutzer- und Reservierungsverwaltung (Case Study II)")

>>>>>>> 7502a71 (Restlicher Teil der Case Study II)
# Seed initial users in TinyDB if empty, and keep session_state.users synced for ui_devices
if not User.find_all():
    User(id="max.mustermann@mci.edu", name="Max Mustermann", role="Geräteverantwortlicher").store_data()
    User(id="anna.muster@mci.edu", name="Anna Muster", role="Geräteverantwortlicher").store_data()

st.session_state.users = User.find_all()

<<<<<<< HEAD
if "devices" not in st.session_state:
    st.session_state.devices = [
        Device("3D-Drucker", "max.mustermann@mci.edu"),
        Device("Laser-Cutter", "anna.muster@mci.edu"),
    ]

tab_devices, tab_users, tab_reservations = st.tabs(
    ["Geräteverwaltung", "Nutzerverwaltung", "Reservierungen"]
=======
st.session_state.devices = Device.ensure_seeded()

tab_devices, tab_users, tab_reservations, tab_maintenance = st.tabs(
    ["Geräteverwaltung", "Nutzerverwaltung", "Reservierungen", "Wartungen"]
>>>>>>> 7502a71 (Restlicher Teil der Case Study II)
)

with tab_devices:
    ui_devices.run()

with tab_users:
    ui_users.run()

with tab_reservations:
    ui_reservations.run()
<<<<<<< HEAD
=======

with tab_maintenance:
    ui_maintenance.run()
>>>>>>> 7502a71 (Restlicher Teil der Case Study II)
