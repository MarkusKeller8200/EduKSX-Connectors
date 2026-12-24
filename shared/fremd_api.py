"""Baukasten für Durchreiche-APIs zu Fremdsystemen (Übernahme der Intranet-Plugins, 11.12.2026).

Viele Fremdsysteme (ClickTime, Entra, Jamf, Inventory360, ePost, LMVZ, Teile von Deepsign) werden im Intranet über
das Plugin-System generisch angesprochen: eine Endpunkt-Tabelle (``plugin.json``) und eine Anmeldung je Dienst. Dieses
Modul macht dasselbe für EduKSX-Connectors – mit den Regeln aus ``docs/konventionen.md``:

- jeder Endpunkt als eigene FastAPI-Route mit englischem Pfad (``/api/v1/…``), Beschriftung, Gruppe, Beispielen und ``x-eduksx``
  (daraus ``/plugin.json`` für Testplattform und Intranet, #42),
- Schutz über ``X-API-Key`` (``<PRÄFIX>API_KEY``), Schreiben nur mit ``<PRÄFIX>SCHREIBEN=1`` und gesetztem API-Key,
  Löschen zusätzlich mit ``<PRÄFIX>LOESCHEN=1``; jeder schreibende Endpunkt kennt ``?probelauf=true``,
- Zugangsdaten des Fremdsystems nur aus Umgebungsvariablen, Token nur im Arbeitsspeicher,
- Protokoll nur mit Methode, Pfad-**Muster** (ohne eingesetzte Werte, z. B. E-Mail im Pfad) und Statuscode.

Die Endpunkt-Tabelle liegt je API als ``<system>_api/endpunkte.json``::

    {"id": "abteilungen", "methode": "GET", "pfad": "/api/v1/departments", "fremd": "/departments",
     "label": "Abteilungen", "gruppe": "Organisation", "params": [{"name": "filters", "repeat": true, ...}],
     "body": {...}, "datei": {"feld": "file", "daten": "data"}, "host": "account", "danger": true,
     "effect": "read", "status": "partial", "note": "…", "use": "…", "personendaten": true}

Pfadparameter heissen wie im Fremdsystem (IDs des Fremdsystems), damit sie 1:1 eingesetzt werden können.
"""
from __future__ import annotations

import inspect
import json
import keyword
import logging
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote

import httpx
from fastapi import Body, Depends, FastAPI, File, Form, Header, HTTPException, Path as PfadParam, Query, Request, \
    UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, Response

from shared import ausgehend, sitzung
from shared.vertrag import aktuelle_id, einrichten as vertrag_einrichten
from shared.zugang import FEHLERTEXT, schluessel_stimmt

METHODEN = ("GET", "POST", "PUT", "PATCH", "DELETE")
PARAM = re.compile(r"\{([^}]+)\}")


# ----------------------------------------------------------------------------------------------- Anmeldung
class AnmeldungFehlt(RuntimeError):
    """Zugangsdaten fehlen oder das Fremdsystem lehnt die Anmeldung ab."""


@dataclass
class Anmeldung:
    """Anmeldung beim Fremdsystem.

    art: ``keine`` | ``client_credentials`` | ``passwort`` (OAuth2 Password-Grant) | ``kopfzeile`` (festes Token)
    | ``konto`` (eine Person hat sich im Browser angemeldet; Token und Erneuerung setzt der Dienst)
    """
    art: str = "keine"
    token_url: str = ""
    client_id: str = ""
    client_secret: str = ""
    scope: str = ""
    benutzer: str = ""
    passwort: str = ""
    formular: dict[str, str] = field(default_factory=dict)   # Zusatzfelder beim Token-Abruf (z. B. tenant_id)
    token: str = ""                                          # für art=kopfzeile (oder fertiges Zugriffstoken)
    erneuern: str = field(default="", repr=False)             # Refresh-Token für art=konto
    kopfzeile: str = "Authorization"
    praefix: str = "Bearer"                                   # leer oder «none» = Token ohne Präfix
    hosts: tuple[str, ...] = ("",)                            # Hosts, an die die Anmeldung geht ("" = Basis)
    optional: bool = False                                    # ohne Token: nur Aufrufe an Hosts ohne Anmeldung
    token_name: str = "token"                                 # Name der Einstellung für Meldungen

    def fehlend(self) -> list[str]:
        """Namen der fehlenden Angaben (ohne Werte)."""
        if self.art == "client_credentials":
            pflicht = {"token_url": self.token_url, "client_id": self.client_id, "client_secret": self.client_secret}
        elif self.art == "konto":
            pflicht = {"token_url": self.token_url, "client_id": self.client_id}
        elif self.art == "passwort":
            pflicht = {"token_url": self.token_url, "benutzer": self.benutzer, "passwort": self.passwort,
                       **{k: v for k, v in self.formular.items()}}
            if self.token:  # fertiges Token (z. B. API-Schlüssel) ersetzt die Anmeldung
                return []
        elif self.art == "kopfzeile":
            if self.optional:
                return []
            pflicht = {self.token_name: self.token}
        else:
            return []
        return [k for k, v in pflicht.items() if not v]


@dataclass
class Verbindung:
    base_url: str
    anmeldung: Anmeldung = field(default_factory=Anmeldung)
    hosts: dict[str, str] = field(default_factory=dict)       # weitere Basisadressen, z. B. {"digital": "https://…"}
    timeout: float = 60.0
    user_agent: str = "eduksx-connectors"
    kopfzeilen: dict[str, str] = field(default_factory=dict)  # feste Zusatz-Kopfzeilen (ohne Geheimnisse)
    basis_name: str = "base_url"                              # Name der Einstellung, aus der die Basis entsteht
    pflicht: dict[str, str] = field(default_factory=dict)     # weitere Pflichtangaben (Name → Wert)

    def fehlend(self) -> list[str]:
        f = [] if self.base_url else [self.basis_name]
        return f + [k for k, v in self.pflicht.items() if not v] + self.anmeldung.fehlend()


class FremdFehler(RuntimeError):
    def __init__(self, status: int, text: str):
        super().__init__(text)
        self.status = status


@dataclass
class Zaehler:
    lesen: int = 0
    schreiben: int = 0


class FremdClient:
    """HTTP-Client mit Anmeldung (Token im Speicher, Erneuerung kurz vor Ablauf bzw. nach 401)."""

    def __init__(self, v: Verbindung, log: logging.Logger, transport: httpx.BaseTransport | None = None):
        self.v = v
        self.log = log
        self.zaehler = Zaehler()
        self._token = ""
        self._token_bis = 0.0
        self._http = httpx.Client(timeout=v.timeout, transport=ausgehend.transport(transport), follow_redirects=False,
                                  headers={"User-Agent": v.user_agent, **v.kopfzeilen})

    @property
    def konfiguriert(self) -> bool:
        return not self.v.fehlend()

    def abmelden(self) -> None:
        self._token, self._token_bis = "", 0.0

    def anmeldung_pruefen(self) -> None:
        """Meldet sich an, soweit das ohne fachlichen Aufruf geht (Token holen); sonst geschieht nichts."""
        if self.v.anmeldung.art in ("client_credentials", "passwort") and not self.v.anmeldung.token:
            self._zugriffstoken()

    def token_setzen(self, token: str, dauer: Any = None) -> None:
        """Zugriffstoken mit Gültigkeit in Sekunden; erneuert wird zwei Minuten vor dem Ablauf."""
        self._token = token
        self._token_bis = time.time() + max(60, int(dauer or 3600) - 120)

    def close(self) -> None:
        self.abmelden()
        self.v.anmeldung.erneuern = ""
        self._http.close()

    def _basis(self, host: str | None) -> str:
        if host:
            if host not in self.v.hosts:
                raise FremdFehler(500, f"Host «{host}» nicht eingerichtet")
            return self.v.hosts[host].rstrip("/")
        return self.v.base_url.rstrip("/")

    def _zugriffstoken(self) -> str:
        a = self.v.anmeldung
        if a.art in ("client_credentials", "passwort") and a.token:
            return a.token  # fertiges Token bzw. API-Schlüssel
        if self._token and time.time() < self._token_bis:
            return self._token
        if a.art == "konto":
            if not a.erneuern:
                raise AnmeldungFehlt("Die Anmeldung ist abgelaufen, bitte neu anmelden")
            daten = {"grant_type": "refresh_token", "refresh_token": a.erneuern, "client_id": a.client_id}
            if a.client_secret:
                daten["client_secret"] = a.client_secret
        elif a.art == "client_credentials":
            daten = {"grant_type": "client_credentials", "client_id": a.client_id, "client_secret": a.client_secret}
        else:
            daten = {"grant_type": "password", "username": a.benutzer, "password": a.passwort}
            if a.client_id:
                daten["client_id"] = a.client_id
            if a.client_secret:
                daten["client_secret"] = a.client_secret
        if a.scope:
            daten["scope"] = a.scope
        daten.update(a.formular)
        url = a.token_url if a.token_url.startswith("http") \
            else self.v.base_url.rstrip("/") + "/" + a.token_url.lstrip("/")
        r = self._http.post(url, data=daten, headers={"Accept": "application/json"})
        self.log.info("%s Anmeldung → %s", aktuelle_id(), r.status_code)
        try:
            d = r.json() if r.status_code == 200 else {}
        except ValueError:
            d = {}
        token = d.get("access_token") if isinstance(d, dict) else None
        if not isinstance(token, str) or not token:
            raise AnmeldungFehlt(f"Anmeldung beim Fremdsystem fehlgeschlagen ({r.status_code})")
        if a.art == "konto" and isinstance(d.get("refresh_token"), str):
            a.erneuern = d["refresh_token"]
        self.token_setzen(token, d.get("expires_in"))
        return token

    def _kopf(self, host: str | None) -> dict[str, str]:
        a = self.v.anmeldung
        if a.art == "keine" or (host or "") not in a.hosts:
            return {}
        if a.art == "kopfzeile":
            if not a.token:
                if sitzung.aktuell() is not None:  # Einstellungen des Servers sagen der angemeldeten Person nichts
                    raise AnmeldungFehlt("Dieser Aufruf braucht eine Anmeldung mit Zugriffstoken")
                raise AnmeldungFehlt(f"Für diesen Aufruf fehlt die Anmeldung ({a.token_name})")
            praefix = "" if a.praefix.lower() in ("", "none") else a.praefix + " "
            return {a.kopfzeile: praefix + a.token}
        if a.token and a.kopfzeile.lower() != "authorization" and not _ist_jwt(a.token):
            return {a.kopfzeile: a.token}  # API-Schlüssel statt Anmeldung (z. B. ePost X-API-KEY)
        return {"Authorization": "Bearer " + re.sub(r"^Bearer\s+", "", self._zugriffstoken())}

    def aufruf(self, methode: str, pfad: str, muster: str, host: str | None = None, query: Any = None,
               json_body: Any = None, dateien: Any = None, daten: Any = None, erneut: bool = True,
               roh: bytes | None = None, kopfzeilen: dict[str, str] | None = None) -> httpx.Response:
        url = self._basis(host) + "/" + pfad.lstrip("/")
        kopf = {"accept": "application/json, */*;q=0.5", **(kopfzeilen or {}), **self._kopf(host)}
        r = self._http.request(methode, url, params=query or None, json=json_body, files=dateien, data=daten,
                               content=roh, headers=kopf)
        if methode == "GET":
            self.zaehler.lesen += 1
        else:
            self.zaehler.schreiben += 1
        self.log.info("%s %s %s → %s", aktuelle_id(), methode, muster, r.status_code)  # nur Muster, keine eingesetzten Werte
        if r.status_code == 401 and erneut and self.v.anmeldung.art in ("client_credentials", "passwort", "konto"):
            self.abmelden()
            return self.aufruf(methode, pfad, muster, host, query, json_body, dateien, daten, False, roh, kopfzeilen)
        return r


    def umleitung(self, r: httpx.Response, erlaubt: list[str], muster: str) -> httpx.Response:
        """Folgt der Umleitung eines Downloads, nur per HTTPS und nur zu Hosts mit einer der Endungen ``erlaubt``.
        Die Anmeldung geht nur an den eigenen Host mit."""
        for _ in range(3):
            if not r.is_redirect:
                return r
            ziel = r.request.url.join(r.headers["location"])
            if ziel.scheme != "https" or not ziel.host.endswith(tuple(erlaubt)):
                raise FremdFehler(502, "Das Fremdsystem leitet auf einen nicht erlaubten Server um")
            eigen = ziel.host == httpx.URL(self.v.base_url).host
            r = self._http.request("GET", ziel, headers=self._kopf(None) if eigen else {})
            self.zaehler.lesen += 1
            self.log.info("%s GET %s (Umleitung) → %s", aktuelle_id(), muster, r.status_code)
        raise FremdFehler(502, "Das Fremdsystem leitet zu oft um")


def teil(wert: Any) -> str:
    """Ein Wert als genau ein Abschnitt eines Pfads."""
    text = str(wert)
    if not text or text in (".", "..") or re.search(r"[/\\\x00-\x1f\x7f]", text):
        raise HTTPException(400, "Ungültige Kennung")
    return quote(text, safe="@")


def saetze(d: Any, *namen: str) -> list[dict]:
    """Datensätze aus einer Antwort: direkt eine Liste oder unter einem der Namen."""
    if isinstance(d, dict):
        d = next((d[n] for n in (*namen, "value", "results", "data", "items", "content") if isinstance(d.get(n), list)), [])
    return [x for x in d or [] if isinstance(x, dict)]


def _ist_jwt(wert: str) -> bool:
    return bool(re.match(r"^(Bearer\s+)?eyJ[\w-]+\.[\w-]+\.[\w-]*$", wert))


def _fehlertext(r: httpx.Response) -> str:
    try:
        d = r.json()
    except ValueError:
        return f"Fremdsystem meldet {r.status_code}"
    if isinstance(d, dict):
        for k in ("message", "detail", "error_description", "error", "title"):
            v = d.get(k)
            if isinstance(v, str) and v:
                return v[:300]
            if isinstance(v, dict) and isinstance(v.get("message"), str):
                return v["message"][:300]
    return f"Fremdsystem meldet {r.status_code}"


# ----------------------------------------------------------------------------------------------- Einstellungen
class Umgebung:
    """Liest ``<PRÄFIX>NAME`` aus den Umgebungsvariablen (zur Laufzeit, damit Tests sie setzen können). Im
    öffentlichen Dienst gelten stattdessen die Angaben der angemeldeten Sitzung (``shared/sitzung.py``)."""

    def __init__(self, praefix: str):
        self.praefix = praefix
        self.connector = praefix.rstrip("_").lower()

    def __call__(self, name: str, standard: str = "") -> str:
        s = sitzung.aktuell(self.connector)
        if s is not None:
            return s.wert(name, standard).strip()
        return os.environ.get(self.praefix + name, standard).strip()

    def an(self, name: str) -> bool:
        return self(name, "0") == "1"


# ----------------------------------------------------------------------------------------------- Endpunkte
def endpunkte_laden(datei: str | Path) -> list[dict]:
    liste = json.loads(Path(datei).read_text(encoding="utf-8"))
    ids, pfade = set(), set()
    for e in liste:
        assert e["methode"] in METHODEN, e
        assert e["id"] not in ids, f"doppelte ID {e['id']}"
        assert (e["methode"], e["pfad"]) not in pfade, f"doppelter Pfad {e['methode']} {e['pfad']}"
        ids.add(e["id"])
        pfade.add((e["methode"], e["pfad"]))
        assert set(PARAM.findall(e["pfad"])) == set(PARAM.findall(e["fremd"])), f"Pfadparameter ungleich: {e['id']}"
        assert all(n.isidentifier() for n in PARAM.findall(e["pfad"])), f"Pfadparameter kein Bezeichner: {e['id']}"
    return liste


def schreibend(e: dict) -> bool:
    return e.get("effect", "write" if e["methode"] != "GET" else "read") == "write"


@dataclass
class FremdApi:
    """Gemeinsame Teile einer Durchreiche-API: Schalter, Client, Routen."""
    praefix: str                         # z. B. "CLICKTIME_"
    system: str                          # Anzeigename, z. B. "ClickTime"
    verbindung: Callable[[], Verbindung]  # liest die Umgebung
    log: logging.Logger
    pruefungen: dict[str, Callable[[dict, dict], None]] = field(default_factory=dict)  # id → Prüfung(params, body)
    transport: httpx.BaseTransport | None = None  # Tests
    _client: FremdClient | None = None

    @property
    def env(self) -> Umgebung:
        return Umgebung(self.praefix)

    def sitzung(self) -> sitzung.Sitzung | None:
        return sitzung.aktuell(self.praefix.rstrip("_").lower())

    # ---- Schutz
    def api_key_pruefen(self, x_api_key: str | None = Header(None)) -> None:
        if self.sitzung():
            return  # der Dienst hat das Sitzungstoken geprüft
        key = self.env("API_KEY")
        if not schluessel_stimmt(key, x_api_key):
            raise HTTPException(401, FEHLERTEXT)

    def schreib_check(self, loeschen: bool = False) -> None:
        if self.sitzung():
            if not self.env.an("SCHREIBEN"):
                raise HTTPException(403, "Diese Sitzung darf nur lesen (Recht «schreiben» bei der Anmeldung wählen)")
            if loeschen and not self.env.an("LOESCHEN"):
                raise HTTPException(403, "Diese Sitzung darf nicht löschen (Recht «loeschen» bei der Anmeldung wählen)")
            return
        if not self.env.an("SCHREIBEN"):
            raise HTTPException(403, f"Schreiben ist deaktiviert ({self.praefix}SCHREIBEN=1 setzen)")
        if not self.env("API_KEY"):
            raise HTTPException(403, f"Zum Schreiben muss {self.praefix}API_KEY gesetzt sein")
        if loeschen and not self.env.an("LOESCHEN"):
            raise HTTPException(403, f"Löschen ist deaktiviert ({self.praefix}LOESCHEN=1 setzen)")

    def rechte_pruefen(self, rechte: frozenset[str] | set[str]) -> None:
        """Rechte eines Aufrufs aus dem Katalog (``shared/katalog.py``). «dokumente» wählt nur, wer sich im
        öffentlichen Dienst anmeldet; im eigenen Betrieb gehören Dokumente zum Lesen."""
        if rechte & {"schreiben", "loeschen", "versand"}:
            self.schreib_check(loeschen="loeschen" in rechte)
        for recht in ("versand", "schuetzenswert", "dokumente"):
            if recht not in rechte or self.env.an(recht.upper()):
                continue
            if self.sitzung():
                raise HTTPException(403, f"Dieser Sitzung fehlt das Recht «{recht}» (bei der Anmeldung wählen)")
            if recht != "dokumente":
                raise HTTPException(403, f"Dieser Aufruf ist gesperrt ({self.praefix}{recht.upper()}=1 setzen)")

    # ---- Client
    def client(self) -> FremdClient:
        s = self.sitzung()
        if s:
            c = s.objekt("fremd", lambda: FremdClient(self.verbindung(), self.log, self.transport))
            if not c.konfiguriert:
                raise HTTPException(501, f"{self.system}: bei der Anmeldung fehlen Angaben "
                                         f"({', '.join(n.lower() for n in c.v.fehlend())})")
            return c
        if self._client is None:
            self._client = FremdClient(self.verbindung(), self.log, self.transport)
        fehlt = self._client.v.fehlend()
        if fehlt:
            namen = ", ".join(self.praefix + n.upper() for n in fehlt)
            raise HTTPException(501, f"{self.system} nicht eingerichtet ({namen} in .env setzen, siehe .env.example)")
        return self._client

    def holen(self, methode: str, pfad: str, muster: str = "", *, abfrage: Any = None, body: Any = None,
              host: str | None = None, kopfzeilen: dict[str, str] | None = None, roh: bool = False,
              fehlt_ok: bool = False) -> Any:
        """Ein Aufruf innerhalb eines Ablaufs aus mehreren Schritten: gibt das JSON zurück und meldet Fehler wie die
        Endpunkte. ``pfad`` ist bereits kodiert (``teil``); ``muster`` steht im Protokoll. ``roh`` gibt den Text zurück,
        ``fehlt_ok`` statt 404 ``None``. Blockiert, darum nur aus synchronen Routen rufen (laufen im Arbeits-Thread)."""
        try:
            r = self.client().aufruf(methode, pfad, muster or pfad, host, abfrage, body, kopfzeilen=kopfzeilen)
        except AnmeldungFehlt as f:
            raise HTTPException(401, str(f)) from None
        except httpx.HTTPError as f:
            raise HTTPException(502, f"{self.system} nicht erreichbar ({type(f).__name__})") from None
        if r.status_code == 404 and fehlt_ok:
            return None
        if not r.is_success:
            _antwort(r, self.system)  # wirft den passenden Fehler
        if roh:
            return r.text
        if not r.content:
            return None
        try:
            return r.json()
        except ValueError:
            raise HTTPException(502, f"{self.system} antwortet in einer unerwarteten Form") from None

    def zuruecksetzen(self) -> None:
        self._client = None

    def status(self) -> dict:
        v = self.verbindung()
        c = self.client() if self.sitzung() and not v.fehlend() else None if self.sitzung() else self._client
        z = c.zaehler if c else Zaehler()
        return {"ok": True, "system": self.system, "konfiguriert": not v.fehlend(),
                "fehlt": [self.praefix + n.upper() for n in v.fehlend()],
                "schreiben": self.env.an("SCHREIBEN"), "loeschen": self.env.an("LOESCHEN"),
                "api_key_gesetzt": bool(self.env("API_KEY")),
                "aufrufe": {"lesen": z.lesen, "schreiben": z.schreiben}}

    # ---- Routen
    def routen(self, app: FastAPI, endpunkte: list[dict]) -> None:
        # feste Pfadteile vor Platzhaltern, damit z. B. …/reihenfolge nicht als {id} gelesen wird
        for e in sorted(endpunkte, key=lambda e: [t.startswith("{") for t in e["pfad"].strip("/").split("/")]):
            self._route(app, e)

    def _route(self, app: FastAPI, e: dict) -> None:
        methode = e["methode"]
        schreib = schreibend(e)
        defs = {p["name"]: p for p in e.get("params") or []}
        pfad_namen = PARAM.findall(e["pfad"])
        parameter: list[inspect.Parameter] = []
        py_namen: dict[str, str] = {}

        def py(name: str) -> str:
            n = re.sub(r"\W", "_", name).strip("_") or "p"
            if n[0].isdigit() or keyword.iskeyword(n) or n in ("request", "probelauf", "body", "datei", "daten"):
                n = "p_" + n
            while n in py_namen.values():
                n += "_"
            py_namen[name] = n
            return n

        for name in pfad_namen:
            d = defs.get(name, {})
            assert py(name) == name, f"Pfadparameter «{name}» nicht verwendbar ({e['id']})"
            bsp = [d["example"]] if d.get("example") else None
            parameter.append(inspect.Parameter(name, inspect.Parameter.KEYWORD_ONLY, annotation=str,
                                               default=PfadParam(..., description=d.get("help"), examples=bsp)))
        for name, d in defs.items():
            if name in pfad_namen:
                continue
            beispiele = [d["example"]] if d.get("example") is not None else None
            if d.get("repeat"):
                ann, std = list[str] | None, Query([d["default"]] if d.get("default") else None, alias=name, description=d.get("help"), examples=beispiele)
            else:
                ann = str | None if not d.get("required") else str
                std = Query(d.get("default") if not d.get("required") else ..., alias=name,
                            description=d.get("help"), examples=beispiele)
            parameter.append(inspect.Parameter(py(name), inspect.Parameter.KEYWORD_ONLY, annotation=ann, default=std))
        datei = e.get("datei")
        if datei:
            parameter.append(inspect.Parameter("datei", inspect.Parameter.KEYWORD_ONLY, annotation=UploadFile | None,
                                               default=File(None, description=f"Datei (Teil «{datei['feld']}»)")))
            if datei.get("daten"):
                parameter.append(inspect.Parameter(
                    "daten", inspect.Parameter.KEYWORD_ONLY, annotation=str | None,
                    default=Form(None, description=f"JSON für den Teil «{datei['daten']}»",
                                 examples=[json.dumps(e["body"], ensure_ascii=False)] if e.get("body") else None)))
        elif "body" in e or methode in ("POST", "PUT", "PATCH"):
            parameter.append(inspect.Parameter("body", inspect.Parameter.KEYWORD_ONLY, annotation=Any,
                                               default=Body(None, examples=[e["body"]] if "body" in e else None)))
        if schreib:
            parameter.append(inspect.Parameter("probelauf", inspect.Parameter.KEYWORD_ONLY, annotation=bool,
                                               default=Query(False, description="nur Plan zeigen, nichts senden")))

        api = self

        async def handler(**kw):
            werte = {name: kw.get(py_namen[name]) for name in py_namen}
            body = kw.get("body")
            upload: UploadFile | None = kw.get("datei")
            daten_text = kw.get("daten")
            if daten_text:
                try:
                    body = json.loads(daten_text)
                except ValueError:
                    raise HTTPException(400, "«daten» ist kein gültiges JSON")
            probelauf = bool(kw.get("probelauf"))
            if schreib and not probelauf:
                api.schreib_check(loeschen=methode == "DELETE")
            if e["id"] in api.pruefungen:  # fachliche Prüfung, auch im Probelauf (dann mit «_probelauf»)
                api.pruefungen[e["id"]]({**werte, "_probelauf": probelauf}, body if isinstance(body, dict) else {})
            fremd = e["fremd"]
            for name in PARAM.findall(fremd):
                wert = str(werte.get(name) or "")
                if not wert or "/" in wert or wert in (".", ".."):
                    raise HTTPException(400, f"ungültiger Pfadparameter «{name}»")
                fremd = fremd.replace("{" + name + "}", httpx.URL("/" + wert).raw_path.decode()[1:])
            query = []
            for name, d in defs.items():
                if name in pfad_namen:
                    continue
                v = werte.get(name)
                if v in (None, "", []):
                    continue
                for x in (v if isinstance(v, list) else [v]):
                    for teil in (str(x).split("|") if d.get("repeat") else [x]):
                        if str(teil).strip():
                            query.append((name, str(teil).strip()))
            if schreib and probelauf:
                return {"probelauf": True, "aufruf": f"{methode} {e['fremd']}", "pfad": fremd,
                        "abfrage": [list(q) for q in query], "body": body,
                        "datei": upload.filename if upload else None, "geaendert": False}
            c = api.client()
            dateien = daten = None
            json_body = body
            if datei:
                inhalt = await upload.read() if upload else None
                if inhalt is None and datei.get("pflicht", True):
                    raise HTTPException(400, f"Datei fehlt (Teil «{datei['feld']}»)")
                art = upload.content_type if upload and upload.content_type else "application/octet-stream"
                dateien = {datei["feld"]: (upload.filename, inhalt, art)} if upload else None
                if datei.get("daten") and body is not None:
                    dateien = dict(dateien or {})
                    dateien[datei["daten"]] = (None, json.dumps(body), "application/json")
                daten = datei.get("felder")  # feste Formularfelder, die das Fremdsystem verlangt
                json_body = None
            try:
                # im Arbeits-Thread, damit ein langsames Fremdsystem nicht alle anderen Anfragen anhält
                r = await run_in_threadpool(c.aufruf, methode, fremd, e["fremd"], e.get("host"), query, json_body, dateien, daten)
                if e.get("umleitung") and r.is_redirect:
                    r = await run_in_threadpool(c.umleitung, r, e["umleitung"], e["fremd"])
            except AnmeldungFehlt as f:
                raise HTTPException(401, str(f))
            except httpx.HTTPError as f:
                raise HTTPException(502, f"{api.system} nicht erreichbar ({type(f).__name__})")
            return _antwort(r, api.system)

        handler.__signature__ = inspect.Signature(parameter)
        handler.__name__ = "e_" + re.sub(r"\W", "_", e["id"])
        x = {k: e[k] for k in ("id", "label", "status", "use", "note", "permission", "effect") if e.get(k)}
        x["danger"] = bool(e.get("danger", schreib))
        x["fremd"] = f"{methode} {e['fremd']}" + (f" ({e['host']})" if e.get("host") else "")
        if e.get("personendaten"):
            x["personendaten"] = True
        if methode == "DELETE":
            x["note"] = ((x.get("note") or "") + f" Zusätzlich {self.praefix}LOESCHEN=1 nötig.").strip()
        app.add_api_route(e["pfad"], handler, methods=[methode], summary=e["label"],
                          tags=[e.get("gruppe", self.system)], openapi_extra={"x-eduksx": x}, name=e["id"])


def _antwort(r: httpx.Response, system: str):
    if r.status_code in (401, 403):
        raise HTTPException(401 if r.status_code == 401 else 403, f"{system} lehnt den Zugang ab ({r.status_code})")
    if r.status_code == 404:
        raise HTTPException(404, f"{system}: nicht gefunden")
    if r.status_code == 429:
        raise HTTPException(429, f"{system}: zu viele Anfragen")
    if r.status_code >= 500:
        raise HTTPException(502, f"{system} meldet einen Fehler ({r.status_code})")
    if r.status_code >= 400:
        raise HTTPException(409 if r.status_code == 409 else 422 if r.status_code == 422 else 400, _fehlertext(r))
    if r.is_redirect:
        raise HTTPException(502, f"{system} leitet auf eine andere Adresse um")
    if r.status_code == 204 or not r.content:
        ort = r.headers.get("location")  # Vorgang läuft im Fremdsystem weiter; hier steht, wo sein Stand zu lesen ist
        return JSONResponse({"ok": True, "status": r.status_code, **({"location": ort} if ort else {})}, status_code=200)
    art = r.headers.get("content-type", "")
    if "json" in art:
        try:
            return JSONResponse(r.json(), status_code=r.status_code)
        except ValueError:
            pass
    kopf = {"Cache-Control": "no-store"}
    if r.headers.get("content-disposition"):
        kopf["Content-Disposition"] = r.headers["content-disposition"]
    return Response(r.content, media_type=art or "application/octet-stream", status_code=r.status_code, headers=kopf)


# ----------------------------------------------------------------------------------------------- App
def app_bauen(fa: FremdApi, endpunkte: list[dict], titel: str, version: str, beschreibung: str,
              themen: list[dict]) -> FastAPI:
    app = FastAPI(title=titel, version=version, description=beschreibung, openapi_tags=themen,
                  dependencies=[Depends(fa.api_key_pruefen)])

    @app.get("/api/v1/status", tags=["Status"], summary="Version, eingerichtet ja/nein, Schalter, Aufrufzähler")
    def status() -> dict:
        return {**fa.status(), "version": version, "endpunkte": len(endpunkte)}

    fa.routen(app, endpunkte)

    @app.exception_handler(FremdFehler)
    async def _fremdfehler(_: Request, f: FremdFehler):
        return JSONResponse({"detail": str(f)}, status_code=f.status)

    vertrag_einrichten(app, fa.praefix.rstrip("_").lower(), version)
    return app
