from datetime import date, datetime
from typing import Optional


class User:
    """Represents a university user (device responsible person or reserver)."""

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
        now = datetime.now()
        self.id = id
        self.name = name
        self.role = role if role in self.VALID_ROLES else "Reservierer"
        self.is_active = is_active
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
            self.name = name
        if role is not None and role in self.VALID_ROLES:
            self.role = role
        if is_active is not None:
            self.is_active = is_active
        if clear_end_of_life:
            self.end_of_life = None
        elif end_of_life is not None:
            self.end_of_life = end_of_life
        self.__last_update = datetime.now()

    def store_data(self) -> None:
        """Placeholder for database save (not used in mockup)."""
        pass

    def delete(self) -> None:
        """Placeholder for database delete (not used in mockup)."""
        pass

    def __str__(self) -> str:
        return f"User {self.id} - {self.name} ({self.role})"

    def __repr__(self) -> str:
        return self.__str__()

    @classmethod
    def find_all(cls) -> list:
        """Placeholder for database query (not used in mockup)."""
        return []

    @classmethod
    def find_by_attribute(cls, by_attribute: str, attribute_value: str):
        """Placeholder for database lookup (not used in mockup)."""
        return None
