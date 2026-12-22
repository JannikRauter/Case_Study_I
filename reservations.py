from collections import deque
from datetime import datetime
from typing import Any, Optional
import uuid
from tinydb import Query
from database import DatabaseConnector
from devices import Device
from serializable import Serializable
from users import User


class Reservation(Serializable):
    """Represents a time-bounded reservation of a device by a user."""

    table_name = "reservations"

    def __init__(
        self,
        device_id: str,
        user_id: str,
        start_date: datetime,
        end_date: datetime,
        id: Optional[str] = None,
    ) -> None:
        if not device_id or not str(device_id).strip():
            raise ValueError("Geräte-ID darf nicht leer sein.")
        if not user_id or not str(user_id).strip():
            raise ValueError("Nutzer-ID darf nicht leer sein.")
        if end_date <= start_date:
            raise ValueError("Das Enddatum muss nach dem Startdatum liegen.")

        super().__init__(id=id or str(uuid.uuid4()))
        self.device_id = str(device_id).strip()
        self.user_id = str(user_id).strip().lower()
        self.start_date = start_date
        self.end_date = end_date

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "device_id": self.device_id,
            "user_id": self.user_id,
            "start_date": self.start_date,
            "end_date": self.end_date,
        }

    @classmethod
    def instantiate_from_dict(cls, data: dict[str, Any]) -> "Reservation":
        return cls(
            id=data["id"],
            device_id=data["device_id"],
            user_id=data["user_id"],
            start_date=data["start_date"],
            end_date=data["end_date"],
        )

    def __str__(self) -> str:
        return (
            f"Reservation {self.id}: {self.device_id} by {self.user_id} "
            f"({self.start_date} -> {self.end_date})"
        )


class DeviceWaitlist(Serializable):
    """FIFO waiting queue for a device, stored as a list in TinyDB."""

    table_name = "waitlists"

    def __init__(self, device_id: str, queue: Optional[list[str]] = None) -> None:
        super().__init__(id=device_id)
        self.device_id = device_id
        self._queue: deque[str] = deque(queue or [])

    @property
    def queue(self) -> list[str]:
        return list(self._queue)

    def enqueue(self, user_id: str) -> None:
        clean_uid = user_id.strip().lower()
        if clean_uid not in self._queue:
            self._queue.append(clean_uid)

    def pop_next(self) -> Optional[str]:
        if not self._queue:
            return None
        return self._queue.popleft()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "device_id": self.device_id,
            "queue": list(self._queue),
        }

    @classmethod
    def instantiate_from_dict(cls, data: dict[str, Any]) -> "DeviceWaitlist":
        return cls(
            device_id=data["device_id"],
            queue=data.get("queue", []),
        )


class ReservationService:
    """Business logic for reservations, overlap checks, and FIFO waitlists."""

    @staticmethod
    def _user_exists(user_id: str) -> bool:
        return User.find_by_attribute("id", user_id.strip().lower()) is not None

    @staticmethod
    def _device_exists(device_id: str) -> bool:
        devices_table = DatabaseConnector().get_table("devices")
        record = Query()
        if devices_table.search(
            (record.id == device_id) | (record.device_name == device_id)
        ):
            return True
        # Fallback while devices.py may still use its own connector
        return Device.find_by_attribute("device_name", device_id) is not None

    @classmethod
    def check_conflict(
        cls,
        device_id: str,
        start_date: datetime,
        end_date: datetime,
    ) -> bool:
        """Return True if [start_date, end_date) overlaps any existing reservation for device_id."""
        if end_date <= start_date:
            raise ValueError("Das Enddatum muss nach dem Startdatum liegen.")

        existing = Reservation.find_all_by_attribute("device_id", device_id)
        for res in existing:
            if start_date < res.end_date and res.start_date < end_date:
                return True
        return False

    @classmethod
    def create_reservation(
        cls,
        device_id: str,
        user_id: str,
        start_date: datetime,
        end_date: datetime,
    ) -> Reservation:
        """Validate user, device, time range, and conflicts, then store the reservation."""
        if end_date <= start_date:
            raise ValueError("Das Enddatum muss nach dem Startdatum liegen.")

        clean_uid = user_id.strip().lower()
        if not cls._user_exists(clean_uid):
            raise ValueError(f"Nutzer '{clean_uid}' existiert nicht.")
        if not cls._device_exists(device_id):
            raise ValueError(f"Gerät '{device_id}' existiert nicht.")
        if cls.check_conflict(device_id, start_date, end_date):
            raise ValueError(
                f"Gerät '{device_id}' ist in diesem Zeitraum bereits reserviert."
            )

        reservation = Reservation(
            device_id=device_id,
            user_id=clean_uid,
            start_date=start_date,
            end_date=end_date,
        )
        reservation.store_data()
        return reservation

    @classmethod
    def delete_reservation(cls, reservation_id: str) -> bool:
        """Delete a reservation by id."""
        res = Reservation.find_by_attribute("id", reservation_id)
        if res is None:
            return False
        return res.delete()

    @classmethod
    def get_waitlist(cls, device_id: str) -> list[str]:
        """Return the ordered FIFO waitlist (user IDs) for a device."""
        wl = DeviceWaitlist.find_by_attribute("id", device_id)
        return wl.queue if wl else []

    @classmethod
    def enqueue_waitlist(cls, device_id: str, user_id: str) -> list[str]:
        """Append a user to the device waitlist (first-come-first-serve)."""
        clean_uid = user_id.strip().lower()
        if not cls._user_exists(clean_uid):
            raise ValueError(f"Nutzer '{clean_uid}' existiert nicht.")
        if not cls._device_exists(device_id):
            raise ValueError(f"Gerät '{device_id}' existiert nicht.")

        wl = DeviceWaitlist.find_by_attribute("id", device_id)
        if wl is None:
            wl = DeviceWaitlist(device_id=device_id)
        wl.enqueue(clean_uid)
        wl.store_data()
        return wl.queue

    @classmethod
    def pop_waitlist(cls, device_id: str) -> Optional[str]:
        """Pop and return the next user in FIFO order from the device waitlist."""
        wl = DeviceWaitlist.find_by_attribute("id", device_id)
        if wl is None:
            return None
        next_user = wl.pop_next()
        wl.store_data()
        return next_user
