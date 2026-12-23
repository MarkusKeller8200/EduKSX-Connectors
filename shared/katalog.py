"""Ganze Schnittstelle eines Fremdsystems durchreichen, geprüft gegen dessen offizielle Beschreibung.

Die Endpunkte in ``endpunkte.json`` haben deutsche Namen und decken den Alltag ab. Grosse Fremdsysteme bieten aber
Hunderte bis Tausende Aufrufe an (Microsoft Graph über 18 000). Diese stehen hier unter ihrem **Originalpfad** bereit::

    GET /api/v1/original?suche=…            Verzeichnis: alle offiziellen Aufrufe mit Titel, Recht, Parametern
    *   /api/v1/original/<Pfad>             Aufruf mit Pfad, Parametern und Inhalt genau wie in der Herstellerdoku

Grundlage ist ``<system>_api/schnittstelle.tsv``, erzeugt mit ``werkzeuge/schnittstellen.py`` aus der offiziellen
Beschreibung. Was dort nicht steht, wird nicht weitergereicht (404). Spalten: Methode, Pfad, Recht, Titel, Inhalt,
Parameter, Felder. Ein Pfad auf einem weiteren Server beginnt mit ``@name`` (Schlüssel in ``Verbindung.hosts``).

Rechte (mit ``+`` verbunden): ``lesen``, ``schreiben``, ``loeschen``, ``dokumente``, ``versand`` (Nachricht an Personen),
``schuetzenswert`` (besondere Personendaten, Schlüssel und Kennwörter), ``gesperrt`` (nie, Grund im Titel).
"""
from __future__ import annotations

import functools
import json
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit

import httpx
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool

WURZEL = "/api/v1/original"
RECHTE = ("lesen", "schreiben", "loeschen", "dokumente", "versand", "schuetzenswert", "gesperrt")
SPALTEN = ("methode", "pfad", "recht", "titel", "inhalt", "parameter", "felder")
METHODEN = ("GET", "POST", "PUT", "PATCH", "DELETE")
# Kopfzeilen, die eine Schnittstelle fachlich braucht; alle anderen (Anmeldung, Cookies …) bleiben hier
KOPFZEILEN = ("accept", "consistencylevel", "content-range", "content-type", "if-match", "if-none-match", "prefer", "range")
_PLATZHALTER = re.compile(r"\{[^{}]+\}")


@dataclass(frozen=True)
class Aufruf:
    """Ein offizieller Aufruf des Fremdsystems."""
    methode: str
    pfad: str
    recht: str
    titel: str = ""
    inhalt: str = ""     # leer = JSON, sonst xml | datei | formular
    parameter: str = ""  # Namen, Pflicht mit *
    felder: str = ""     # Felder des Inhalts, Pflicht mit *

    @property
    def rechte(self) -> frozenset[str]:
        return frozenset(self.recht.split("+"))

    @property
    def host(self) -> str | None:
        return self.pfad[1:].partition("/")[0] if self.pfad.startswith("@") else None

    def beschreibung(self) -> dict[str, Any]:
        d: dict[str, Any] = {"methode": self.methode, "pfad": self.pfad, "aufruf": WURZEL + "/" + self.pfad.lstrip("/"),
                             "titel": self.titel, "rechte": sorted(self.rechte), "inhalt": self.inhalt or "json",
                             "parameter": _namen(self.parameter), "felder": _namen(self.felder)}
        if self.methode == "GET":
            del d["inhalt"], d["felder"]
        return d


def _namen(text: str) -> list[dict[str, Any]]:
    return [{"name": n.rstrip("*"), "pflicht": n.endswith("*")} for n in text.split(",") if n]


@dataclass
class _Knoten:
    fest: dict[str, "_Knoten"] = field(default_factory=dict)
    muster: list[tuple[re.Pattern[str] | None, str, "_Knoten"]] = field(default_factory=list)  # None = ganzer Teil frei
    ende: dict[str, Aufruf] = field(default_factory=dict)


class Schnittstelle:
    """Alle offiziellen Aufrufe eines Fremdsystems und die Suche nach dem passenden zu einem Pfad."""

    def __init__(self, text: str):
        self.kopf: dict[str, str] = {}
        self.aufrufe: list[Aufruf] = []
        self._baum = _Knoten()
        for zeile in text.splitlines():
            if zeile.startswith("#"):
                name, _, wert = zeile[1:].partition(":")
                self.kopf[name.strip().lower()] = wert.strip()
            elif zeile.strip():
                self._aufnehmen(Aufruf(*zeile.split("\t")))

    @classmethod
    def laden(cls, datei: str | Path) -> "Schnittstelle":
        return cls(Path(datei).read_text(encoding="utf-8"))

    def _aufnehmen(self, a: Aufruf) -> None:
        if a.methode not in METHODEN or not a.rechte <= set(RECHTE) or not a.pfad.startswith(("/", "@")):
            raise ValueError(f"ungültige Zeile: {a.methode} {a.pfad} {a.recht}")
        if (a.methode == "DELETE") and not a.rechte & {"loeschen", "gesperrt"}:
            raise ValueError(f"DELETE ohne Recht «loeschen»: {a.pfad}")
        k = self._baum
        for teil in _teile(a.pfad):
            k = self._weiter(k, teil)
        if a.methode in k.ende:
            raise ValueError(f"doppelt: {a.methode} {a.pfad}")
        k.ende[a.methode] = a
        self.aufrufe.append(a)

    @staticmethod
    def _weiter(k: _Knoten, teil: str) -> _Knoten:
        if not _PLATZHALTER.search(teil):
            return k.fest.setdefault(teil.casefold(), _Knoten())
        form = _PLATZHALTER.sub("{}", teil)
        for _, f, n in k.muster:
            if f == form:
                return n
        n = _Knoten()
        ausdruck = None if form == "{}" else re.compile("(.+)".join(re.escape(t) for t in form.split("{}")))
        k.muster.append((ausdruck, form, n))
        k.muster.sort(key=lambda m: (m[0] is None, -len(m[1])))  # das Genauere zuerst
        return n

    def finden(self, methode: str, teile: list[str]) -> tuple[Aufruf | None, bool]:
        """Passender Aufruf und ob es den Pfad mit einer anderen Methode gibt. Feste Teile gehen vor Platzhaltern."""
        bekannt = False
        for ende in self._enden(self._baum, teile, 0):
            bekannt = True
            if methode in ende:
                return ende[methode], True
        return None, bekannt

    def _enden(self, k: _Knoten, teile: list[str], i: int) -> Iterator[dict[str, Aufruf]]:
        if i == len(teile):
            if k.ende:
                yield k.ende
            return
        # ohne Gross-/Kleinschreibung, wie viele Systeme lesen: «SignIns» darf nicht als freier Wert durchgehen
        if (fest := k.fest.get(teile[i].casefold())) is not None:
            yield from self._enden(fest, teile, i + 1)
        for ausdruck, _, n in k.muster:
            if ausdruck is None or ausdruck.fullmatch(teile[i]):
                yield from self._enden(n, teile, i + 1)

    def suchen(self, suche: str = "", methode: str = "", recht: str = "", ab: int = 0, anzahl: int = 100) -> dict[str, Any]:
        worte = suche.casefold().split()
        treffer = [a for a in self.aufrufe
                   if (not methode or a.methode == methode.upper()) and (not recht or recht in a.rechte)
                   and all(w in f"{a.methode} {a.pfad} {a.titel}".casefold() for w in worte)]
        return {"quelle": self.kopf.get("quelle", ""), "stand": self.kopf.get("stand", ""), "gesamt": len(self.aufrufe),
                "treffer": len(treffer), "aufrufe": [a.beschreibung() for a in treffer[ab:ab + anzahl]]}


def _teile(pfad: str) -> list[str]:
    return [t for t in pfad.split("/") if t]


@functools.lru_cache(maxsize=None)
def schnittstelle(datei: Path) -> Schnittstelle:
    """Einmal je Prozess und erst beim ersten Gebrauch gelesen (Microsoft Graph ist gross)."""
    return Schnittstelle.laden(datei)


def _pfad_teile(request: Request) -> list[str]:
    """Teile des Originalpfads, einzeln entschlüsselt, damit ein «%2F» keinen anderen Aufruf ergibt."""
    roh = request.scope.get("raw_path") or quote(request.scope["path"]).encode()
    rest = roh.decode("latin-1").partition("?")[0].partition(WURZEL + "/")[2].rstrip("/")
    teile = [unquote(t) for t in rest.split("/")] if rest else []
    if any(not t or t in (".", "..") or re.search(r"[/\\\x00-\x1f\x7f]", t) for t in teile):
        raise HTTPException(400, "Ungültiger Pfad")
    return teile


# Prüfung(aufruf, Teile des Pfads, inhalt) → weitere nötige Rechte, z. B. für gefährliche Befehle im Inhalt
Pruefung = Callable[[Aufruf, list[str], Any], frozenset[str]]


def einbinden(app: FastAPI, fa: Any, datei: Path, pruefung: Pruefung | None = None,
              umleitung: list[str] | None = None) -> None:
    """Ergänzt eine API aus dem Baukasten (``FremdApi``) um ``/api/v1/original``."""
    from shared.fremd_api import AnmeldungFehlt, FremdFehler, _antwort

    app.openapi_tags = [*(app.openapi_tags or []), {
        "name": "Original", "description": "Alle offiziellen Aufrufe des Herstellers unter ihrem Originalpfad."}]
    app.state.schnittstelle = datei
    system = fa.system

    @app.get(WURZEL, tags=["Original"], summary=f"Verzeichnis aller offiziellen Aufrufe von {system}",
             name="original-verzeichnis", openapi_extra={"x-eduksx": {"id": "original-verzeichnis", "effect": "read"}})
    def verzeichnis(suche: str = Query("", max_length=200, description="Wörter aus Pfad oder Titel"),
                    methode: str = Query("", description="GET, POST, PUT, PATCH oder DELETE"),
                    recht: str = Query("", description="z. B. schreiben oder schuetzenswert"),
                    ab: int = Query(0, ge=0), anzahl: int = Query(100, ge=1, le=1000)) -> dict:
        return schnittstelle(datei).suchen(suche, methode, recht, ab, anzahl)

    async def aufrufen(request: Request, original: str, probelauf: bool = Query(False, description="nur Plan zeigen, nichts senden")):
        teile = _pfad_teile(request)
        a, bekannt = schnittstelle(datei).finden(request.method, teile)
        if a is None:
            if bekannt:
                raise HTTPException(405, f"{system} kennt diesen Pfad nicht mit {request.method}")
            raise HTTPException(404, f"Diesen Aufruf gibt es in der Beschreibung von {system} nicht (Verzeichnis: {WURZEL}?suche=…)")
        roh = await request.body()
        art = request.headers.get("content-type", "").partition(";")[0].strip().lower()
        inhalt = None
        if roh and (art.endswith("json") or not art):
            try:
                inhalt = json.loads(roh)
            except ValueError:
                raise HTTPException(400, "Der Inhalt ist kein gültiges JSON") from None
        rechte = a.rechte | (pruefung(a, teile, inhalt) if pruefung else frozenset())
        if "gesperrt" in rechte:
            raise HTTPException(403, f"Dieser Aufruf ist gesperrt: {a.titel}")
        schreibt = bool(rechte & {"schreiben", "loeschen", "versand"})
        if not (schreibt and probelauf):
            fa.rechte_pruefen(rechte)
        fremd = "/" + "/".join(quote(t, safe="!$&'()*+,;=:@") for t in (teile[1:] if a.host else teile))
        # leere Angaben bleiben: bei manchen Aufrufen zählt nur, dass der Parameter da ist
        abfrage = [(k, w) for k, w in parse_qsl(request.url.query, keep_blank_values=True) if k != "probelauf"]
        if schreibt and probelauf:
            return {"probelauf": True, "aufruf": f"{a.methode} {a.pfad}", "pfad": fremd, "rechte": sorted(rechte),
                    "abfrage": [list(q) for q in abfrage], "body": inhalt, "groesse": len(roh), "geaendert": False}
        c = fa.client()
        kopf = {k: request.headers[k] for k in KOPFZEILEN if k in request.headers}
        if kopf.get("accept", "*/*") == "*/*":
            kopf.pop("accept", None)
        if roh:
            kopf.setdefault("content-type", "application/xml" if a.inhalt == "xml" else "application/json")
        else:
            kopf.pop("content-type", None)

        def senden() -> httpx.Response:
            basis = urlsplit(c._basis(a.host)).path.rstrip("/")  # steht der Anfang des Pfads schon in der Basisadresse?
            pfad = fremd[len(basis):] if basis and (fremd + "/").startswith(basis + "/") else fremd
            if abfrage:  # selbst zusammengesetzt, weil manche Systeme «+» nicht als Leerzeichen lesen
                pfad += "?" + urlencode(abfrage, quote_via=quote, safe="$:,/()'")
            r = c.aufruf(a.methode, pfad, a.pfad, a.host, roh=roh or None, kopfzeilen=kopf)
            return c.umleitung(r, umleitung, a.pfad) if umleitung and a.methode == "GET" and r.is_redirect else r

        try:
            return _antwort(await run_in_threadpool(senden), system)
        except AnmeldungFehlt as f:
            raise HTTPException(401, str(f)) from None
        except FremdFehler:
            raise
        except httpx.HTTPError as f:
            raise HTTPException(502, f"{system} nicht erreichbar ({type(f).__name__})") from None

    texte = {"GET": "lesen", "POST": "senden (POST)", "PUT": "ersetzen (PUT)", "PATCH": "ändern (PATCH)", "DELETE": "löschen"}
    for m in METHODEN:
        extra: dict[str, Any] = {"x-eduksx": {
            "id": f"original-{m.lower()}", "effect": "read" if m == "GET" else "write", "danger": m != "GET",
            "note": f"Pfad, Parameter und Inhalt wie in der Beschreibung des Herstellers; suchen mit {WURZEL}?suche=…"}}
        if m not in ("GET", "DELETE"):
            extra["requestBody"] = {"content": {"application/json": {"schema": {}, "example": {}}}}
        app.add_api_route(WURZEL + "/{original:path}", aufrufen, methods=[m], tags=["Original"],
                          summary=f"Offiziellen Aufruf {texte[m]}", name=f"original-{m.lower()}",
                          operation_id=f"original_{m.lower()}", openapi_extra=extra)
