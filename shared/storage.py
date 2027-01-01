import json
from datetime import datetime, timezone
from typing import Any
from shared.config import WEATHER_RECORDS_FILE


def read_records() -> list[dict[str, Any]]:
    if not WEATHER_RECORDS_FILE.exists():
        return []
    try:
        value = json.loads(WEATHER_RECORDS_FILE.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {WEATHER_RECORDS_FILE}: {exc}") from exc
    if not isinstance(value, list):
        raise ValueError("weather_records.json must contain a JSON list")
    return value


def append_weather_record(data: dict[str, Any]) -> list[dict[str, Any]]:
    records = read_records()
    record = dict(data)
    record.setdefault("saved_at", datetime.now(timezone.utc).isoformat())
    records.append(record)
    WEATHER_RECORDS_FILE.write_text(
        json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return records


def write_records(records: list[dict[str, Any]]) -> None:
    WEATHER_RECORDS_FILE.write_text(
        json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8"
    )
