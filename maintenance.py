from datetime import date, timedelta
import math
from typing import Any, Optional
from serializable import Serializable


class MaintenancePlan(Serializable):
    """Stores maintenance schedule and cost metadata for a device."""

    table_name = "maintenance_plans"

    def __init__(
        self,
        device_id: str,
        first_maintenance: date,
        interval_days: int,
        cost_per_maintenance: float,
        end_of_life: Optional[date] = None,
        next_maintenance_override: Optional[date] = None,
        id: Optional[str] = None,
    ) -> None:
        if not device_id or not str(device_id).strip():
            raise ValueError("Geräte-ID darf nicht leer sein.")
        if interval_days <= 0:
            raise ValueError("Das Wartungsintervall muss größer als 0 sein.")
        if cost_per_maintenance < 0:
            raise ValueError("Die Wartungskosten dürfen nicht negativ sein.")
        if end_of_life is not None and end_of_life < first_maintenance:
            raise ValueError("End of Life darf nicht vor der ersten Wartung liegen.")

        super().__init__(id=id or f"plan-{device_id}")
        self.device_id = str(device_id).strip()
        self.first_maintenance = first_maintenance
        self.interval_days = int(interval_days)
        self.cost_per_maintenance = float(cost_per_maintenance)
        self.end_of_life = end_of_life
        self.next_maintenance_override = next_maintenance_override

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "device_id": self.device_id,
            "first_maintenance": self.first_maintenance,
            "interval_days": self.interval_days,
            "cost_per_maintenance": self.cost_per_maintenance,
            "end_of_life": self.end_of_life,
            "next_maintenance_override": self.next_maintenance_override,
        }

    @classmethod
    def instantiate_from_dict(cls, data: dict[str, Any]) -> "MaintenancePlan":
        return cls(
            id=data["id"],
            device_id=data["device_id"],
            first_maintenance=data["first_maintenance"],
            interval_days=data["interval_days"],
            cost_per_maintenance=data["cost_per_maintenance"],
            end_of_life=data.get("end_of_life"),
            next_maintenance_override=data.get("next_maintenance_override"),
        )


def quarter_of(d: date) -> tuple[int, int]:
    """Return (year, quarter) for a given date."""
    return (d.year, (d.month - 1) // 3 + 1)


class MaintenanceService:
    """Business logic for maintenance dates and quarterly cost forecasts."""

    @staticmethod
    def next_maintenance(
        first: date,
        interval_days: int,
        ref: date,
        override: Optional[date] = None,
        end_of_life: Optional[date] = None,
    ) -> Optional[date]:
        """Return next maintenance date >= ref in O(1), or None past end_of_life."""
        if interval_days <= 0:
            raise ValueError("Das Wartungsintervall muss größer als 0 sein.")

        anchor = override if override is not None else first
        if ref <= anchor:
            candidate = anchor
        else:
            k = math.ceil((ref - anchor).days / interval_days)
            candidate = anchor + timedelta(days=k * interval_days)

        if end_of_life is not None and candidate > end_of_life:
            return None
        return candidate

    @classmethod
    def upsert_plan(cls, plan: MaintenancePlan) -> MaintenancePlan:
        plan.store_data()
        return plan

    @classmethod
    def set_next_maintenance(cls, device_id: str, new_date: date) -> MaintenancePlan:
        """Admin override: set next maintenance date and recalculate future intervals from it."""
        plan = MaintenancePlan.find_by_attribute("device_id", device_id)
        if plan is None:
            raise ValueError(f"Kein Wartungsplan für Gerät '{device_id}' gefunden.")
        if plan.end_of_life is not None and new_date > plan.end_of_life:
            raise ValueError("Wartungstermin darf nicht nach End of Life liegen.")

        plan.next_maintenance_override = new_date
        plan.store_data()
        return plan

    @classmethod
    def quarterly_costs(
        cls,
        start_date: date,
        end_date: date,
        plans: Optional[list[MaintenancePlan]] = None,
    ) -> dict[tuple[int, int], float]:
        """Aggregate maintenance costs per (year, quarter) within [start_date, end_date]."""
        if end_date < start_date:
            raise ValueError("Das Enddatum darf nicht vor dem Startdatum liegen.")

        active_plans = plans if plans is not None else MaintenancePlan.find_all()
        costs: dict[tuple[int, int], float] = {}

        for plan in active_plans:
            effective_end = (
                min(end_date, plan.end_of_life)
                if plan.end_of_life is not None
                else end_date
            )
            current = cls.next_maintenance(
                first=plan.first_maintenance,
                interval_days=plan.interval_days,
                ref=start_date,
                override=plan.next_maintenance_override,
                end_of_life=effective_end,
            )
            while current is not None and current <= effective_end:
                q = quarter_of(current)
                costs[q] = costs.get(q, 0.0) + plan.cost_per_maintenance
                current = current + timedelta(days=plan.interval_days)

        return dict(sorted(costs.items()))

    @classmethod
    def ensure_plan_for_device(
        cls,
        device_id: str,
        first_maintenance: date,
        interval_days: int,
        cost_per_maintenance: float,
        end_of_life: Optional[date] = None,
    ) -> MaintenancePlan:
        """Create a MaintenancePlan for device_id if none exists yet."""
        existing = MaintenancePlan.find_by_attribute("device_id", device_id)
        if existing is not None:
            return existing

        plan = MaintenancePlan(
            device_id=device_id,
            first_maintenance=first_maintenance,
            interval_days=interval_days,
            cost_per_maintenance=cost_per_maintenance,
            end_of_life=end_of_life,
        )
        return cls.upsert_plan(plan)

    @classmethod
    def update_plan(
        cls,
        device_id: str,
        first_maintenance: date,
        interval_days: int,
        cost_per_maintenance: float,
        end_of_life: Optional[date] = None,
    ) -> MaintenancePlan:
        """Update maintenance plan; reject first_maintenance after current next date."""
        if interval_days <= 0:
            raise ValueError("Das Wartungsintervall muss größer als 0 sein.")
        if cost_per_maintenance < 0:
            raise ValueError("Die Wartungskosten dürfen nicht negativ sein.")
        if end_of_life is not None and end_of_life < first_maintenance:
            raise ValueError("End of Life darf nicht vor der ersten Wartung liegen.")

        plan = MaintenancePlan.find_by_attribute("device_id", device_id)
        if plan is None:
            return cls.ensure_plan_for_device(
                device_id=device_id,
                first_maintenance=first_maintenance,
                interval_days=interval_days,
                cost_per_maintenance=cost_per_maintenance,
                end_of_life=end_of_life,
            )

        current_next = cls.next_maintenance(
            first=plan.first_maintenance,
            interval_days=plan.interval_days,
            ref=date.today(),
            override=plan.next_maintenance_override,
            end_of_life=plan.end_of_life,
        )
        if current_next is not None and first_maintenance > current_next:
            raise ValueError(
                f"Die erste Wartung ({first_maintenance}) darf nicht nach dem "
                f"nächsten Wartungstermin ({current_next}) liegen."
            )

        if plan.first_maintenance != first_maintenance:
            plan.next_maintenance_override = None

        plan.first_maintenance = first_maintenance
        plan.interval_days = int(interval_days)
        plan.cost_per_maintenance = float(cost_per_maintenance)
        plan.end_of_life = end_of_life
        plan.store_data()
        return plan