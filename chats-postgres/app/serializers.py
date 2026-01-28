from typing import Any, Dict
import uuid as uuid_lib


def _serialize_value(value: Any) -> Any:
    """Recursively serialize values into JSON-serializable types."""
    # UUID -> str
    if isinstance(value, uuid_lib.UUID):
        return str(value)
    # dict-like -> recursively serialize
    if isinstance(value, dict):
        return {k: _serialize_value(v) for k, v in value.items()}
    # list/tuple/set -> list
    if isinstance(value, (list, tuple, set)):
        return [_serialize_value(v) for v in value]
    # basic types
    return value


def transform_postgres_record(record: Any) -> Dict[str, Any]:
    """
    Convert an asyncpg record to a JSON-serializable dict.
    Handles UUID conversion recursively and ensures all nested data is formatted.
    """
    if record is None:
        return {}

    # Some records may already be dict-like; convert to dict
    try:
        doc = dict(record)
    except Exception:
        # Fallback: if record isn't convertible, return empty
        return {}

    # Recursively serialize all values
    return {k: _serialize_value(v) for k, v in doc.items()}