from datetime import date, datetime
from database import DatabaseConnector


def test_database_connector_is_singleton():
    assert DatabaseConnector() is DatabaseConnector()


def test_database_connector_preserves_date_and_datetime(tmp_path):
    db_file = tmp_path / "test_db.json"
    DatabaseConnector.use_database(str(db_file))
    try:
        table = DatabaseConnector().get_table("sample")
        now = datetime(2026, 12, 22, 11, 55, 0)
        today = date(2026, 12, 22)
        table.insert({"id": "x", "created": now, "eol": today})

        DatabaseConnector.reset()
        DatabaseConnector.use_database(str(db_file))
        loaded = DatabaseConnector().get_table("sample").all()[0]
        assert isinstance(loaded["created"], datetime)
        assert isinstance(loaded["eol"], date)
        assert not isinstance(loaded["eol"], datetime)
        assert loaded["created"] == now
        assert loaded["eol"] == today
    finally:
        DatabaseConnector.reset()
