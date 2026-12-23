"""Angemeldete Sitzung einer Person für den öffentlichen Dienst (``server/dienst``).

Im bisherigen Betrieb hat jede API genau eine Anmeldung, die aus den Umgebungsvariablen kommt. Der öffentliche Dienst
meldet stattdessen jede Person selbst am Fremdsystem an und führt sie danach über ein Sitzungstoken. Dieses Modul ist
die Naht dazwischen: Der Dienst setzt die Sitzung für die laufende Anfrage (``mit``), die APIs fragen sie ab
(``aktuell``) und verwenden dann deren Zugang, Rechte und Client.

Regeln:

- Ohne Sitzung verhält sich jede API wie bisher.
- Mit Sitzung gelten **nur** deren Angaben. Zugangsdaten und Schalter aus der Umgebung des Servers zählen nicht, damit
  niemand mit einer fremden Sitzung an Zugänge des Servers kommt.
- Alles lebt nur im Arbeitsspeicher. ``repr`` zeigt keine Werte, damit nichts ins Protokoll gerät.

Nur Standardbibliothek.
"""
from __future__ import annotations

import contextvars
import threading
import time
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from typing import Any

# Rechte einer Sitzung → Schalter der APIs. Lesen ist immer erlaubt, alles andere wählt die Person bei der Anmeldung.
RECHTE: dict[str, tuple[str, ...]] = {
    "dokumente": ("DOKUMENTE",),
    "schreiben": ("SCHREIBEN",),
    "loeschen": ("LOESCHEN",),
    "versand": ("VERSAND",),
    "schuetzenswert": ("SCHUETZENSWERT", "GESUNDHEIT", "SENSIBEL_ZEIGEN", "ZEUGNISSE", "PERSONALDOSSIER"),
}
_SCHALTER = {schalter: recht for recht, namen in RECHTE.items() for schalter in namen}


class Sitzung:
    """Zugang, Rechte und Client einer Person bei genau einem Connector."""

    def __init__(self, connector: str, art: str, werte: Mapping[str, str], rechte: Iterable[str] = (),
                 modus: str = "normal", status: str = "neu"):
        unbekannt = set(rechte) - set(RECHTE)
        if unbekannt:
            raise ValueError(f"unbekannte Rechte: {', '.join(sorted(unbekannt))}")
        self.connector = connector
        self.art = art
        self.rechte = frozenset(rechte)
        self.modus = modus
        self.status = status
        self.erstellt = self.zuletzt = time.time()
        self._werte = {k.upper(): str(v) for k, v in werte.items() if v not in (None, "")}
        self._objekte: dict[str, Any] = {}
        self._lock = threading.RLock()

    def __repr__(self) -> str:
        return f"<Sitzung {self.connector} {self.status}>"

    def wert(self, name: str, standard: str = "") -> str:
        """Einstellung ``<PRÄFIX>NAME`` dieser Sitzung; Schalter kommen aus den Rechten."""
        name = name.upper()
        if name in _SCHALTER:
            return "1" if _SCHALTER[name] in self.rechte else "0"
        if name == "API_KEY":
            return "sitzung"  # die Sitzung ist geprüft; ein API-Key des Servers spielt keine Rolle
        return self._werte.get(name, standard)

    def objekt(self, name: str, erzeugen: Callable[[], Any]) -> Any:
        """Objekt dieser Sitzung (Client, Zwischenspeicher); entsteht beim ersten Zugriff."""
        with self._lock:
            if name not in self._objekte:
                self._objekte[name] = erzeugen()
            return self._objekte[name]

    def setzen(self, name: str, objekt: Any) -> None:
        with self._lock:
            self._objekte[name] = objekt

    def werte_setzen(self, **werte: str) -> None:
        """Angaben ergänzen, die erst bei der Anmeldung entstehen (z. B. Zugriffstoken)."""
        self._werte.update({k.upper(): v for k, v in werte.items()})

    def zugang_vergessen(self, *namen: str) -> None:
        """Angaben löschen, die nach der Anmeldung nicht mehr gebraucht werden (Benutzername, Passwort)."""
        for n in namen:
            self._werte.pop(n.upper(), None)

    def schliessen(self) -> None:
        """Clients schliessen und alle Angaben verwerfen."""
        with self._lock:
            objekte, self._objekte = list(self._objekte.values()), {}
            self._werte = {}
            self.status = "beendet"
        for o in objekte:
            schliessen = getattr(o, "close", None)
            if callable(schliessen):
                try:
                    schliessen()
                except Exception:  # Aufräumen darf nie stören
                    pass


_AKTUELL: contextvars.ContextVar[Sitzung | None] = contextvars.ContextVar("eduksx_sitzung", default=None)


def aktuell(connector: str | None = None) -> Sitzung | None:
    """Sitzung der laufenden Anfrage. Mit ``connector`` nur, wenn sie zu dieser API gehört; eine Sitzung eines anderen
    Connectors ist ein Programmfehler und bricht ab, statt auf die Zugänge des Servers auszuweichen."""
    s = _AKTUELL.get()
    if s is not None and connector is not None and s.connector != connector:
        raise RuntimeError(f"Sitzung gehört zu {s.connector}, nicht zu {connector}")
    return s


@contextmanager
def mit(sitzung: Sitzung) -> Iterator[Sitzung]:
    """Setzt die Sitzung für diesen Ablauf (auch für Arbeits-Threads, die daraus entstehen)."""
    marke = _AKTUELL.set(sitzung)
    try:
        yield sitzung
    finally:
        _AKTUELL.reset(marke)


def schalter(connector: str, name: str, vorgabe: bool) -> bool:
    """Schalter einer API: mit Sitzung aus deren Rechten, sonst die Vorgabe aus der Umgebung."""
    s = aktuell(connector)
    return vorgabe if s is None else s.wert(name) == "1"
