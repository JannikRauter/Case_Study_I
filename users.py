from datetime import date, datetime
import re
from typing import Any, Optional
from serializable import Serializable

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class User(Serializable):
    """Represents a university user (device responsible person or reserver)."""

    table_name = "users"
    VALID_ROLES = ("Geräteverantwortlicher", "Reservierer")

    def __init__(
        self,
        id: str,
        name: str,
        role: str = "Reservierer",
        is_active: bool = True,
        end_of_life: Optional[date] = None,
        creation_date: Optional[datetime] = None,
        last_update: Optional[datetime] = None,
    ) -> None:
        """Create a new user with unique id (email), name, role, and lifecycle metadata."""
        clean_id = id.strip().lower()
        clean_name = name.strip()
        if not clean_id or not EMAIL_PATTERN.match(clean_id):
            raise ValueError("Bitte eine gültige E-Mail-Adresse als eindeutige ID angeben.")
        if not clean_name:
            raise ValueError("Der Name darf nicht leer sein.")
        if role not in self.VALID_ROLES:
            raise ValueError(f"Ungültige Rolle '{role}'. Erlaubt: {', '.join(self.VALID_ROLES)}.")

        super().__init__(id=clean_id)
        now = datetime.now()
        self.name = clean_name
        self.role = role
        self.is_active = bool(is_active)
        self.end_of_life = end_of_life
        self.__creation_date: datetime = creation_date or now
        self.__last_update: datetime = last_update or now

    @property
    def creation_date(self) -> datetime:
        """Return the creation timestamp."""
        return self.__creation_date

    @property
    def last_update(self) -> datetime:
        """Return the last update timestamp."""
        return self.__last_update

    def update(
        self,
        name: Optional[str] = None,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
        end_of_life: Optional[date] = None,
        clear_end_of_life: bool = False,
    ) -> None:
        """Update mutable user attributes and refresh __last_update."""
        if name is not None:
            clean_name = name.strip()
            if not clean_name:
                raise ValueError("Der Name darf nicht leer sein.")
            self.name = clean_name
        if role is not None:
            if role not in self.VALID_ROLES:
                raise ValueError(f"Ungültige Rolle '{role}'.")
            self.role = role
        if is_active is not None:
            self.is_active = bool(is_active)
        if clear_end_of_life:
            self.end_of_life = None
        elif end_of_life is not None:
            self.end_of_life = end_of_life
        self.__last_update = datetime.now()

    def to_dict(self) -> dict[str, Any]:
        """Serialize all user attributes including lifecycle timestamps."""
        return {
            "id": self.id,
            "name": self.name,
            "role": self.role,
            "is_active": self.is_active,
            "end_of_life": self.end_of_life,
            "creation_date": self.__creation_date,
            "last_update": self.__last_update,
        }

    @classmethod
    def instantiate_from_dict(cls, data: dict[str, Any]) -> "User":
        """Reconstruct a User instance from a stored dictionary."""
        return cls(
            id=data["id"],
            name=data["name"],
            role=data.get("role", "Reservierer"),
            is_active=data.get("is_active", True),
            end_of_life=data.get("end_of_life"),
            creation_date=data.get("creation_date"),
            last_update=data.get("last_update"),
        )

    def __str__(self) -> str:
        return f"User {self.id} - {self.name} ({self.role})"

    def __repr__(self) -> str:
        return self.__str__()
