import json
from datetime import date, datetime
from typing import Any
from tinydb.storages import JSONStorage


def _encode_dates(obj: Any) -> Any:
    """Recursively encode datetime and date objects for JSON storage."""
    if isinstance(obj, datetime):
        return {"__type__": "datetime", "value": obj.isoformat()}
    if isinstance(obj, date):
        return {"__type__": "date", "value": obj.isoformat()}
    if isinstance(obj, dict):
        return {k: _encode_dates(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_encode_dates(item) for item in obj]
    return obj


def _decode_dates(obj: Any) -> Any:
    """Recursively decode tagged datetime and date dictionaries back to Python objects."""
    if isinstance(obj, dict):
        obj_type = obj.get("__type__")
        if obj_type == "datetime" and "value" in obj:
            return datetime.fromisoformat(obj["value"])
        if obj_type == "date" and "value" in obj:
            return date.fromisoformat(obj["value"])
        return {k: _decode_dates(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_decode_dates(item) for item in obj]
    return obj


class DateTimeJSONStorage(JSONStorage):
    """TinyDB JSONStorage that preserves Python date and datetime objects."""

    def read(self):
        data = super().read()
        return _decode_dates(data) if data is not None else None

    def write(self, data):
        encoded = _encode_dates(data)
        self._handle.seek(0)
        serialized = json.dumps(encoded, **self.kwargs)
        try:
            self._handle.write(serialized)
        except OSError:
            raise
        self._handle.flush()
        self._handle.truncate()


serializer = DateTimeJSONStorage
