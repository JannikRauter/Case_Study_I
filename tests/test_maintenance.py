from datetime import date
import pytest

from database import DatabaseConnector
from maintenance import MaintenancePlan, MaintenanceService


def _clear_maintenance_table() -> None:
    connector = DatabaseConnector()
    if hasattr(connector, "get_table"):
        table = connector.get_table(MaintenancePlan.table_name)
        table.truncate()
        return

    db = getattr(connector, "_db", None) or getattr(connector, "db", None)
    if db is not None:
        db.table(MaintenancePlan.table_name).truncate()


@pytest.fixture(autouse=True)
def _clean_maintenance_plans():
    """Keep maintenance_plans isolated before and after each test."""
    _clear_maintenance_table()
    yield
    _clear_maintenance_table()


def test_next_maintenance_o1_calculation():
    first = date(2026, 1, 10)
    assert MaintenanceService.next_maintenance(first, 30, date(2026, 1, 1)) == date(2026, 1, 10)
    assert MaintenanceService.next_maintenance(first, 30, date(2026, 1, 10)) == date(2026, 1, 10)
    assert MaintenanceService.next_maintenance(first, 30, date(2026, 1, 11)) == date(2026, 2, 9)
    assert MaintenanceService.next_maintenance(first, 30, date(2026, 3, 15)) == date(2026, 4, 10)


def test_next_maintenance_respects_end_of_life():
    result = MaintenanceService.next_maintenance(
        first=date(2026, 1, 10),
        interval_days=60,
        ref=date(2026, 5, 1),
        end_of_life=date(2026, 4, 30),
    )
    assert result is None


def test_invalid_interval_and_plan_validation_raise_value_error():
    with pytest.raises(ValueError):
        MaintenanceService.next_maintenance(date(2026, 1, 10), 0, date(2026, 1, 15))

    with pytest.raises(ValueError):
        MaintenancePlan(
            device_id="dev-1",
            first_maintenance=date(2026, 1, 10),
            interval_days=-5,
            cost_per_maintenance=100.0,
        )


def test_set_next_maintenance_override_and_persistence():
    plan = MaintenancePlan(
        device_id="dev-printer",
        first_maintenance=date(2026, 1, 1),
        interval_days=30,
        cost_per_maintenance=200.0,
    )
    MaintenanceService.upsert_plan(plan)

    updated = MaintenanceService.set_next_maintenance("dev-printer", date(2026, 4, 15))
    assert updated.next_maintenance_override == date(2026, 4, 15)

    reloaded = MaintenancePlan.find_by_attribute("device_id", "dev-printer")
    assert reloaded is not None
    assert reloaded.next_maintenance_override == date(2026, 4, 15)
    assert MaintenanceService.next_maintenance(
        first=reloaded.first_maintenance,
        interval_days=reloaded.interval_days,
        ref=date(2026, 4, 1),
        override=reloaded.next_maintenance_override,
        end_of_life=reloaded.end_of_life,
    ) == date(2026, 4, 15)


def test_quarterly_costs_aggregation_and_end_of_life():
    plan_a = MaintenancePlan(
        device_id="dev-a",
        first_maintenance=date(2027, 1, 15),
        interval_days=90,
        cost_per_maintenance=500.0,
        end_of_life=date(2027, 7, 1),
    )
    plan_b = MaintenancePlan(
        device_id="dev-b",
        first_maintenance=date(2027, 2, 1),
        interval_days=180,
        cost_per_maintenance=300.0,
    )

    costs = MaintenanceService.quarterly_costs(
        start_date=date(2027, 1, 1),
        end_date=date(2027, 12, 31),
        plans=[plan_a, plan_b],
    )

    assert costs[(2027, 1)] == pytest.approx(800.0)
    assert costs[(2027, 2)] == pytest.approx(500.0)
    assert costs[(2027, 3)] == pytest.approx(300.0)
    assert (2027, 4) not in costs
