from datetime import date
import pandas as pd
import streamlit as st
from devices import Device
from maintenance import MaintenancePlan, MaintenanceService


def run() -> None:
    st.header("Wartungsverwaltung")

    st.subheader("Wartungskosten pro Quartal")
    col1, col2 = st.columns(2)
    with col1:
        start_q = st.date_input("Von", value=date(2027, 1, 1), key="maint_start")
    with col2:
        end_q = st.date_input("Bis", value=date(2027, 12, 31), key="maint_end")

    plans = MaintenancePlan.find_all()
    if start_q <= end_q:
        costs = MaintenanceService.quarterly_costs(start_q, end_q, plans=plans)
        if costs:
            rows = [
                {"Jahr": y, "Quartal": f"Q{q}", "Kosten (€)": round(val, 2)}
                for (y, q), val in costs.items()
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True)
        else:
            st.info("Keine Wartungen in diesem Zeitraum geplant.")
    else:
        st.warning("Das Enddatum darf nicht vor dem Startdatum liegen.")

    st.divider()
    st.subheader("Nächsten Wartungstermin anpassen (Admin)")
    if not plans:
        st.info("Noch keine Wartungspläne vorhanden.")
        return

    plan_by_device = {p.device_id: p for p in plans}
    selected_device = st.selectbox(
        "Gerät auswählen",
        options=list(plan_by_device.keys()),
        key="maint_select_device",
    )
    selected_plan = plan_by_device[selected_device]
    next_date = MaintenanceService.next_maintenance(
        first=selected_plan.first_maintenance,
        interval_days=selected_plan.interval_days,
        ref=date.today(),
        override=selected_plan.next_maintenance_override,
        end_of_life=selected_plan.end_of_life,
    )
    st.caption(f"Aktuell berechneter nächster Termin: {next_date or 'nach End of Life'}")

    new_date = st.date_input(
        "Neuer Wartungstermin",
        value=next_date or date.today(),
        key="maint_new_date",
    )
    if st.button("Termin speichern", key="maint_save_date"):
        try:
            MaintenanceService.set_next_maintenance(selected_device, new_date)
            st.success(f"Nächster Wartungstermin für '{selected_device}' wurde auf {new_date} gesetzt.")
        except ValueError as exc:
            st.error(str(exc))
