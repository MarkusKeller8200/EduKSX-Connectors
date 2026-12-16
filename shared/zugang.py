"""Gemeinsame Prüfung des API-Keys (``X-API-Key``) für alle APIs und den Connector-Server (#239).

Eine Stelle für den Vergleich, damit er überall gleich abläuft: in konstanter Zeit (``hmac.compare_digest``) und ohne
den Schlüssel je ins Protokoll zu schreiben. Nur Standardbibliothek.

- ``schluessel_stimmt(erwartet, erhalten)`` – Vergleich für eine API. Ist kein Schlüssel gesetzt, ist die API offen;
  das ist nur für die lokale Entwicklung gedacht.
- ``ohne_schluessel(namen)`` – für den Connector-Server: welche APIs haben keinen ``<NAME>_API_KEY``? Der Server bindet
  solche APIs nicht ein (``CONNECTORS_KEY_PFLICHT``, Vorgabe an).
"""
from __future__ import annotations

import hmac
import os
from collections.abc import Iterable, Mapping

KOPFZEILE = "X-API-Key"
FEHLERTEXT = "X-API-Key fehlt oder ist falsch"


def schluessel_stimmt(erwartet: str | None, erhalten: str | None) -> bool:
    """True, wenn kein Schlüssel verlangt ist oder der erhaltene übereinstimmt (Vergleich in konstanter Zeit)."""
    if not erwartet:
        return True
    if not erhalten:
        return False
    return hmac.compare_digest(erwartet.encode("utf-8"), erhalten.encode("utf-8"))


def praefix(name: str) -> str:
    """Präfix der Umgebungsvariablen einer API: ``escola`` → ``ESCOLA_``."""
    return name.upper() + "_"


def schluessel_pflicht(umgebung: Mapping[str, str] | None = None) -> bool:
    """Verlangt der Connector-Server je API einen Schlüssel? Vorgabe ja; ``CONNECTORS_KEY_PFLICHT=0`` schaltet es ab."""
    umgebung = os.environ if umgebung is None else umgebung
    return umgebung.get("CONNECTORS_KEY_PFLICHT", "1").strip() != "0"


def ohne_schluessel(namen: Iterable[str], umgebung: Mapping[str, str] | None = None) -> list[str]:
    """Namen der APIs, deren ``<NAME>_API_KEY`` fehlt oder leer ist."""
    umgebung = os.environ if umgebung is None else umgebung
    return [n for n in namen if not umgebung.get(praefix(n) + "API_KEY", "").strip()]
