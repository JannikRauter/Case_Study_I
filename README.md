# Case Study II – Hochschul-Geräteverwaltung
Algorithmen und Datenstrukturen I

Streamlit-Anwendung zur Verwaltung von Geräten, Benutzern, Reservierungen, Warteschlangen und Wartungsplänen. Aufbauend auf der Basisstruktur aus Case Study I ist die Datenhaltung nun über **TinyDB** persistiert, während Fachlogik in Service-Klassen (`MaintenanceService`, `ReservationService`) liegt und `main.py` schlank bleibt.

## Setup & Start
```powershell
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\streamlit.exe run main.py
```

## Persistenz & Kernfunktionen

Alle fachlichen Entitäten werden über den Singleton `DatabaseConnector` und die Basisklasse `Serializable` in `database.json` abgelegt:

* `users` (`User`) – Benutzerprofile, Rollen, Aktivstatus und Zeitstempel
* `devices` (`Device`) – Geräte, Verantwortliche (`managed_by_user_id`), Aktivstatus und Seeding über `ensure_seeded()`
* `maintenance_plans` (`MaintenancePlan`) – Wartungsintervall, Kosten, `end_of_life` und `next_maintenance_override`
* `reservations` (`Reservation`) – Buchungen inklusive Konfliktprüfung
* `waitlists` (`DeviceWaitlist`) – FIFO-Warteschlange je Gerät

Beim Anlegen eines Geräts wird über `MaintenanceService.ensure_plan_for_device(...)` ein Wartungsplan angelegt. Beim Bearbeiten greifen `_sync_plan_on_rename(...)` (bei Umbenennung) sowie `MaintenanceService.update_plan(...)` (inkl. Validierung gegen `end_of_life` und aktuellen nächsten Termin, Override-Reset bei geänderter `first_maintenance` und Neuberechnung der nächsten Wartung).

## Architektur & Klassendiagramm

![UML-Klassendiagramm](CS_Klassendiagramm.png)

### Architektur-Entscheidungen & Abwägungen

* **Singleton (`DatabaseConnector`) & `Serializable`:** Zentralisiert Dateipfad, JSON-Serialisierung für Datums-/Zeitwerte und CRUD-Operationen (`store_data`, `find_all`, `find_by_attribute`, `delete`). Für Tests lässt sich die DB über `use_database()` und `reset()` isolieren. *Abwägung:* Globaler Zustand ist nicht thread-safe bei parallelen Zugriffen.
* **Eigene Tabelle für `MaintenancePlan`:** Trennt Wartungsintervalle, Kosten und manuelle Overrides vom `Device`-Modell. *Abwägung:* Zusätzliche Lookups und aktive Synchronisation (`_sync_plan_on_rename`) beim Umbenennen.
* **Lose Kopplung über IDs:** Passt zur dokumentenbasierten JSON-Struktur von TinyDB und vermeidet zirkuläre Referenzen. *Abwägung:* Keine Datenbank-Foreign-Keys; Konsistenz und Validierung müssen in der Service-Schicht geprüft werden.
* **Service-Schicht statt Streamlit-Logik:** Konfliktprüfung, FIFO-Warteschlange, Quartalskosten und Datumsregeln sind unabhängig von Streamlit testbar. *Abwägung:* Mehr Struktur-/Boilerplate-Code als bei direktem UI-Zugriff.

### Bekannte Grenzen

* `Device` nutzt intern eine UUID als `id`, während `MaintenancePlan` aktuell `device_name` als `device_id` referenziert.
* UI-Hilfsdaten (`device_meta`, z. B. Inventarnummer und Anzeige-Timestamps) liegen teilweise noch in `st.session_state` und nicht vollständig in `devices`.
* `ui_reservations.py` besitzt noch einen direkten Tabellen-Fallback über `DatabaseConnector`.

## UI-Mockup Screenshots

### Geräteverwaltung
![UI Mockup Geräteverwaltung](geräte.png)

### Nutzerverwaltung
![UI Mockup Nutzerverwaltung](nutzer.png)

## Tests & Persistenz-Check

```powershell
.\.venv\Scripts\pytest.exe -v
```

```powershell
python -c "import json; d = json.load(open('database.json', encoding='utf-8')); print({k: len(v) for k, v in d.items()})"
```
