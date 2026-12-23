from datetime import date, datetime
import streamlit as st
from devices import Device
<<<<<<< HEAD


def run():
=======
from maintenance import MaintenancePlan, MaintenanceService


def _sync_plan_on_rename(old_name: str, new_name: str) -> None:
    """Move an existing MaintenancePlan to new_name while keeping overrides."""
    if old_name == new_name:
        return

    old_plan = MaintenancePlan.find_by_attribute("device_id", old_name)
    if old_plan is None:
        return

    existing_new_plan = MaintenancePlan.find_by_attribute("device_id", new_name)
    if existing_new_plan is None:
        migrated_plan = MaintenancePlan(
            device_id=new_name,
            first_maintenance=old_plan.first_maintenance,
            interval_days=old_plan.interval_days,
            cost_per_maintenance=old_plan.cost_per_maintenance,
            end_of_life=old_plan.end_of_life,
            next_maintenance_override=old_plan.next_maintenance_override,
        )
        MaintenanceService.upsert_plan(migrated_plan)

    old_plan.delete()


def run() -> None:
>>>>>>> 7502a71 (Restlicher Teil der Case Study II)
    st.header("Geräteverwaltung")

    raw_users = st.session_state.get("users", [])
    user_ids = [getattr(u, "id", u) for u in raw_users] or ["default.user@mci.edu"]
<<<<<<< HEAD
    devices = st.session_state.setdefault("devices", [])
=======

    devices = Device.find_all()
    st.session_state["devices"] = devices
>>>>>>> 7502a71 (Restlicher Teil der Case Study II)

    meta = st.session_state.setdefault("device_meta", {})
    now = datetime.now()

    for idx, d in enumerate(devices):
        if d.device_name not in meta:
<<<<<<< HEAD
=======
            plan = MaintenancePlan.find_by_attribute("device_id", d.device_name)
            first_maint = plan.first_maintenance if plan else date.today()
            next_maint = (
                MaintenanceService.next_maintenance(
                    first=plan.first_maintenance,
                    interval_days=plan.interval_days,
                    ref=date.today(),
                    override=plan.next_maintenance_override,
                    end_of_life=plan.end_of_life,
                )
                or date.today()
                if plan
                else date.today()
            )
>>>>>>> 7502a71 (Restlicher Teil der Case Study II)
            meta[d.device_name] = {
                "id": 1001 + idx,
                "creation_date": now,
                "last_update": now,
<<<<<<< HEAD
                "end_of_life": date(2028, 12, 31),
                "first_maintenance": date.today(),
                "next_maintenance": date.today(),
                "maintenance_interval": 90,
                "maintenance_cost": 0.0,
=======
                "end_of_life": plan.end_of_life if plan and plan.end_of_life else date(2028, 12, 31),
                "first_maintenance": first_maint,
                "next_maintenance": next_maint,
                "maintenance_interval": plan.interval_days if plan else 90,
                "maintenance_cost": plan.cost_per_maintenance if plan else 0.0,
>>>>>>> 7502a71 (Restlicher Teil der Case Study II)
            }

    st.subheader("Alle Geräte")
    if devices:
        rows = []
        for d in devices:
            m = meta[d.device_name]
            rows.append(
                {
                    "ID": m["id"],
                    "Name": d.device_name,
                    "Verantwortlicher": d.managed_by_user_id,
                    "End of Life": m["end_of_life"],
                    "Erste Wartung": m["first_maintenance"],
                    "Nächste Wartung": m["next_maintenance"],
                    "Intervall (Tage)": m["maintenance_interval"],
                    "Kosten (€)": m["maintenance_cost"],
                    "Erstellt am": m["creation_date"].strftime("%Y-%m-%d %H:%M"),
                    "Letzte Änderung": m["last_update"].strftime("%Y-%m-%d %H:%M"),
                    "Aktiv": d.is_active,
                }
            )

        event = st.dataframe(
            rows,
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
        )
        selected_rows = event.selection.rows
        selected_device = devices[selected_rows[0]] if selected_rows else devices[0]
    else:
        st.info("Noch keine Geräte vorhanden.")
        selected_device = None

    st.divider()

    col_edit, col_create = st.columns(2)

    with col_edit:
        st.subheader("Gerät ändern")
        if selected_device:
            old_name = selected_device.device_name
            m = meta[old_name]

            with st.form("edit_device_form"):
                dev_id = st.number_input("ID (Inventarnummer)", min_value=1, step=1, value=int(m["id"]))
                name = st.text_input("Name", value=old_name)
                resp = st.selectbox(
                    "Verantwortlicher",
                    options=user_ids,
                    index=user_ids.index(selected_device.managed_by_user_id)
                    if selected_device.managed_by_user_id in user_ids
                    else 0,
                )
                eol = st.date_input("End of Life", value=m["end_of_life"])
                first_maint = st.date_input("Erste Wartung", value=m["first_maintenance"])
                next_maint = st.date_input("Nächste Wartung", value=m["next_maintenance"])
                interval = st.number_input(
                    "Wartungsintervall (Tage)", min_value=1, step=1, value=int(m["maintenance_interval"])
                )
                cost = st.number_input(
                    "Wartungskosten (€)", min_value=0.0, step=10.0, value=float(m["maintenance_cost"])
                )
                active = st.checkbox("Aktiv", value=selected_device.is_active)

                if st.form_submit_button("Speichern"):
                    clean_name = name.strip() or old_name
                    selected_device.device_name = clean_name
                    selected_device.set_managed_by_user_id(resp)
                    selected_device.is_active = active
<<<<<<< HEAD
=======
                    selected_device.store_data()

                    try:
                        _sync_plan_on_rename(old_name, clean_name)
                        updated_plan = MaintenanceService.update_plan(
                            device_id=clean_name,
                            first_maintenance=first_maint,
                            interval_days=int(interval),
                            cost_per_maintenance=float(cost),
                            end_of_life=eol,
                        )
                    except ValueError as exc:
                        st.error(str(exc))
                        return

                    recalculated_next = (
                        MaintenanceService.next_maintenance(
                            first=updated_plan.first_maintenance,
                            interval_days=updated_plan.interval_days,
                            ref=date.today(),
                            override=updated_plan.next_maintenance_override,
                            end_of_life=updated_plan.end_of_life,
                        )
                        or updated_plan.first_maintenance
                    )
>>>>>>> 7502a71 (Restlicher Teil der Case Study II)

                    meta.pop(old_name, None)
                    meta[clean_name] = {
                        "id": int(dev_id),
                        "creation_date": m["creation_date"],
                        "last_update": datetime.now(),
                        "end_of_life": eol,
                        "first_maintenance": first_maint,
<<<<<<< HEAD
                        "next_maintenance": next_maint,
=======
                        "next_maintenance": recalculated_next,
>>>>>>> 7502a71 (Restlicher Teil der Case Study II)
                        "maintenance_interval": int(interval),
                        "maintenance_cost": float(cost),
                    }
                    st.rerun()

    with col_create:
        st.subheader("Neues Gerät anlegen")
        with st.form("create_device_form", clear_on_submit=True):
            new_id = st.number_input("ID (Inventarnummer)", min_value=1, step=1, value=1010)
            new_name = st.text_input("Name", placeholder="z. B. 3D-Drucker")
            new_resp = st.selectbox("Verantwortlicher", options=user_ids)
            new_eol = st.date_input("End of Life", value=date(2028, 12, 31))
            new_first_maint = st.date_input("Erste Wartung", value=date.today())
            new_next_maint = st.date_input("Nächste Wartung", value=date.today())
            new_interval = st.number_input("Wartungsintervall (Tage)", min_value=1, step=1, value=90)
            new_cost = st.number_input("Wartungskosten (€)", min_value=0.0, step=10.0, value=0.0)

            if st.form_submit_button("Anlegen"):
<<<<<<< HEAD
                if new_name.strip():
                    clean_name = new_name.strip()
                    now_dt = datetime.now()
                    devices.append(Device(clean_name, new_resp))
                    meta[clean_name] = {
                        "id": int(new_id),
                        "creation_date": now_dt,
                        "last_update": now_dt,
                        "end_of_life": new_eol,
                        "first_maintenance": new_first_maint,
                        "next_maintenance": new_next_maint,
                        "maintenance_interval": int(new_interval),
                        "maintenance_cost": float(new_cost),
                    }
                    st.rerun()
                else:
                    st.error("Bitte einen Gerätenamen eingeben.")
=======
                clean_name = new_name.strip()
                if not clean_name:
                    st.error("Bitte einen Gerätenamen eingeben.")
                    return

                try:
                    new_device = Device(clean_name, new_resp)
                    new_device.store_data()
                    MaintenanceService.ensure_plan_for_device(
                        device_id=clean_name,
                        first_maintenance=new_first_maint,
                        interval_days=int(new_interval),
                        cost_per_maintenance=float(new_cost),
                        end_of_life=new_eol,
                    )
                except ValueError as exc:
                    st.error(str(exc))
                    return

                now_dt = datetime.now()
                meta[clean_name] = {
                    "id": int(new_id),
                    "creation_date": now_dt,
                    "last_update": now_dt,
                    "end_of_life": new_eol,
                    "first_maintenance": new_first_maint,
                    "next_maintenance": new_next_maint,
                    "maintenance_interval": int(new_interval),
                    "maintenance_cost": float(new_cost),
                }
                st.rerun()
>>>>>>> 7502a71 (Restlicher Teil der Case Study II)
