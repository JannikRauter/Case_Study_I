from datetime import date, datetime, time
from enum import Enum
import streamlit as st
from database import DatabaseConnector
from devices import Device
from reservations import Reservation, ReservationService
from users import User


class ReservationView(str, Enum):
    LIST = "LIST"
    CREATE = "CREATE"


def _load_device_names() -> list[str]:
    """Load device identifiers via DatabaseConnector, with fallback to Device.find_all()."""
    rows = DatabaseConnector().get_table("devices").all()
    names = [r.get("device_name") or r.get("id") for r in rows if r.get("device_name") or r.get("id")]
    if names:
        return sorted(set(names))
    return sorted({d.device_name for d in Device.find_all()})


def _render_list(
    reservations: list[Reservation],
    user_labels: dict[str, str],
    device_names: list[str],
) -> None:
    top1, top2 = st.columns([3, 1])
    with top1:
        st.subheader("Aktuelle Reservierungen")
    with top2:
        if st.button("Neue Reservierung", type="primary", use_container_width=True):
            st.session_state["reservation_view"] = ReservationView.CREATE
            st.rerun()

    if not reservations:
        st.info("Noch keine Reservierungen vorhanden.")
    else:
        table_data = [
            {
                "ID": r.id[:8],
                "Gerät": r.device_id,
                "Nutzer": user_labels.get(r.user_id, r.user_id),
                "Start": r.start_date.strftime("%d.%m.%Y %H:%M"),
                "Ende": r.end_date.strftime("%d.%m.%Y %H:%M"),
            }
            for r in sorted(reservations, key=lambda x: x.start_date)
        ]
        st.dataframe(table_data, use_container_width=True, hide_index=True)

        del_col1, del_col2 = st.columns([3, 1])
        res_map = {
            r.id: f"{r.device_id} | {user_labels.get(r.user_id, r.user_id)} ({r.start_date.strftime('%d.%m %H:%M')} - {r.end_date.strftime('%d.%m %H:%M')})"
            for r in reservations
        }
        with del_col1:
            selected_res_id = st.selectbox(
                "Reservierung auswählen",
                options=list(res_map.keys()),
                format_func=lambda rid: res_map[rid],
                key="reservation_delete_select",
            )
        with del_col2:
            st.write("")
            st.write("")
            if st.button("Reservierung entfernen", use_container_width=True):
                ReservationService.delete_reservation(selected_res_id)
                st.session_state["reservation_feedback"] = "Reservierung entfernt."
                st.rerun()

    st.divider()
    st.subheader("Warteschlange je Gerät (First-Come-First-Serve)")

    if not device_names:
        st.info("Keine Geräte vorhanden.")
        return

    wl_col1, wl_col2 = st.columns(2, gap="large")
    with wl_col1:
        wl_device = st.selectbox("Gerät für Warteschlange", options=device_names, key="wl_device_select")
        waiting = ReservationService.get_waitlist(wl_device)
        if waiting:
            st.table(
                [
                    {"Position": idx + 1, "Nutzer": user_labels.get(uid, uid)}
                    for idx, uid in enumerate(waiting)
                ]
            )
            if st.button("Nächsten Nutzer aufrufen (FIFO)", use_container_width=True):
                next_uid = ReservationService.pop_waitlist(wl_device)
                st.session_state["reservation_feedback"] = (
                    f"Nächster Nutzer für '{wl_device}': {user_labels.get(next_uid, next_uid)}"
                )
                st.rerun()
        else:
            st.info(f"Warteschlange für '{wl_device}' ist leer.")

    with wl_col2:
        if not user_labels:
            st.warning("Bitte zuerst mindestens einen Nutzer anlegen.")
        else:
            with st.form("form_enqueue_waitlist"):
                wl_user = st.selectbox(
                    "Nutzer in Warteschlange eintragen",
                    options=list(user_labels.keys()),
                    format_func=lambda uid: user_labels[uid],
                )
                if st.form_submit_button("Hinten anstellen", use_container_width=True):
                    try:
                        ReservationService.enqueue_waitlist(wl_device, wl_user)
                        st.session_state["reservation_feedback"] = (
                            f"{user_labels[wl_user]} wurde in die Warteschlange für '{wl_device}' eingetragen."
                        )
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))


def _render_create(user_labels: dict[str, str], device_names: list[str]) -> None:
    st.subheader("Neue Reservierung anlegen")

    if not user_labels or not device_names:
        st.warning("Für eine Reservierung müssen mindestens ein Gerät und ein Nutzer existieren.")
        if st.button("Zurück zur Übersicht"):
            st.session_state["reservation_view"] = ReservationView.LIST
            st.rerun()
        return

    with st.form("form_create_reservation"):
        device_id = st.selectbox("Gerät *", options=device_names)
        user_id = st.selectbox(
            "Nutzer *",
            options=list(user_labels.keys()),
            format_func=lambda uid: user_labels[uid],
        )

        col_s1, col_s2 = st.columns(2)
        with col_s1:
            start_d = st.date_input("Startdatum *", value=date.today(), format="DD.MM.YYYY")
        with col_s2:
            start_t = st.time_input("Startzeit *", value=time(9, 0))

        col_e1, col_e2 = st.columns(2)
        with col_e1:
            end_d = st.date_input("Enddatum *", value=date.today(), format="DD.MM.YYYY")
        with col_e2:
            end_t = st.time_input("Endzeit *", value=time(11, 0))

        btn_save, btn_cancel = st.columns(2)
        submitted = btn_save.form_submit_button("Reservierung speichern", type="primary", use_container_width=True)
        cancelled = btn_cancel.form_submit_button("Abbrechen", use_container_width=True)

        if cancelled:
            st.session_state["reservation_view"] = ReservationView.LIST
            st.rerun()

        if submitted:
            start_dt = datetime.combine(start_d, start_t)
            end_dt = datetime.combine(end_d, end_t)
            try:
                ReservationService.create_reservation(
                    device_id=device_id,
                    user_id=user_id,
                    start_date=start_dt,
                    end_date=end_dt,
                )
                st.session_state["reservation_feedback"] = (
                    f"Reservierung für '{device_id}' gespeichert."
                )
                st.session_state["reservation_view"] = ReservationView.LIST
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))


def run() -> None:
    st.header("Reservierungsverwaltung")
    st.caption("Zeitraum-Reservierungen mit Konfliktprüfung und Warteschlange (FIFO)")

    if "reservation_view" not in st.session_state:
        st.session_state["reservation_view"] = ReservationView.LIST

    if st.session_state.get("reservation_feedback"):
        st.success(st.session_state.pop("reservation_feedback"))

    users = User.find_all()
    user_labels = {u.id: f"{u.name} ({u.id})" for u in users}
    device_names = _load_device_names()
    reservations = Reservation.find_all()

    kpi1, kpi2 = st.columns(2)
    kpi1.metric("Aktive Reservierungen", len(reservations))
    kpi2.metric("Verfügbare Geräte", len(device_names))
    st.divider()

    if st.session_state["reservation_view"] == ReservationView.CREATE:
        _render_create(user_labels, device_names)
    else:
        _render_list(reservations, user_labels, device_names)
