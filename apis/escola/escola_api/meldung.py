"""Fehlermeldungen nach aussen: allgemein, Einzelheiten nur im Protokoll (gemeinsamer Baustein ``shared.vertrag``).

Im Einzel-Image ohne ``shared/`` gilt der Rückfall: Er protokolliert nur die Art der Ausnahme, keinen Text.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[3]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[3]))
try:
    from shared.vertrag import allgemein, einzelheiten  # noqa: E402
except ImportError:  # pragma: no cover – nur im Einzel-Image ohne shared/
    _log = logging.getLogger("escola_api.meldung")

    def einzelheiten(text: object) -> str:
        """Im Einzel-Image nie Text im Protokoll."""
        return ""

    def allgemein(status: int, fehler: BaseException | str, wo: str = "") -> str:
        """Wie ``shared.vertrag.allgemein``, aber ohne Text und ohne ``request_id``."""
        art = type(fehler).__name__ if isinstance(fehler, BaseException) else "Meldung"
        _log.warning("Fehler %s%s %s", status, f" {wo}" if wo else "", art)
        return "Die Anfrage ist fehlgeschlagen. Einzelheiten stehen im Protokoll."


def schritt_fehler(e: BaseException, schritt: str) -> str:
    """Fehlertext für Schritt- und Ergebnislisten: eigene Eingabemeldungen (``ValueError``, ``KeyError``, Konflikt
    mit eigenem Text) bleiben lesbar, alles andere wird allgemein und steht nur im Protokoll."""
    from .client import KonfliktFehler  # spät, damit client.py dieses Modul einbinden kann
    if isinstance(e, KeyError):
        return str(e.args[0]) if e.args else "nicht gefunden"
    if isinstance(e, (ValueError, KonfliktFehler)):
        return str(e)
    return allgemein(409, e, schritt)
