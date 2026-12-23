"""Uhrzeit und Datum der Schweiz, auch ohne Zeitzonendaten im Image."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

NAME = "Europe/Zurich"


def _letzter_sonntag(jahr: int, monat: int) -> datetime:
    t = datetime(jahr, monat, 31, 1, tzinfo=timezone.utc)  # März und Oktober haben 31 Tage; Wechsel um 01:00 UTC
    return t - timedelta(days=(t.weekday() + 1) % 7)


def schweiz(zeitpunkt: datetime | None = None) -> datetime:
    """Zeitpunkt (Vorgabe: jetzt) in Schweizer Zeit; Sommerzeit nach EU-Regel."""
    t = (zeitpunkt or datetime.now(timezone.utc)).astimezone(timezone.utc)
    sommer = _letzter_sonntag(t.year, 3) <= t < _letzter_sonntag(t.year, 10)
    return t.astimezone(timezone(timedelta(hours=2 if sommer else 1)))
