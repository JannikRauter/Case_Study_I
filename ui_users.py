from datetime import date
from enum import Enum
import streamlit as st
from users import User


class UserView(str, Enum):
    LIST = "LIST"
    CREATE = "CREATE"
    EDIT = "EDIT"


def _format_dt(dt) -> str:
    return dt.strftime("%d.%m.%Y %H:%M") if dt else "–"


def _format_date(d) -> str:
    return d.strftime("%d.%m.%Y") if d else "Unbefristet"


def _render_list(users: list[User]) -> None:
    top_col1, top_col2 = st.columns([3, 1])
    with top_col1:
        st.subheader("Vorhandene Nutzer")
    with top_col2:
        if st.button("Neuen Nutzer anlegen", type="primary", use_container_width=True):
            st.session_state["user_view"] = UserView.CREATE
            st.rerun()

    filter_col1, filter_col2 = st.columns([2, 1])
    with filter_col1:
        search_query = (
            st.text_input(
                "Suche nach Name oder E-Mail (ID)",
                placeholder="Suchbegriff eingeben...",
                key="user_search_query",
            )
            .strip()
            .lower()
        )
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

    if not filtered_users:
        st.info("Keine passenden Nutzer gefunden.")
        return

    table_data = [
        {
            "Eindeutige ID (E-Mail)": u.id,
            "Name": u.name,
            "Rolle": u.role,
            "Status": "Aktiv" if u.is_active else "Inaktiv",
            "Erstellt": _format_dt(u.creation_date),
            "Letztes Update": _format_dt(u.last_update),
            "End of Life": _format_date(u.end_of_life),
        }
        for u in filtered_users
    ]
    st.dataframe(table_data, use_container_width=True, hide_index=True)

    edit_col1, edit_col2 = st.columns([3, 1])
    user_map = {u.id: u for u in filtered_users}
    with edit_col1:
        selected_id = st.selectbox(
            "Nutzer zum Bearbeiten auswählen",
            options=list(user_map.keys()),
            format_func=lambda uid: f"{user_map[uid].name} ({uid})",
            key="user_list_select",
        )
    with edit_col2:
        st.write("")
        st.write("")
        if st.button("Bearbeiten", use_container_width=True):
            st.session_state["selected_user_id"] = selected_id
            st.session_state["user_view"] = UserView.EDIT
            st.rerun()


def _render_create(users: list[User]) -> None:
    st.subheader("Neuen Nutzer anlegen")
    with st.form("form_create_user"):
        user_name = st.text_input("Name *", placeholder="z. B. Max Mustermann")
        user_id = st.text_input(
            "E-Mail-Adresse (eindeutige ID) *",
            placeholder="z. B. max.mustermann@mci.edu",
        )
        user_role = st.selectbox("Rolle *", options=list(User.VALID_ROLES), index=1)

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
        btn_submit, btn_cancel = st.columns(2)
        submitted = btn_submit.form_submit_button("Speichern", type="primary", use_container_width=True)
        cancelled = btn_cancel.form_submit_button("Abbrechen", use_container_width=True)

        if cancelled:
            st.session_state["user_view"] = UserView.LIST
            st.rerun()

        if submitted:
            clean_id = user_id.strip().lower()
            if any(u.id == clean_id for u in users):
                st.warning(f"Ein Nutzer mit der eindeutigen ID '{clean_id}' existiert bereits.")
                return
            if has_eol and eol_date < date.today():
                st.error("Das End-of-Life-Datum darf nicht in der Vergangenheit liegen.")
                return
            try:
                new_user = User(
                    id=clean_id,
                    name=user_name,
                    role=user_role,
                    is_active=is_active,
                    end_of_life=eol_date if has_eol else None,
                )
                new_user.store_data()
                st.session_state["user_feedback"] = (
                    f"Nutzer '{new_user.name}' ({new_user.id}) gespeichert."
                )
                st.session_state["user_view"] = UserView.LIST
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))


def _render_edit() -> None:
    selected_id = st.session_state.get("selected_user_id")
    selected_user = User.find_by_attribute("id", selected_id) if selected_id else None

    if selected_user is None:
        st.warning("Ausgewählter Nutzer wurde nicht gefunden.")
        if st.button("Zurück zur Übersicht"):
            st.session_state["user_view"] = UserView.LIST
            st.rerun()
        return

    st.subheader(f"Nutzer bearbeiten: {selected_user.name}")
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

        btn_save, btn_delete, btn_cancel = st.columns(3)
        saved = btn_save.form_submit_button("Speichern", type="primary", use_container_width=True)
        deleted = btn_delete.form_submit_button("Entfernen", use_container_width=True)
        cancelled = btn_cancel.form_submit_button("Abbrechen", use_container_width=True)

        if cancelled:
            st.session_state["user_view"] = UserView.LIST
            st.rerun()

        if saved:
            try:
                selected_user.update(
                    name=edit_name,
                    role=edit_role,
                    is_active=edit_active,
                    end_of_life=edit_eol_date if edit_has_eol else None,
                    clear_end_of_life=not edit_has_eol,
                )
                selected_user.store_data()
                st.session_state["user_feedback"] = (
                    f"Nutzer '{selected_user.name}' aktualisiert."
                )
                st.session_state["user_view"] = UserView.LIST
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

        if deleted:
            selected_user.delete()
            st.session_state["user_feedback"] = (
                f"Nutzer '{selected_user.name}' ({selected_user.id}) entfernt."
            )
            st.session_state["user_view"] = UserView.LIST
            st.rerun()


def run() -> None:
    st.header("Nutzerverwaltung")
    st.caption("Verwaltung von Geräteverantwortlichen und Reservierern")

    if "user_view" not in st.session_state:
        st.session_state["user_view"] = UserView.LIST

    if st.session_state.get("user_feedback"):
        st.success(st.session_state.pop("user_feedback"))

    users: list[User] = User.find_all()

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric("Nutzer gesamt", len(users))
    kpi2.metric("Aktive Nutzer", sum(1 for u in users if u.is_active))
    kpi3.metric("Geräteverantwortliche", sum(1 for u in users if u.role == "Geräteverantwortlicher"))
    kpi4.metric("Reservierer", sum(1 for u in users if u.role == "Reservierer"))
    st.divider()

    view = st.session_state["user_view"]
    if view == UserView.CREATE:
        _render_create(users)
    elif view == UserView.EDIT:
        _render_edit()
    else:
        _render_list(users)
