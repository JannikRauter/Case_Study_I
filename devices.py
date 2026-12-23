from __future__ import annotations
from typing import Any, Optional
import uuid
from serializable import Serializable
from datetime import date


class Device(Serializable):
    table_name = "devices"

    def __init__(
        self,
        device_name: str,
        managed_by_user_id: str,
        is_active: bool = True,
        id: Optional[str] = None,
    ) -> None:
        super().__init__(id=id or str(uuid.uuid4()))
        self.device_name = device_name
        self.managed_by_user_id = managed_by_user_id
        self.is_active = is_active

    def set_managed_by_user_id(self, user_id: str) -> None:
        self.managed_by_user_id = user_id

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "device_name": self.device_name,
            "managed_by_user_id": self.managed_by_user_id,
            "is_active": self.is_active,
        }

    @classmethod
    def instantiate_from_dict(cls, data: dict[str, Any]) -> Device:
        return cls(
            id=data.get("id") or data["device_name"],
            device_name=data["device_name"],
            managed_by_user_id=data["managed_by_user_id"],
            is_active=data.get("is_active", True),
        )

    def store_data(
        self,
        ensure_maintenance_plan: bool = True,
        first_maintenance: Optional[date] = None,
        interval_days: int = 90,
        cost_per_maintenance: float = 0.0,
        end_of_life: Optional[date] = date(2028, 12, 31),
    ) -> None:
        super().store_data()
        if ensure_maintenance_plan:
            from maintenance import MaintenanceService

            MaintenanceService.ensure_plan_for_device(
                device_id=self.device_name,
                first_maintenance=first_maintenance or date.today(),
                interval_days=interval_days,
                cost_per_maintenance=cost_per_maintenance,
                end_of_life=end_of_life,
            )

    @classmethod
    def ensure_seeded(cls) -> list["Device"]:
        existing = cls.find_all()
        if existing:
            return existing

        from maintenance import MaintenanceService

        seed = [
            cls("3D-Drucker", "max.mustermann@mci.edu"),
            cls("Laser-Cutter", "anna.muster@mci.edu"),
        ]
        for dev in seed:
            dev.store_data()
            MaintenanceService.ensure_plan_for_device(
                device_id=dev.device_name,
                first_maintenance=date.today(),
                interval_days=90,
                cost_per_maintenance=0.0,
                end_of_life=date(2028, 12, 31),
            )
        return cls.find_all()


    def __str__(self) -> str:
            return f"{self.device_name} ({self.id})"
    
    def __repr__(self) -> str:
        return (
            f"Device(id={self.id!r}, device_name={self.device_name!r}, "
            f"managed_by_user_id={self.managed_by_user_id!r}, is_active={self.is_active!r})"
        )