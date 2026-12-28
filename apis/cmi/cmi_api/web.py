"""Anmeldung und Zugriff über die Weboberfläche von CMI (CMI Cloud), für den öffentlichen Dienst (``server/dienst``).

Die offizielle CMI-API (``client.py``) braucht eine App-Registrierung in Entra. Personen ohne diesen Zugang melden sich
hier mit ihrem CMI-Konto an; die Angaben gehen einmal an den Anmeldedienst von CMI und werden danach verworfen.

Ablauf (öffentliche Konfiguration und Anmeldeseite geprüft am 23.12.2026, **Anmeldung selbst nicht live geprüft**):

1. ``https://<mandant>.cmicloud.ch/config.json`` nennt Anmeldedienst (``issuer``), Client und Schnittstelle.
2. ``<issuer>/connect/authorize`` (OpenID Connect, implicit) leitet auf das Formular ``…/Account/Login``.
3. Formular mit Benutzername, Passwort und ``__RequestVerificationToken`` absenden; die Weiterleitungen enden mit dem
   Zugriffstoken im Fragment der Rücksprungadresse.

Danach geht es mit dem Token an ``webapiprivate``. Das ist die **interne** Schnittstelle der Oberfläche: nicht
dokumentiert, kann sich mit jedem Update ändern. Grundlage sind ``ERKUNDUNG.md`` (Aufzeichnung 25.11.2026) und der
öffentliche Code des Web-Clients. Angenommen und ZU PRÜFEN sind: Form der TentaQl-Suche, Felder der Suchantwort,
Download über ``downloadUrl`` und der Ablauf der Erstellungsassistenten.

Wie beim offiziellen Weg gilt: Gelöscht wird nie.
"""
from __future__ import annotations

import html
import re
import secrets
import time
from html.parser import HTMLParser
from typing import Any
from urllib.parse import parse_qs, urljoin, urlsplit

import httpx

from .client import CMIClient, CMIConfig, CMIFehler, NichtGefunden, SessionAbgelaufen, _fehlertext, guid_von

from shared import ausgehend  # noqa: E402 – Suchpfad setzt client.py
from shared.sitzung import Sitzung  # noqa: E402

MANDANT = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?$")
# Die Weboberfläche liefert GUIDs ohne Bindestriche, die offizielle API mit (aufgezeichnet 28.12.2026)
GUID = re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}|[0-9a-f]{32}", re.I)
_GUID_LANG = re.compile(GUID.pattern.split("|")[0], re.I)
DOMAIN = ".cmicloud.ch"
BEREICH = "openid profile metatool"  # Umfang, den der Web-Client verlangt
SUCHE_HOECHSTENS = 500
PAKET = 100  # Objekte je GetEntities

# Erstellungsassistenten (Aufzeichnung 25.11.2026): Entität bzw. Dossiertyp → Aktion
ASSISTENTEN = {"kontakt": "cmi-creation.Kontakt", "lernendendossier": "cmi-creation.Lernendedossier",
               "personaldossier": "cmi-creation.Personaldossier",
               "schulklassendossier": "cmi-creation.Schulklassendossier",
               "externesschulklassendossier": "cmi-creation.ExternesSchulklassendossier"}

# Planung des Schuljahreswechsels (Aufzeichnung 28.12.2026, #366): Aktion und Ort im Menü. Die Nummern gehören zum
# Seitenaufbau von CMI; ob sie bei anderen Mandanten gleich sind, ist ZU PRÜFEN.
_SCHULE = "workspaces.cmiaxioma.schulverwaltung."
UMTEILUNG = (_SCHULE + "klassenumteilung.klassenumteilunglernendecommand", "assocentry.383185;schullaufbahneintraege")
PLANKLASSE = (_SCHULE + "menucommands.schuljahreswechsel.schuljahreswechselklassenauswahlcommand",
              "menushortcutslayout.412464")


class AnmeldungFehlgeschlagen(RuntimeError):
    """Benutzername oder Passwort falsch, oder CMI verlangt einen Schritt, den nur der Browser kann."""


class _Formular(HTMLParser):
    """Felder und Ziel des Anmeldeformulars (das erste Formular mit einem Passwortfeld)."""

    def __init__(self) -> None:
        super().__init__()
        self.formulare: list[dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "form":
            self.formulare.append({"ziel": a.get("action") or "", "felder": {}, "passwort": False})
        elif tag == "input" and self.formulare:
            f = self.formulare[-1]
            if (a.get("type") or "").lower() == "password":
                f["passwort"] = True
            if (a.get("type") or "").lower() == "hidden" and a.get("name"):
                f["felder"][a["name"]] = a.get("value") or ""


def _formular(text: str) -> dict[str, Any] | None:
    p = _Formular()
    p.feed(text)
    return next((f for f in p.formulare if f["passwort"]), None)


def _nur_cmi(url: str) -> str:
    """Adresse aus einer Antwort nur verwenden, wenn sie zu CMI Cloud gehört: Dorthin gehen Passwort und Token."""
    teile = urlsplit(url)
    if teile.scheme != "https" or not (teile.hostname or "").endswith(DOMAIN) or teile.username or teile.port:
        raise AnmeldungFehlgeschlagen("CMI verweist auf eine fremde Adresse")
    return url


def anmelden(mandant: str, benutzer: str, passwort: str,
             transport: httpx.BaseTransport | None = None) -> tuple[str, float, str]:
    """Meldet sich am Web-Client an. Gibt (Zugriffstoken, gültig bis, Basisadresse) zurück."""
    mandant = mandant.strip().lower()
    if not MANDANT.match(mandant):
        raise AnmeldungFehlgeschlagen("Mandant ungültig (Teil vor .cmicloud.ch, z. B. «schule»)")
    wurzel = f"https://{mandant}{DOMAIN}"
    with httpx.Client(timeout=30.0, follow_redirects=False, transport=ausgehend.transport(transport),
                      headers={"User-Agent": "eduksx-cmi-api", "Accept": "text/html,application/json"}) as http:
        r = http.get(f"{wurzel}/config.json")
        try:
            k = r.json() if r.status_code == 200 else {}
        except ValueError:
            k = {}
        k = _flach_suchen(k, ("issuer", "clientId", "apiBaseUrl"))
        if not k.get("issuer") or not k.get("apiBaseUrl"):
            raise AnmeldungFehlgeschlagen("Diesen CMI-Mandanten gibt es nicht")
        issuer, api = _nur_cmi(k["issuer"].rstrip("/")), _nur_cmi(k["apiBaseUrl"].rstrip("/"))
        zustand = secrets.token_urlsafe(16)
        r = http.get(f"{issuer}/connect/authorize", params={
            "client_id": k.get("clientId") or "webClient", "redirect_uri": f"{wurzel}/#/security/signin?_&",
            "response_type": "id_token token", "scope": BEREICH, "state": zustand,
            "nonce": secrets.token_urlsafe(16), "acr_values": f"tenant:{mandant}"})
        url, r = _folgen(http, r, wurzel)
        f = _formular(r.text) if r is not None else None
        if not f:
            raise AnmeldungFehlgeschlagen("CMI zeigt kein Anmeldeformular für Benutzername und Passwort "
                                          "(vielleicht nur Anmeldung über Microsoft)")
        ziel = _nur_cmi(urljoin(url, f["ziel"]))
        r = http.post(ziel, data={**f["felder"], "Username": benutzer, "Password": passwort, "button": "login"},
                      headers={"Referer": url})
        url, r = _folgen(http, r, wurzel)
        if r is not None:  # keine Rückkehr zur Anwendung: wieder ein Formular oder ein weiterer Schritt
            if _formular(r.text):
                raise AnmeldungFehlgeschlagen("Benutzername oder Passwort ist falsch")
            raise AnmeldungFehlgeschlagen("CMI verlangt einen weiteren Schritt, bitte einmal im Browser anmelden")
        werte = parse_qs(urlsplit(url).fragment.partition("signin?_&")[2] or urlsplit(url).fragment)
        if werte.get("state", [""])[0] != zustand or not werte.get("access_token"):
            raise AnmeldungFehlgeschlagen("CMI hat kein Zugriffstoken geliefert")
        try:
            dauer = int(werte.get("expires_in", ["3600"])[0])
        except ValueError:
            dauer = 3600
        return werte["access_token"][0], time.time() + max(60, dauer - 60), api


def _flach_suchen(d: Any, namen: tuple[str, ...]) -> dict[str, str]:
    """Werte aus ``config.json`` unabhängig davon, unter welchem Abschnitt sie stehen."""
    aus: dict[str, str] = {}
    offen = [d]
    while offen:
        x = offen.pop(0)
        if isinstance(x, dict):
            for n, v in x.items():
                if n in namen and isinstance(v, str) and n not in aus:
                    aus[n] = v
                elif isinstance(v, (dict, list)):
                    offen.append(v)
        elif isinstance(x, list):
            offen.extend(x)
    return aus


def _folgen(http: httpx.Client, r: httpx.Response, wurzel: str) -> tuple[str, httpx.Response | None]:
    """Weiterleitungen folgen. Endet mit der Seite, oder mit ``None``, sobald es zurück zur Anwendung geht."""
    for _ in range(10):
        url = str(r.request.url)
        if not r.is_redirect:
            if r.status_code >= 400:
                raise AnmeldungFehlgeschlagen(f"Anmeldedienst von CMI meldet {r.status_code}")
            return url, r
        url = _nur_cmi(urljoin(url, html.unescape(r.headers["location"])))
        if url.startswith(wurzel + "/"):
            return url, None
        r = http.get(url)
    raise AnmeldungFehlgeschlagen("Zu viele Weiterleitungen beim Anmelden")


# ------------------------------------------------------------------------------------------------- Client
_FELD_HIN = {"plz": "pLZ"}  # Connector → Oberfläche
_INTERN = ("typeKey", "objVersion")


class CMIWebClient(CMIClient):
    """Gleiche Aufrufe wie ``CMIClient``, aber über die Schnittstelle der Weboberfläche."""

    def __init__(self, cfg: CMIConfig, transport: httpx.BaseTransport | None = None):
        super().__init__(cfg, transport)
        self._http.headers.pop("X-CMI-TENANT-NAME", None)

    @property
    def konfiguriert(self) -> bool:
        return bool(self.cfg.base_url and self.cfg.token)

    def _pruefen(self, req: httpx.Request) -> None:
        pfad = req.url.path.lower()
        if req.method == "DELETE" or pfad.endswith("/save/delete"):
            raise RuntimeError("Der CMI-Client löscht nie")
        lesend = req.method == "GET" or any(pfad.endswith(e) for e in (
            "/executefacetedsearch", "/getentities", "/getassocs", "/getchildren", "/preparedownload"))
        if lesend:
            self.zaehler.lesen += 1
        else:
            self.zaehler.schreiben += 1

    def _zugriffstoken(self) -> str:
        if self._token and time.time() < self._token_bis:
            return self._token
        raise SessionAbgelaufen("Die Anmeldung bei CMI ist abgelaufen, bitte neu anmelden")

    def gueltig_bis(self, zeit: float) -> None:
        self._token_bis = zeit

    # ------------------------------------------------------------ Lesen

    def mandanten(self) -> list[dict]:
        return [{"name": self.cfg.mandant}]

    def gleich(self, **bedingungen: Any) -> str:
        """TentaQl der Weboberfläche: ``feld["wert"] AND …`` (Form aus dem Web-Client abgeleitet, ZU PRÜFEN)."""
        teile = []
        for feld, wert in bedingungen.items():
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.]*", feld):
                raise ValueError(f"ungültiger Feldname {feld!r}")
            sauber = re.sub(r'["\[\]\\]', " ", str(wert)).strip()
            teile.append(f'{_FELD_HIN.get(feld, feld)}["{sauber}"]')
        return " AND ".join(teile)

    def suchen(self, entitaet: str, tentaql: str, hoechstens: int = SUCHE_HOECHSTENS) -> list[dict]:
        typ, bedingung = entitaet, tentaql.strip()
        m = re.search(r'(?:^| AND )typeName\["([^"]+)"\]', bedingung)
        if m:  # die Oberfläche sucht im Typ selbst statt über ein Feld «typeName»
            typ = m.group(1)
            bedingung = (bedingung[:m.start()] + bedingung[m.end():]).removeprefix(" AND ").strip()
        ql = bedingung if bedingung.startswith("(") else f"({typ} WHERE {bedingung or 'fulltext[*]'})"
        aus: list[dict] = []
        while len(aus) < hoechstens:
            d = ausgehend.objekt(self._senden("POST", "core/search/ExecuteFacetedSearch", json={
                "tentaQl": ql, "fulltext": "", "bucketCodes": [], "params": {}, "clearUserSettings": False,
                "skip": len(aus), "take": 100, "timestamp": 0}).json())
            treffer = [guid_von(h) or h for h in d.get("hits") or []]
            bekannt = {e.get("guid"): e for e in _entitaeten(d)}
            fehlend = [g for g in treffer if g not in bekannt]
            if fehlend:
                bekannt.update({e.get("guid"): e for e in self._laden(fehlend)})
            neu = [_normal(bekannt[g]) for g in treffer if g in bekannt]
            aus += neu
            if not neu or len(aus) >= int(d.get("totalCount") or 0):
                break
        # Die Suche der Oberfläche kann unschärfer sein als verlangt: Gleichheit hier nachprüfen
        return [e for e in aus if _passt(e, tentaql)]

    def _laden(self, guids: list[str]) -> list[dict]:
        d = self._senden("POST", "core/Objekt/GetEntities",
                         json={"entitiesToLoad": guids, "fullLoad": True, "displayedEntities": []}).json()
        return _entitaeten(d)

    def laden(self, guids: list[str]) -> list[dict]:
        """Viele Objekte beliebigen Typs vollständig, in Paketen; was die Anmeldung nicht sehen darf, fehlt."""
        aus: list[dict] = []
        for i in range(0, len(guids), PAKET):
            aus += [_normal(e) for e in self._laden(guids[i:i + PAKET]) if e.get("guid")]
        return aus

    def lesen(self, entitaet: str, guid: str) -> dict:
        if not GUID.fullmatch(str(guid)):
            raise NichtGefunden(entitaet)
        treffer = [e for e in self._laden([guid]) if _nackt(e.get("guid", "")) == _nackt(guid)]
        if not treffer:
            raise NichtGefunden(entitaet)
        o = _normal(treffer[0])
        if entitaet == "Geschaeft" and "ordner" not in o:
            o["ordner"] = self._ordner(guid)
        return o

    def _ordner(self, dossier: str) -> list[dict]:
        """Ordnerbaum eines Dossiers als flache Liste von Verweisen."""
        aus: list[dict] = []
        offen: list[str | None] = [None]
        while offen and len(aus) < 300:
            eltern = offen.pop(0)
            d = self._senden("POST", "core/CustomTree/GetChildren",
                             json={"treeKey": f"DokumenteExplorerTree.{dossier}", "parentKey": eltern}).json()
            for k in (d if isinstance(d, list) else ausgehend.objekt(d).get("items") or d.get("children") or []):
                if k.get("guid") and k["guid"] not in {a["guid"] for a in aus}:
                    aus.append({"guid": k["guid"], "displayName": k.get("displayName")})
                    if k.get("childrenCount"):
                        offen.append(k["guid"])
        return aus

    def datei(self, guid: str, version: int | None = None) -> tuple[bytes, str]:
        ziel = self.lesen("Dokument", guid).get("downloadUrl")
        if version or not ziel:
            info = self._senden("GET", "core/Dokument/GetVersionInfo", params={
                "objGuid": guid, **({"version": version} if version else {})}).json()
            ziel = (info.get("downloadUrl") if isinstance(info, dict) else None) or (None if version else ziel)
        if not ziel:
            raise NichtGefunden("Datei")
        ziel = _nur_cmi(urljoin(self.cfg.base_url.rstrip("/") + "/", ziel))
        r = self._senden("GET", ziel)
        return r.content, r.headers.get("content-type", "application/octet-stream")

    def _senden(self, methode: str, pfad: str, **kw) -> httpx.Response:
        if pfad.startswith("https://"):
            kw.setdefault("headers", {})["Authorization"] = f"Bearer {self._zugriffstoken()}"
            r = self._http.request(methode, pfad, **kw)
            if r.status_code in (401, 403):
                raise SessionAbgelaufen(f"CMI lehnt den Zugang ab ({r.status_code})")
            if r.status_code == 404:
                raise NichtGefunden("Datei")
            if r.status_code >= 300:
                raise CMIFehler(r.status_code, _fehlertext(r))
            return r
        return super()._senden(methode, pfad, **kw)

    # ------------------------------------------------------------ Schreiben

    def aendern(self, entitaet: str, guid: str, daten: dict) -> None:
        alt = next((e for e in self._laden([guid]) if e.get("guid") == guid), None)
        if not alt:
            raise NichtGefunden(entitaet)
        neu = {}
        for feld, wert in daten.items():
            feld = _FELD_HIN.get(feld, feld)
            if feld == "guid" or feld in _INTERN or _normalwert(alt.get(feld)) == _normalwert(wert):
                continue
            neu[feld] = _aenderung(alt.get(feld), wert)
        if not neu:
            return
        r = self._senden("POST", "core/Save/InsertOrUpdate", json={
            guid: {"guid": guid, "objVersion": alt.get("objVersion"), "typeKey": alt.get("typeKey"), **neu}})
        fehler = (r.json() if r.content else {}) or {}
        if isinstance(fehler, dict) and fehler.get("errors"):
            raise CMIFehler(409, "CMI hat die Änderung abgelehnt")

    def anlegen(self, entitaet: str, daten: dict, vorlage: str | None = None) -> str:
        if entitaet == "Dokument":
            return self._dokument_anlegen(daten)
        typ = str(daten.get("typeName") or entitaet).lower()
        aktion = ASSISTENTEN.get(typ)
        if not aktion:
            raise CMIFehler(400, f"{entitaet} lässt sich über die Web-Anmeldung nicht anlegen; "
                                 "dafür braucht es die offizielle CMI-API")
        return self._assistent(aktion, {k: v for k, v in daten.items() if k != "typeName"}, vorlage)

    def _dokument_anlegen(self, daten: dict) -> str:
        """Datei in einen Ordner legen (ein Aufruf wie beim Ziehen in der Oberfläche), danach den Titel setzen."""
        import base64
        renditionen = (daten.get("eDokument") or {}).get("renditions") or []
        ordner = guid_von(daten.get("ordner"))
        if not renditionen or not ordner:
            raise CMIFehler(400, "Über die Web-Anmeldung braucht ein Dokument eine Datei und einen Zielordner")
        datei = renditionen[0]
        r = self._senden("POST", "core/Dokument/AddNew", params={"atGuid": ordner, "fieldKey": "children"},
                         files={"file": (datei["fileName"], base64.b64decode(datei["file"]))})
        guid = _guid_suchen(r)
        rest = {k: v for k, v in daten.items() if k in (
            "titel", "bemerkung", "autor", "thema", "dokumentdatum", "eingangsdatum", "ausgangsdatum",
            "schluesselFremdsystem") and v}
        if rest:
            self.aendern("Dokument", guid, rest)
        return guid

    def _assistent(self, aktion: str, felder: dict, vorlage: str | None) -> str:
        """Erstellungsassistent der Oberfläche durchlaufen. Angelegt wird erst im letzten Schritt; vorher muss der
        Assistent jedes verlangte Feld gezeigt haben, sonst bricht der Ablauf ab und es entsteht nichts."""
        werte = {f"obj_1_{_FELD_HIN.get(k, k)}": _assistentenwert(v) for k, v in felder.items()
                 if v not in (None, "", [], False)}
        kontext = {"contextId": "global", "actionId": aktion, "actionArguments": None}
        zustand: dict[str, Any] = {}
        gezeigt: set[str] = set()
        d = ausgehend.objekt(self._senden("POST", "core/Menu/ExecuteAction", json=kontext).json())
        for _ in range(8):
            if d.get("progressInfoToken"):
                return self._fortschritt(d["progressInfoToken"])
            w = d.get("wizard")
            if not isinstance(w, dict):
                break
            text = str(w)
            gezeigt |= {f for f in werte if f in text}
            zustand = {**(w.get("stateValues") or w.get("state") or {}), **zustand,
                       **{f: v for f, v in werte.items() if f in gezeigt}}
            if vorlage and not gezeigt:
                zustand.update(_vorlage_waehlen(w, vorlage))
            for bestaetigung in re.findall(r"takenotice_step_\d+", text):
                fehlend = sorted(set(werte) - gezeigt)
                if fehlend:
                    raise CMIFehler(409, "Der Assistent von CMI kennt nicht alle Felder, nichts angelegt: "
                                    + ", ".join(f.removeprefix("obj_1_") for f in fehlend))
                zustand[bestaetigung] = True
            schritte = w.get("steps") or []
            index = max(int(w.get("activeStepIndex") or 0), len(schritte) - 1, 0)
            d = ausgehend.objekt(self._senden("POST", "core/Menu/ExecuteAction",
                                              json={**kontext, "state": zustand, "stepIndex": index}).json())
        raise CMIFehler(409, "Der Assistent von CMI verlangt weitere Angaben, nichts angelegt")

    def _fortschritt(self, token: str) -> str:
        return _guid_suchen(self._abwarten(token, "global"))

    def _abwarten(self, token: str, kontext: str) -> httpx.Response:
        for versuch in range(40):
            r = self._senden("GET", "core/Menu/GetProgressInfo", params={"token": token, "contextId": kontext})
            zustand = ausgehend.objekt(r.json()).get("state")
            if zustand == "Complete":
                return r
            if zustand in ("Faulted", "Cancelled"):
                raise CMIFehler(409, "CMI hat den Vorgang abgebrochen")
            time.sleep(min(0.25 * (versuch + 1), 1.0))
        raise CMIFehler(502, "CMI meldet kein Ende des Vorgangs, bitte in CMI nachsehen")

    # ------------------------------------------------------------ Planung des Schuljahreswechsels

    def einplanen(self, schullaufbahn: str, schuljahr: str, ab: str, sammelklasse: str) -> None:
        """«Klassenumteilung → In Planung für Schuljahreswechsel aufnehmen». CMI speichert erst beim letzten Schritt."""
        self._ablauf(UMTEILUNG, _nackt(schullaufbahn), [
            {"klasseneinteilungsoptionWizardOptionChoice": ["planungSchuljahreswechsel"]},
            {"schuljahr": [_nackt(schuljahr)], "umteilungPer": _assistentenwert(ab)},
            {"planungSammelklassendossier": [_nackt(sammelklasse)]},
            {"klassenumteilungSummaryTakeNotice": True}])

    def planklasse_zuweisen(self, wechsel: str, klasse: str) -> None:
        """«Planklasse zuweisen» am Eintrag «Schuljahreswechsel»; CMI speichert ohne Zusammenfassung."""
        self._ablauf(PLANKLASSE, _nackt(wechsel), [{"schulklassendossier": [_nackt(klasse)]}])

    def _ablauf(self, aktion: tuple[str, str], objekt: str, schritte: list[dict[str, Any]]) -> None:
        """Assistenten mit bekannten Schritten durchlaufen. Zeigt CMI einen anderen Schritt als aufgezeichnet, bricht
        der Ablauf ab. Ablehnungen kommen mit HTTP 200: CMI bleibt dann im selben Schritt."""
        kontext = {"contextId": aktion[1], "actionId": aktion[0], "actionArguments": objekt}
        d = ausgehend.objekt(self._senden("POST", "core/Menu/ExecuteAction", json=kontext).json())
        zustand: dict[str, Any] = {}
        for index, felder in enumerate(schritte):
            w = d.get("wizard")
            offen = len(w.get("steps") or []) if isinstance(w, dict) else 0
            if offen <= index or any(f not in str(w) for f in felder):
                raise CMIFehler(409, f"Der Assistent von CMI zeigt nicht den erwarteten Schritt {index + 1}, "
                                     "nichts gespeichert")
            zustand.update(felder)
            d = ausgehend.objekt(self._senden("POST", "core/Menu/ExecuteAction",
                                              json={**kontext, "state": zustand, "stepIndex": index}).json())
            if d.get("progressInfoToken") and index < len(schritte) - 1:
                raise CMIFehler(502, "CMI hat früher gespeichert als erwartet, bitte in CMI nachsehen")
        if not d.get("progressInfoToken"):
            raise CMIFehler(409, "CMI hat den letzten Schritt abgelehnt")
        self._abwarten(d["progressInfoToken"], aktion[1])

    def auschecken(self, guid: str) -> None:
        """Entfällt: Die Oberfläche lädt eine neue Version in einem Aufruf hoch."""

    def einchecken(self, guid: str, dateiname: str, inhalt: bytes, kommentar: str = "") -> None:
        self._senden("POST", "core/Dokument/AddNewVersion", params={"objGuid": guid},
                     files={"file": (dateiname, inhalt)})


# ------------------------------------------------------------------------------------------------- Hilfen
def _entitaeten(d: Any) -> list[dict]:
    e = d.get("entities") if isinstance(d, dict) else d
    if isinstance(e, dict):
        e = list(e.values())
    return [x for x in e or [] if isinstance(x, dict)]


def _normal(e: dict) -> dict:
    """Objekt der Oberfläche mit den Feldnamen des Connectors."""
    aus = dict(e)
    if "pLZ" in aus:
        aus["plz"] = aus.pop("pLZ")
    return aus


def _normalwert(v: Any) -> Any:
    if isinstance(v, dict):
        return guid_von(v) or v.get("text") or v.get("value")
    if isinstance(v, list):
        return sorted(str(guid_von(x) or x) for x in v)
    return v or None


def _aenderung(alt: Any, neu: Any) -> Any:
    """Wert für ``InsertOrUpdate``: Verweislisten als Unterschied, Auswahlfelder als ``{"value": …}``."""
    if isinstance(neu, list) or isinstance(alt, list):
        a, n = {str(guid_von(x) or x) for x in alt or []}, {str(guid_von(x) or x) for x in neu or []}
        return {"added": sorted(n - a), "removed": sorted(a - n)}
    if isinstance(neu, dict) and neu.get("guid"):
        a = guid_von(alt)
        return {"added": [neu["guid"]], "removed": [a] if a else []}
    if neu is None and isinstance(alt, dict) and "value" in alt:
        return {"value": None}
    return neu


def _nackt(guid: Any) -> str:
    return str(guid).replace("-", "").lower()


def _passt(e: dict, tentaql: str) -> bool:
    """Prüft die einfachen Gleichheiten einer Abfrage, soweit das Feld in der Antwort steht."""
    for feld, wert in re.findall(r'([A-Za-z][\w.]*)\["([^"]*)"\]', tentaql):
        if feld.endswith(".guid"):  # Verweis, z. B. «schuljahr.guid»
            ist = guid_von(e.get(feld[:-5]))
            if ist and _nackt(ist) != _nackt(wert):
                return False
            continue
        ist = e.get("plz" if feld == "pLZ" else feld)
        if feld == "typeName" or ist in (None, "") or isinstance(ist, (dict, list)):
            continue
        if " ".join(re.sub(r'["\[\]\\]', " ", str(ist)).split()).lower() != " ".join(wert.split()).lower():
            return False
    return True


def _assistentenwert(v: Any) -> Any:
    if isinstance(v, dict) and v.get("guid"):
        return [v["guid"]]
    if isinstance(v, list):
        return [guid_von(x) or x for x in v]
    if isinstance(v, str) and re.match(r"^\d{4}-\d{2}-\d{2}", v):
        return f"{v[8:10]}.{v[5:7]}.{v[:4]}"
    return v


def _vorlage_waehlen(wizard: dict, vorlage: str) -> dict[str, Any]:
    """Im ersten Schritt die Erstellungsoption mit diesem Vorlagenpfad wählen, falls der Assistent sie anbietet."""
    offen: list[tuple[str | None, Any]] = [(None, wizard)]
    while offen:
        name, x = offen.pop()
        if isinstance(x, dict):
            schluessel = x.get("key") or x.get("name") or name
            for o in x.get("options") or [] if isinstance(x.get("options"), list) else []:
                if isinstance(o, dict) and vorlage in str(o) and schluessel:
                    return {str(schluessel): o.get("value") or o.get("key") or o.get("id")}
            offen += list(x.items())
        elif isinstance(x, list):
            offen += [(name, y) for y in x]
    return {}


def _guid_suchen(r: httpx.Response) -> str:
    """GUID des neuen Objekts aus der Antwort (Form nicht dokumentiert): Feld ``guid`` zuerst, sonst die erste GUID."""
    m = re.search(r'"(?:guid|objGuid|objectGuid)"\s*:\s*"(' + GUID.pattern + ')"', r.text, re.I) or _GUID_LANG.search(r.text)
    if not m:
        raise CMIFehler(502, "CMI hat keine GUID zurückgegeben, bitte in CMI nachsehen")
    return m.group(1) if m.re.groups else m.group(0)


# ------------------------------------------------------------------------------------------------- Dienst
def client_aus_sitzung(s: Sitzung, transport: httpx.BaseTransport | None = None) -> CMIClient:
    """Client für die angemeldete Person: Web-Anmeldung bzw. Token der Oberfläche oder offizielle API."""
    if s.art in ("web", "web_token"):
        mandant = s.wert("MANDANT").strip().lower()
        if not MANDANT.match(mandant):
            raise AnmeldungFehlgeschlagen("Mandant ungültig (Teil vor .cmicloud.ch, z. B. «schule»)")
        api = s.wert("WEB_API") or f"https://proxy{DOMAIN}/{mandant}/webapiprivate/api"
        c = CMIWebClient(CMIConfig(base_url=api, mandant=mandant, token=s.wert("TOKEN")), transport)
        if s.wert("TOKEN_BIS"):
            c.gueltig_bis(float(s.wert("TOKEN_BIS")))
        return c
    return CMIClient(CMIConfig(mandant=s.wert("MANDANT"), token=s.wert("TOKEN"), client_id=s.wert("CLIENT_ID"),
                               entra_tenant_id=s.wert("ENTRA_TENANT_ID"), client_secret=s.wert("CLIENT_SECRET")),
                     transport)
