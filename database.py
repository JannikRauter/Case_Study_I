import os
from tinydb import TinyDB
from tinydb.table import Table
from serializer import serializer


class DatabaseConnector:
    """Singleton connector providing a single TinyDB instance for all tables."""

    __instance = None
    _custom_path: str | None = None

    def __new__(cls):
        if cls.__instance is None:
            cls.__instance = super().__new__(cls)
            default_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "database.json"
            )
            path = cls._custom_path or default_path
            cls.__instance.db = TinyDB(path, storage=serializer)
        return cls.__instance

    def get_table(self, table_name: str) -> Table:
        """Return a TinyDB table by name."""
        return self.db.table(table_name)

    @classmethod
    def use_database(cls, path: str) -> None:
        """Point the singleton at a specific database file (useful for tests)."""
        cls.reset()
        cls._custom_path = path

    @classmethod
    def reset(cls) -> None:
        """Close and reset the singleton instance (useful for tests)."""
        if cls.__instance is not None and hasattr(cls.__instance, "db"):
            cls.__instance.db.close()
        cls.__instance = None
        cls._custom_path = None
