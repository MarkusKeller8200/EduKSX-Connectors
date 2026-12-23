"""Sitzungen des öffentlichen Dienstes, nur im Arbeitsspeicher.

Der Speicher kennt das Token nie im Klartext, nur dessen Prüfwert. Eine Sitzung endet durch Abmelden, nach
``leerlauf`` ohne Anfrage, spätestens nach ``hoechstens``, und mit jedem Neustart des Dienstes.
"""
from __future__ import annotations

import hashlib
import logging
import secrets
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import dataclass

from shared.sitzung import Sitzung, mit

log = logging.getLogger("connectors.dienst")
PRAEFIX = "eks_"  # macht ein versehentlich veröffentlichtes Token erkennbar


class ZuVieleSitzungen(RuntimeError):
    pass


@dataclass
class _Eintrag:
    sitzung: Sitzung
    absender: str
    abmelden: Callable[[Sitzung], None] | None
    halten: Callable[[Sitzung], bool] | None
    offene: int = 0
    gehalten: float = 0.0


def _pruefwert(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8", "replace")).hexdigest()


class Speicher:
    def __init__(self, leerlauf: int = 30 * 60, hoechstens: int = 8 * 3600, wartend: int = 10 * 60,
                 anzahl: int = 2000, je_absender: int = 50, gleichzeitig: int = 6,
                 uhr: Callable[[], float] = time.time):
        self.leerlauf, self.hoechstens, self.wartend = leerlauf, hoechstens, wartend
        self.anzahl, self.je_absender, self.gleichzeitig = anzahl, je_absender, gleichzeitig
        self.uhr = uhr
        self._e: dict[str, _Eintrag] = {}
        self._lock = threading.Lock()
        self._ende = threading.Event()
        self._thread: threading.Thread | None = None

    def __len__(self) -> int:
        return len(self._e)

    def platz(self, absender: str) -> None:
        """Vor der Anmeldung prüfen, damit am Fremdsystem keine Sitzung entsteht, die hier keinen Platz hat."""
        self.aufraeumen()
        with self._lock:
            self._platz(absender)

    def _platz(self, absender: str) -> None:
        if len(self._e) >= self.anzahl or \
                sum(e.absender == absender for e in self._e.values()) >= self.je_absender:
            raise ZuVieleSitzungen("Zu viele offene Sitzungen, bitte zuerst abmelden oder später erneut versuchen")

    def anlegen(self, s: Sitzung, absender: str, abmelden: Callable[[Sitzung], None] | None = None,
                halten: Callable[[Sitzung], bool] | None = None) -> str:
        token = PRAEFIX + secrets.token_urlsafe(32)
        s.erstellt = s.zuletzt = self.uhr()
        with self._lock:
            self._platz(absender)
            self._e[_pruefwert(token)] = _Eintrag(s, absender, abmelden, halten, gehalten=self.uhr())
        return token

    def _abgelaufen(self, s: Sitzung) -> bool:
        jetzt = self.uhr()
        leer = self.leerlauf if s.status == "angemeldet" else self.wartend
        return jetzt - s.zuletzt > leer or jetzt - s.erstellt > self.hoechstens

    def endet(self, s: Sitzung) -> dict[str, int]:
        """Sekunden bis zum Ende: ohne weitere Anfrage und spätestens."""
        jetzt = self.uhr()
        rest = max(0, int(s.erstellt + self.hoechstens - jetzt))
        leer = self.leerlauf if s.status == "angemeldet" else self.wartend
        return {"ohne_anfrage_in": min(rest, max(0, int(s.zuletzt + leer - jetzt))), "spaetestens_in": rest}

    def holen(self, token: str | None) -> Sitzung | None:
        """Sitzung zum Token; verlängert den Leerlauf."""
        if not token or not token.startswith(PRAEFIX) or len(token) > 100:
            return None
        wert = _pruefwert(token)
        with self._lock:
            e = self._e.get(wert)
            if e and not self._abgelaufen(e.sitzung):
                e.sitzung.zuletzt = self.uhr()
                return e.sitzung
        if e:
            self._entfernen(wert)
        return None

    def betreten(self, s: Sitzung) -> bool:
        """Zählt gleichzeitige Anfragen einer Sitzung; ``False`` = Grenze erreicht."""
        with self._lock:
            e = next((e for e in self._e.values() if e.sitzung is s), None)
            if e is None or e.offene >= self.gleichzeitig:
                return False
            e.offene += 1
            return True

    def verlassen(self, s: Sitzung) -> None:
        with self._lock:
            for e in self._e.values():
                if e.sitzung is s:
                    e.offene -= 1
                    s.zuletzt = self.uhr()  # eine lange Anfrage zählt nicht als Leerlauf

    def beenden(self, token: str | None) -> bool:
        return self._entfernen(_pruefwert(token)) if token else False

    def _entfernen(self, wert: str) -> bool:
        with self._lock:
            e = self._e.pop(wert, None)
        if e is None:
            return False
        try:
            if e.abmelden:
                with mit(e.sitzung):
                    e.abmelden(e.sitzung)
        except Exception as f:  # das Fremdsystem darf das Ende hier nicht aufhalten
            log.warning("Abmelden bei %s nicht bestätigt: %s", e.sitzung.connector, type(f).__name__)
        finally:
            e.sitzung.schliessen()
        return True

    def aufraeumen(self) -> int:
        """Abgelaufene Sitzungen beenden, ausser es läuft gerade eine Anfrage."""
        with self._lock:
            weg = [w for w, e in self._e.items() if not e.offene and self._abgelaufen(e.sitzung)]
        return sum(self._entfernen(w) for w in weg)

    def halten(self, abstand: int = 120) -> None:
        """Sitzungen am Fremdsystem wach halten, die dort sonst früher enden (Escola)."""
        with self._lock:
            faellig = [e for e in self._e.values() if e.halten and e.sitzung.status == "angemeldet"
                       and self.uhr() - e.gehalten >= abstand]
        for e in faellig:
            e.gehalten = self.uhr()
            try:
                with mit(e.sitzung):
                    e.halten(e.sitzung)  # type: ignore[misc]
            except Exception as f:
                log.info("Wachhalten bei %s nicht möglich: %s", e.sitzung.connector, type(f).__name__)

    def starten(self, abstand: float = 30.0) -> None:
        if self._thread:
            return
        self._ende.clear()

        def schleife() -> None:
            while not self._ende.wait(abstand):
                try:
                    self.aufraeumen()
                    self.halten()
                except Exception as f:  # der Aufräumer muss weiterlaufen
                    log.error("Aufräumen der Sitzungen: %s", type(f).__name__)

        self._thread = threading.Thread(target=schleife, name="dienst-sitzungen", daemon=True)
        self._thread.start()

    def alle_beenden(self) -> None:
        self._ende.set()
        self._thread = None
        with self._lock:
            werte = list(self._e)
        # Höchstens wenige Sekunden: Der Container wird sonst beim Neustart abgebrochen
        ablauf = ThreadPoolExecutor(max_workers=16)
        wait([ablauf.submit(self._entfernen, w) for w in werte], timeout=6)
        ablauf.shutdown(wait=False, cancel_futures=True)
