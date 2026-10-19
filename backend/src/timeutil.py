"""Utilitas waktu (UTC) untuk cache TTL."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def to_iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def parse_iso(value: object) -> Optional[datetime]:
    """Parse ISO/SQLite timestamp menjadi datetime UTC (timezone-aware)."""
    if value is None:
        return None
    if isinstance(value, datetime):
        moment = value
    else:
        text = str(value).strip()
        if not text:
            return None
        text = text.replace(" ", "T")
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            moment = datetime.fromisoformat(text)
        except ValueError:
            return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment


def expiry_iso(days: int) -> str:
    return to_iso(utc_now() + timedelta(days=days))


def is_expired(value: object, now: Optional[datetime] = None) -> bool:
    moment = parse_iso(value)
    if moment is None:
        return True
    return moment <= (now or utc_now())
