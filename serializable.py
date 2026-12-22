from abc import ABC, abstractmethod
from typing import Any, Optional
from tinydb import Query
from tinydb.table import Table
from database import DatabaseConnector


class Serializable(ABC):
    """Abstract base class providing TinyDB CRUD operations via DatabaseConnector."""

    table_name: str = ""

    def __init__(self, id: str) -> None:
        self.id = id

    @classmethod
    def get_table(cls) -> Table:
        """Return the TinyDB table for this model class."""
        if not cls.table_name:
            raise ValueError(f"{cls.__name__} must define 'table_name'.")
        return DatabaseConnector().get_table(cls.table_name)

    def to_dict(self) -> dict[str, Any]:
        """Return a serializable dictionary representation of this instance."""
        return dict(self.__dict__)

    def store_data(self) -> None:
        """Insert or update this record in the database by its id."""
        table = self.get_table()
        record = Query()
        existing = table.search(record.id == self.id)
        data = self.to_dict()
        if existing:
            table.update(data, doc_ids=[existing[0].doc_id])
        else:
            table.insert(data)

    def delete(self) -> bool:
        """Delete this record from the database by its id. Returns True if deleted."""
        table = self.get_table()
        record = Query()
        existing = table.search(record.id == self.id)
        if existing:
            table.remove(doc_ids=[existing[0].doc_id])
            return True
        return False

    @classmethod
    def find_all(cls) -> list["Serializable"]:
        """Return all records from the table as model instances."""
        return [cls.instantiate_from_dict(item) for item in cls.get_table().all()]

    @classmethod
    def find_by_attribute(
        cls, by_attribute: str, attribute_value: Any
    ) -> Optional["Serializable"]:
        """Return the first matching record as a model instance, or None."""
        record = Query()
        result = cls.get_table().search(record[by_attribute] == attribute_value)
        if not result:
            return None
        return cls.instantiate_from_dict(result[0])

    @classmethod
    def find_all_by_attribute(
        cls, by_attribute: str, attribute_value: Any
    ) -> list["Serializable"]:
        """Return all matching records as a list of model instances."""
        record = Query()
        results = cls.get_table().search(record[by_attribute] == attribute_value)
        return [cls.instantiate_from_dict(item) for item in results]

    @classmethod
    @abstractmethod
    def instantiate_from_dict(cls, data: dict[str, Any]) -> "Serializable":
        """Reconstruct a model instance from a stored dictionary."""
        raise NotImplementedError
