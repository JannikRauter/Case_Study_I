import re
from datetime import date
import streamlit as st
from users import User

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _format_dt(dt) -> str:
    return dt.strftime("%d.%m.%Y %H:%M") if dt else "–"


def _format_date(d) -> str:
    return d.strftime("%d.%m.%Y") if d else "Unbefristet"


def _is_valid_email(email: str) -> bool:
    return bool(EMAIL_PATTERN.match(email))


def run():
    st.header("Nutzerverwaltung")
    st.caption("Verwaltung von Geräteverantwortlichen und Reservierern (UI-Mockup)")

    users: list[User] = st.session_state.users

    # KPI-Übersicht
    total_users = len(users)
    active_users = sum(1 for u in users if u.is_active)
    responsible_count = sum(1 for u in users if u.role == "Geräteverantwortlicher")
    reserver_count = sum(1 for u in users if u.role == "Reservierer")

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric("Nutzer gesamt", total_users)
    kpi2.metric("Aktive Nutzer", active_users)
    kpi3.metric("Geräteverantwortliche", responsible_count)
    kpi4.metric("Reservierer", reserver_count)

    st.divider()

    col_create, col_edit = st.columns(2, gap="large")

    # 1. Neuen Nutzer anlegen (Use Case: Nutzer-Verwaltung)
    with col_create:
        st.subheader("Neuen Nutzer anlegen")
        with st.form("form_create_user", clear_on_submit=True):
            user_name = st.text_input(
                "Name *",
                placeholder="z. B. Max Mustermann",
            )
            user_id = st.text_input(
                "E-Mail-Adresse (eindeutige ID) *",
                placeholder="z. B. max.mustermann@mci.edu",
            )
            user_role = st.selectbox(
                "Rolle *",
                options=list(User.VALID_ROLES),
                index=1,
            )

            col_eol_toggle, col_eol_date = st.columns([1, 2])
            with col_eol_toggle:
                has_eol = st.checkbox("Befristet (End of Life)", value=False)
            with col_eol_date:
                eol_date = st.date_input(
                    "Gültig bis (End of Life)",
                    value=date.today(),
                    disabled=not has_eol,
                    format="DD.MM.YYYY",
                )

            is_active = st.checkbox("Nutzer aktiv", value=True)
            submitted = st.form_submit_button("Nutzer anlegen", type="primary", use_container_width=True)

            if submitted:
                clean_name = user_name.strip()
                clean_id = user_id.strip().lower()

                if not clean_name or not clean_id:
                    st.error("Bitte sowohl Name als auch E-Mail-Adresse (ID) angeben.")
                elif not _is_valid_email(clean_id):
                    st.error("Bitte eine gültige E-Mail-Adresse als eindeutige ID eingeben.")
                elif any(u.id.lower() == clean_id for u in users):
                    st.warning(f"Ein Nutzer mit der eindeutigen ID '{clean_id}' existiert bereits.")
                elif has_eol and eol_date < date.today():
                    st.error("Das End-of-Life-Datum darf nicht in der Vergangenheit liegen.")
                else:
                    new_user = User(
                        id=clean_id,
                        name=clean_name,
                        role=user_role,
                        is_active=is_active,
                        end_of_life=eol_date if has_eol else None,
                    )
                    users.append(new_user)
                    st.session_state.last_user_feedback = (
                        f"Nutzer '{new_user.name}' ({new_user.id}) als {new_user.role} angelegt."
                    )
                    st.rerun()

        if st.session_state.get("last_user_feedback"):
            st.success(st.session_state.pop("last_user_feedback"))

    # 2. Bestehenden Nutzer bearbeiten / verwalten
    with col_edit:
        st.subheader("Bestehenden Nutzer bearbeiten")
        if not users:
            st.info("Noch keine Nutzer vorhanden.")
        else:
            user_map = {u.id: u for u in users}
            selected_id = st.selectbox(
                "Nutzer auswählen",
                options=list(user_map.keys()),
                format_func=lambda uid: f"{user_map[uid].name} ({uid})",
                key="mock_select_user",
            )
            selected_user = user_map[selected_id]

            st.caption(
                f"Eindeutige ID: `{selected_user.id}` · "
                f"Erstellt: {_format_dt(selected_user.creation_date)} · "
                f"Letztes Update: {_format_dt(selected_user.last_update)}"
            )

            with st.form(f"form_edit_user_{selected_user.id}"):
                edit_name = st.text_input("Name *", value=selected_user.name)
                edit_role = st.selectbox(
                    "Rolle *",
                    options=list(User.VALID_ROLES),
                    index=list(User.VALID_ROLES).index(selected_user.role)
                    if selected_user.role in User.VALID_ROLES
                    else 0,
                )

                col_edit_toggle, col_edit_date = st.columns([1, 2])
                with col_edit_toggle:
                    edit_has_eol = st.checkbox(
                        "Befristet (End of Life)",
                        value=selected_user.end_of_life is not None,
                    )
                with col_edit_date:
                    edit_eol_date = st.date_input(
                        "Gültig bis (End of Life)",
                        value=selected_user.end_of_life or date.today(),
                        format="DD.MM.YYYY",
                    )

                edit_active = st.checkbox("Nutzer aktiv", value=selected_user.is_active)

                btn_save, btn_delete = st.columns(2)
                saved = btn_save.form_submit_button("Änderungen speichern", type="primary", use_container_width=True)
                deleted = btn_delete.form_submit_button("Nutzer entfernen", use_container_width=True)

                if saved:
                    clean_edit_name = edit_name.strip()
                    if not clean_edit_name:
                        st.error("Der Name darf nicht leer sein.")
                    else:
                        selected_user.update(
                            name=clean_edit_name,
                            role=edit_role,
                            is_active=edit_active,
                            end_of_life=edit_eol_date if edit_has_eol else None,
                            clear_end_of_life=not edit_has_eol,
                        )
                        st.session_state.last_user_edit_feedback = (
                            f"Nutzer '{selected_user.name}' aktualisiert "
                            f"(Update: {_format_dt(selected_user.last_update)})."
                        )
                        st.rerun()

                if deleted:
                    users.remove(selected_user)
                    st.session_state.last_user_edit_feedback = (
                        f"Nutzer '{selected_user.name}' ({selected_user.id}) entfernt."
                    )
                    st.rerun()

        if st.session_state.get("last_user_edit_feedback"):
            st.success(st.session_state.pop("last_user_edit_feedback"))

    st.divider()

    # 3. Nutzer-Übersicht mit Suche & Filter
    st.subheader("Vorhandene Nutzer")
    filter_col1, filter_col2 = st.columns([2, 1])
    with filter_col1:
        search_query = st.text_input(
            "Suche nach Name oder E-Mail (ID)",
            placeholder="Suchbegriff eingeben...",
            key="user_search_query",
        ).strip().lower()
    with filter_col2:
        role_filter = st.selectbox(
            "Nach Rolle filtern",
            options=["Alle"] + list(User.VALID_ROLES),
            key="user_role_filter",
        )

    filtered_users = [
        u
        for u in users
        if (not search_query or search_query in u.name.lower() or search_query in u.id.lower())
        and (role_filter == "Alle" or u.role == role_filter)
    ]

    if filtered_users:
        table_data = [
            {
                "Eindeutige ID (E-Mail)": u.id,
                "Name": u.name,
                "Rolle": u.role,
                "Status": "Aktiv" if u.is_active else "Inaktiv",
                "Erstellt (__creation_date)": _format_dt(u.creation_date),
                "Letztes Update (__last_update)": _format_dt(u.last_update),
                "End of Life": _format_date(u.end_of_life),
            }
            for u in filtered_users
        ]
        st.dataframe(table_data, use_container_width=True, hide_index=True)
    else:
        st.info("Keine passenden Nutzer gefunden.")
