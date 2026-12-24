"""Anmeldung bei den Fremdsystemen: je Connector die Wege, die Felder dafür und was beim Anmelden geschieht.

Ein **transparenter Login** (Escola, CMI, SL-Planer) reicht Benutzername und Passwort einmal an das Fremdsystem weiter
und vergisst sie. Übrig bleibt nur dessen Sitzung. Wo es eine offizielle API gibt, meldet die Person deren Zugang an
(z. B. Client-ID und Client-Secret); diesen braucht der Dienst bis zum Ende der Sitzung, um Zugriffstoken zu erneuern.

Neuer Connector: hier einen Eintrag in ``CONNECTORS`` ergänzen, Basisdienste in ``basis.py``.
"""
from __future__ import annotations

import importlib
import os
import re
import unicodedata
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import httpx

from shared.ausgehend import ZielGesperrt
from shared.sitzung import RECHTE, Sitzung, mit

from . import microsoft


class AnmeldeFehler(RuntimeError):
    """Anmeldung nicht möglich; der Text ist für die Person am Formular bestimmt."""

    def __init__(self, text: str, status: int = 401):
        super().__init__(text)
        self.status = status


@dataclass(frozen=True)
class Feld:
    name: str
    label: str
    typ: str = "text"  # text | password | url | select
    pflicht: bool = True
    vorgabe: str = ""
    hilfe: str = ""
    beispiel: str = ""
    muster: str = ""
    auswahl: tuple[tuple[str, str], ...] = ()
    einstellung: str = ""  # Name der Einstellung der API (<PRÄFIX>NAME); leer = gleich wie ``name``

    def beschreibung(self) -> dict[str, Any]:
        d: dict[str, Any] = {"name": self.name, "label": self.label, "typ": self.typ, "pflicht": self.pflicht}
        for k in ("vorgabe", "hilfe", "beispiel"):
            if getattr(self, k):
                d[k] = getattr(self, k)
        if self.auswahl:
            d["auswahl"] = [{"wert": w, "label": t} for w, t in self.auswahl]
        return d


Ergebnis = dict[str, Any]


@dataclass(frozen=True)
class Art:
    """Ein Anmeldeweg. ``anmelden`` läuft mit gesetzter Sitzung und ergänzt sie um Client bzw. Token."""
    id: str
    titel: str
    felder: tuple[Feld, ...] = ()
    anmelden: Callable[[Sitzung], Ergebnis] = lambda s: {"status": "angemeldet"}
    hinweis: str = ""
    abmelden: Callable[[Sitzung], None] | None = None
    halten: Callable[[Sitzung], bool] | None = None
    zwei_faktor: bool = False
    basisdienste: bool = True  # False: nur der erweiterte Modus bringt etwas
    verfuegbar: Callable[[], bool] = lambda: True  # False: hier nicht eingerichtet, wird nicht angeboten


@dataclass(frozen=True)
class Connector:
    name: str
    arten: tuple[Art, ...]
    rechte: tuple[str, ...] = ()
    hinweis: str = ""

    @property
    def wege(self) -> tuple[Art, ...]:
        return tuple(a for a in self.arten if a.verfuegbar())


# Transport der Fremdsysteme für Tests ohne Netzwerk (Name des Connectors → Transport)
TRANSPORT: dict[str, httpx.BaseTransport] = {}


# ----------------------------------------------------------------------------------------------- Eingaben
def _freigaben() -> frozenset[str]:
    """Freigegebene Schulen aus ``DIENST_FREIGABEN``, z. B. ``www.schule.example,cmi:schule,lmvz`` (``freigegeben``)."""
    return frozenset(h.strip().casefold() for h in os.environ.get("DIENST_FREIGABEN", "").split(",") if h.strip())


def freigegeben(connector: str, art: Art, werte: Mapping[str, str]) -> bool:
    """Ist die Schule, bei der sich jemand anmeldet, hier zugelassen? Ohne Eintrag ist niemand zugelassen.

    Ein Eintrag ist der Name eines Servers (``.name`` für alle Unternamen), ``<system>:<Kennung>`` mit Mandant, Site,
    Tenant-ID, Kundennummer oder Client-ID, ``<system>`` für ein ganzes System oder ``*`` für alles (nur lokal).
    Systeme ohne Personendaten und Anmeldewege ohne Angaben brauchen keine Freigabe."""
    if connector in OHNE_PERSONENDATEN or not art.felder:
        return True
    liste = _freigaben()
    if liste & {"*", connector}:
        return True
    host = (urlsplit(werte.get("base_url", "")).hostname or "") if any(f.typ == "url" for f in art.felder) else ""
    if host:
        return any(host == h or (h.startswith(".") and host.endswith(h)) for h in liste)
    kennung = next((werte[n] for n in ("mandant", "seite", "tenant_id", "kunde", "client_id") if werte.get(n)), "")
    return bool(kennung) and f"{connector}:{kennung}".casefold() in liste


def _hostname(host: str) -> bool:
    """Öffentlicher Name aus mindestens zwei Teilen, keine IP-Adresse. Teil für Teil, damit die Prüfung linear bleibt."""
    teile = host.split(".") if len(host) <= 253 else []
    return len(teile) > 1 and re.fullmatch(r"[a-z][a-z0-9-]{1,62}", teile[-1]) is not None \
        and all(re.fullmatch(r"[a-z0-9-]{1,63}", t) and t[0] != "-" and t[-1] != "-" for t in teile)


def adresse(wert: str, label: str = "Adresse") -> str:
    """Prüft eine Adresse aus dem Formular und gibt sie ohne Schrägstrich am Ende zurück."""
    wert = wert.strip()
    if "://" not in wert:
        wert = "https://" + wert
    try:
        t = urlsplit(wert)
        port = t.port
    except ValueError:
        raise AnmeldeFehler(f"{label} ist ungültig", 400) from None
    host = (t.hostname or "").rstrip(".")
    if t.scheme != "https":
        raise AnmeldeFehler(f"{label} muss mit https:// beginnen", 400)
    if t.username or t.password or port not in (None, 443) or t.query or t.fragment or re.search(r"\s", wert) \
            or not _hostname(host) or ".." in t.path:
        raise AnmeldeFehler(f"{label} ist ungültig", 400)
    return f"https://{host}{t.path.rstrip('/')}"


def _werte(art: Art, zugang: Mapping[str, Any]) -> dict[str, str]:
    bekannt = {f.name: f for f in art.felder}
    fremd = sorted(set(zugang) - set(bekannt))
    if fremd:
        raise AnmeldeFehler("Unbekannte Angaben: " + ", ".join(n[:40] for n in fremd[:5]), 400)
    aus: dict[str, str] = {}
    for f in art.felder:
        roh = zugang.get(f.name)
        if roh is not None and not isinstance(roh, (str, int)):
            raise AnmeldeFehler(f"{f.label}: Text erwartet", 400)
        wert = str(roh) if roh is not None else ""
        if f.typ != "password":
            wert = wert.strip()
        wert = wert or f.vorgabe
        if not wert:
            if f.pflicht:
                raise AnmeldeFehler(f"{f.label} fehlt", 400)
            continue
        if len(wert) > 8000 or re.search(r"[\x00-\x1f\x7f]", wert):
            raise AnmeldeFehler(f"{f.label} ist ungültig", 400)
        if f.typ == "url":
            wert = adresse(wert, f.label)
        if f.auswahl and wert not in {w for w, _ in f.auswahl}:
            raise AnmeldeFehler(f"{f.label}: unbekannte Auswahl", 400)
        if f.muster and not re.fullmatch(f.muster, wert):
            raise AnmeldeFehler(f"{f.label} ist ungültig" + (f" ({f.hilfe})" if f.hilfe else ""), 400)
        aus[f.einstellung or f.name] = wert
    return aus


# ----------------------------------------------------------------------------------------------- Durchreiche-APIs
def _fremd(probe: str = "", host: str | None = None) -> Callable[[Sitzung], Ergebnis]:
    """Anmeldung für APIs aus dem Baukasten ``shared/fremd_api.py``: Token holen oder ``probe`` lesen."""

    def anmelden(s: Sitzung) -> Ergebnis:
        from shared.fremd_api import AnmeldungFehlt, FremdClient

        modul = importlib.import_module(f"{s.connector}_api.app")
        c = FremdClient(modul.fa.verbindung(), modul.fa.log, TRANSPORT.get(s.connector) or modul.fa.transport)
        s.setzen("fremd", c)
        fehlt = c.v.fehlend()
        if fehlt:
            raise AnmeldeFehler("Es fehlen Angaben: " + ", ".join(n.lower() for n in fehlt), 400)
        try:
            c.anmeldung_pruefen()
        except AnmeldungFehlt:
            raise AnmeldeFehler("Das Fremdsystem lehnt die Angaben ab") from None
        if not probe:
            return {"status": "angemeldet", "geprueft": c.v.anmeldung.art in ("client_credentials", "passwort", "keine")}
        r = c.aufruf("GET", probe, probe, host)
        if r.status_code in (401, 403):
            raise AnmeldeFehler("Das Fremdsystem lehnt die Angaben ab")
        return {"status": "angemeldet", "geprueft": r.status_code < 300}

    return anmelden


# ----------------------------------------------------------------------------------------------- Escola
ESCOLA_SEK = "https://www.sekbuelach.ch"


def _schuleinheiten(text: str) -> dict[int, str]:
    aus = {}
    for teil in text.split(","):
        nr, _, name = teil.partition(":")
        if nr.strip().isdigit() and name.strip():
            aus[int(nr)] = name.strip()
    if not aus:
        raise AnmeldeFehler("Schuleinheiten: erwartet wird «1:Name, 2:Name»", 400)
    return aus


def _escola(s: Sitzung) -> Ergebnis:
    from escola_api import auth
    from escola_api.client import EscolaClient, EscolaConfig

    basis = s.wert("BASE_URL")
    vorgabe = "1:Hinterbirch,2:Mettmenriet" if basis == ESCOLA_SEK else "1:Schule"
    cfg = EscolaConfig(base_url=basis + "/", schuleinheiten=_schuleinheiten(s.wert("SCHULEINHEITEN") or vorgabe))
    c = EscolaClient(cfg, transport=TRANSPORT.get("escola"))
    c.SCHULMAIL_DOMAIN = s.wert("SCHULMAIL_DOMAIN") or (urlsplit(basis).hostname or "").removeprefix("www.")
    s.setzen("client", c)
    try:
        r = auth.login_schritt1(c, s.wert("BENUTZER"), s.wert("PASSWORT"))
    except auth.LoginFehler as e:
        raise AnmeldeFehler(str(e)) from None
    finally:
        s.zugang_vergessen("BENUTZER", "PASSWORT")
    if r["status"] not in ("angemeldet", "2fa_erforderlich"):
        raise AnmeldeFehler(str(r.get("meldung") or "Escola verlangt einen Schritt im Browser"), 409)
    return r


def _escola_client(s: Sitzung) -> Any:
    def fehlt() -> Any:
        raise AnmeldeFehler("Nicht bei Escola angemeldet")
    return s.objekt("client", fehlt)


def _escola_abmelden(s: Sitzung) -> None:
    from escola_api import auth
    auth.logout(_escola_client(s))


def _escola_halten(s: Sitzung) -> bool:
    from escola_api import auth
    return auth.keep_alive(_escola_client(s))


def zwei_faktor(s: Sitzung, schritt: str, wert: str = "") -> Ergebnis:
    """Zweiter Schritt der Anmeldung (nur Escola): ``code``, ``methode``, ``erneut``, ``app``, ``app_status``."""
    from escola_api import auth

    if s.connector != "escola" or s.status != "2fa_erforderlich":
        raise AnmeldeFehler("Diese Sitzung wartet auf keinen zweiten Schritt", 409)
    c = _escola_client(s)
    with mit(s):
        try:
            if schritt == "code":
                r = auth.zwei_faktor_code(c, wert)
            elif schritt == "methode":
                auth.zwei_faktor_methode(c, wert)
                r = {"status": "2fa_erforderlich", "methode": wert}
            elif schritt == "erneut":
                r = {**auth.zwei_faktor_erneut(c), "status": "2fa_erforderlich"}
            elif schritt == "app":
                anfrage = auth.app_anfrage(c)
                s.setzen("app_token", str(anfrage.get("token") or ""))  # bleibt im Dienst
                r = {"status": "2fa_erforderlich", "methode": "escola-app"}
            else:
                token = s.objekt("app_token", str)
                if not token:
                    raise AnmeldeFehler("Zuerst die Bestätigung in der App anfordern", 409)
                antwort = auth.app_status(c, token)
                r = {"status": "angemeldet" if antwort.get("status") == "angemeldet" else "2fa_erforderlich"}
        except auth.LoginFehler as e:
            raise AnmeldeFehler(str(e)) from None
        except httpx.HTTPError as e:
            raise _nicht_erreichbar(e) from None
    if r.get("status") == "angemeldet":
        s.status = "angemeldet"
    return r


# ----------------------------------------------------------------------------------------------- CMI
CMI_EINSTELLUNGEN = tuple(Feld(n.lower(), l, pflicht=False, hilfe=h, einstellung=n) for n, l, h in (
    ("DOSSIER_SCHUELER_VORLAGE", "Vorlage Schülerdossier", "Pfad der Dossiervorlage in CMI"),
    ("DOSSIER_PERSONAL_VORLAGE", "Vorlage Personaldossier", "Pfad der Dossiervorlage in CMI"),
    ("DOSSIER_KLASSE_VORLAGEN", "Vorlagen Klassendossier", "Standort=Pfad;Standort=Pfad"),
    ("DOSSIER_EIGNER", "Eigner neuer Dossiers", "GUID in CMI"),
))
MANDANT = Feld("mandant", "Mandant", beispiel="schule", hilfe="Teil vor .cmicloud.ch",
               muster=r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38}[A-Za-z0-9])?")


def _cmi_web(s: Sitzung) -> Ergebnis:
    from cmi_api import web

    try:
        token, bis, api = web.anmelden(s.wert("MANDANT"), s.wert("BENUTZER"), s.wert("PASSWORT"), TRANSPORT.get("cmi"))
    except web.AnmeldungFehlgeschlagen as e:
        raise AnmeldeFehler(str(e)) from None
    finally:
        s.zugang_vergessen("BENUTZER", "PASSWORT")
    s.werte_setzen(TOKEN=token, TOKEN_BIS=str(bis), WEB_API=api)
    s.setzen("client", web.client_aus_sitzung(s, TRANSPORT.get("cmi")))
    s.zugang_vergessen("TOKEN")  # steckt im Client
    return {"status": "angemeldet", "fremd_gueltig_bis": int(bis)}


def _cmi_api(s: Sitzung) -> Ergebnis:
    from cmi_api import client as cc
    from cmi_api import web

    c = web.client_aus_sitzung(s, TRANSPORT.get("cmi"))
    s.setzen("client", c)
    if not c.konfiguriert:
        raise AnmeldeFehler("Es fehlen Angaben für die Anmeldung", 400)
    try:
        c.mandanten()
    except cc.SessionAbgelaufen:
        raise AnmeldeFehler("CMI lehnt die Angaben ab") from None
    except (cc.CMIFehler, cc.NichtGefunden):
        return {"status": "angemeldet", "geprueft": False}
    return {"status": "angemeldet", "geprueft": s.art != "web_token"}


# ----------------------------------------------------------------------------------------------- SL-Planer
def _slplaner_web(s: Sitzung) -> Ergebnis:
    from slplaner_api import web

    try:
        c = web.anmelden(s.wert("BENUTZER"), s.wert("PASSWORT"), s.wert("BASE_URL"), TRANSPORT.get("slplaner"))
    except web.AnmeldungFehlgeschlagen as e:
        raise AnmeldeFehler(str(e)) from None
    finally:
        s.zugang_vergessen("BENUTZER", "PASSWORT")
    s.setzen("client", c)
    return {"status": "angemeldet"}


def _slplaner_token(s: Sitzung) -> Ergebnis:
    from slplaner_api import app, client as sc

    c = sc.SLPlanerClient(app.config_aus_sitzung(s), TRANSPORT.get("slplaner"))
    s.setzen("client", c)
    try:
        c.liste("/einheiten")
    except sc.SessionAbgelaufen:
        raise AnmeldeFehler("SL-Planer lehnt das Token ab") from None
    except (sc.NichtGefunden, RuntimeError, ValueError, httpx.HTTPStatusError):
        return {"status": "angemeldet", "geprueft": False}
    return {"status": "angemeldet", "geprueft": True}


# ----------------------------------------------------------------------------------------------- Deepsign
def _deepsign(s: Sitzung) -> Ergebnis:
    from deepsign_api import app, client as dc
    from shared.fremd_api import FremdClient

    c = dc.DeepsignClient(app.config_aus_env(), TRANSPORT.get("deepsign"))
    s.setzen("client", c)
    s.setzen("fremd", FremdClient(app.direkt.verbindung(), app.log, TRANSPORT.get("deepsign")))
    try:
        c.anmeldung_pruefen()
    except dc.AnmeldungFehlt:
        raise AnmeldeFehler("Deepsign lehnt die Angaben ab") from None
    return {"status": "angemeldet", "geprueft": True}


# ----------------------------------------------------------------------------------------------- ePost
def _epost(s: Sitzung) -> Ergebnis:
    """Ohne Mandant und Firma: bei ePost nachsehen. Gibt es genau eine Möglichkeit, gilt sie; sonst nennt die Meldung alle."""
    if not (s.wert("MANDANT") and s.wert("FIRMA")):
        from epost_api import ablaeufe, app
        from shared.fremd_api import FremdClient

        c = FremdClient(app.fa.verbindung(), app.fa.log, TRANSPORT.get("epost") or app.fa.transport)
        try:
            alle = ablaeufe.mandanten(c)
        except ablaeufe.Abgelehnt as e:
            raise AnmeldeFehler(str(e)) from None
        finally:
            c.close()
        passend = [m for m in alle if all(s.wert(f) in ("", m[k]) for f, k in (("MANDANT", "tenant_id"), ("FIRMA", "company_id")))]
        if not passend:
            raise AnmeldeFehler("Dieses Konto hat bei ePost keinen passenden Mandanten", 400)
        if len(passend) > 1:
            namen = "; ".join(f"{m['company_name']}: Mandant {m['tenant_id']}, Firma {m['company_id']}" for m in passend[:20])
            raise AnmeldeFehler(f"Das Konto hat mehrere Mandanten. Bitte einen eintragen: {namen}", 409)
        s.werte_setzen(MANDANT=passend[0]["tenant_id"], FIRMA=passend[0]["company_id"])
    return _fremd()(s)


# ----------------------------------------------------------------------------------------------- Microsoft-Konto
def _microsoft(s: Sitzung) -> Ergebnis:
    try:
        return microsoft.beginnen(s)
    except microsoft.Abgelehnt as e:
        raise AnmeldeFehler(str(e), e.status) from None


def weiterleitung(s: Sitzung, code: str, zustand: str) -> None:
    """Rückkehr von Microsoft: Code einlösen, danach die Freigabe des Mandanten prüfen (vorher ist er nicht bekannt)."""
    if s.connector != "entra" or s.art != "microsoft":
        raise AnmeldeFehler("Diese Sitzung wartet auf keine Anmeldung bei Microsoft", 409)
    app = next(a for a in CONNECTORS["entra"].arten if a.id == "app")
    try:
        with mit(s):
            microsoft.abschliessen(s, code, zustand, lambda tid: freigegeben("entra", app, {"tenant_id": tid}),
                                   TRANSPORT.get("entra"))
    except microsoft.Abgelehnt as e:
        raise AnmeldeFehler(str(e), e.status) from None
    except httpx.HTTPError as e:
        raise _nicht_erreichbar(e) from None


# ----------------------------------------------------------------------------------------------- Verzeichnis
BENUTZER = Feld("benutzer", "Benutzername")
PASSWORT = Feld("passwort", "Passwort", "password")
CLIENT_ID = Feld("client_id", "Client-ID")
CLIENT_SECRET = Feld("client_secret", "Client-Secret", "password")
OHNE = Art("ohne", "Ohne Anmeldung", hinweis="Öffentliche Daten, keine Anmeldung nötig.")
_VERGESSEN = "Benutzername und Passwort gehen einmal an {} und werden danach verworfen."
_BEHALTEN = "Die Angaben bleiben bis zum Ende der Sitzung im Arbeitsspeicher, um das Zugriffstoken zu erneuern."
GUID = r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}"

# Vor der DSFA (#301) nur diese Systeme öffentlich (Entscheid 23.12.2026); mehr mit ``DIENST_CONNECTORS``
OHNE_PERSONENDATEN = ("sbb", "schulferien", "geoadmin", "glossary")

CONNECTORS: dict[str, Connector] = {c.name: c for c in (
    Connector("escola", (
        Art("web", "Mit dem Escola-Konto", (
            Feld("base_url", "Adresse der Schule", "url", beispiel="https://www.schule.example", hilfe="Adresse vor «/escola/login»"),
            BENUTZER, PASSWORT,
            Feld("schuleinheiten", "Schuleinheiten", pflicht=False, beispiel="1:Hinterbirch, 2:Mettmenriet",
                 hilfe="nur bei anderen Schulen: Nummer:Name, mehrere mit Komma"),
            Feld("schulmail_domain", "Domain der Schulmail", pflicht=False, beispiel="schule.example",
                 muster=r"[A-Za-z0-9.-]{3,100}", hilfe="nur bei anderen Schulen")),
            _escola, _VERGESSEN.format("Escola"), _escola_abmelden, _escola_halten, zwei_faktor=True),),
        ("dokumente", "schreiben", "loeschen", "schuetzenswert"),
        "Mit Zwei-Faktor-Anmeldung. Es gilt, was das Konto in Escola darf."),
    Connector("cmi", (
        Art("web", "Mit dem CMI-Konto", (MANDANT, BENUTZER, PASSWORT, *CMI_EINSTELLUNGEN), _cmi_web,
            _VERGESSEN.format("CMI") + " Verwendet die interne Schnittstelle der Weboberfläche; noch nicht live geprüft."),
        Art("app", "Offizielle CMI-API", (
            MANDANT, Feld("entra_tenant_id", "Entra-Mandant (ID)", muster=GUID), CLIENT_ID, CLIENT_SECRET,
            *CMI_EINSTELLUNGEN), _cmi_api, "App-Registrierung in Entra mit Freigabe durch CMI. " + _BEHALTEN),
        Art("token", "Zugriffstoken der CMI-API", (MANDANT, Feld("token", "Zugriffstoken", "password"),
                                                   *CMI_EINSTELLUNGEN), _cmi_api),
        Art("web_token", "Zugriffstoken der Weboberfläche", (MANDANT, Feld("token", "Zugriffstoken", "password"),
                                                             *CMI_EINSTELLUNGEN), _cmi_api,
            "Für Konten, die sich nur über Microsoft anmelden können.")),
        ("dokumente", "schreiben", "schuetzenswert"), "Gelöscht wird in CMI nie."),
    Connector("slplaner", (
        Art("web", "Mit dem SL-Planer-Konto", (
            Feld("base_url", "Adresse", "url", vorgabe="https://slplaner.ch"), BENUTZER, PASSWORT), _slplaner_web,
            _VERGESSEN.format("den SL-Planer") + " Noch nicht live geprüft."),
        Art("token", "Mit API-Token", (Feld("base_url", "Adresse der API", "url"),
                                       Feld("token", "Token", "password")), _slplaner_token)),
        ("schuetzenswert",), "Nur lesend."),
    Connector("deepsign", (
        Art("api", "Deepsign-API", (CLIENT_ID, CLIENT_SECRET, BENUTZER, PASSWORT,
                                    Feld("absender", "Absender in Einladungen", pflicht=False)), _deepsign, _BEHALTEN),),
        ("dokumente", "schreiben", "loeschen", "versand")),
    Connector("epost", (
        Art("api", "ePost-API", (
            Feld("umgebung", "Umgebung", "select", vorgabe="https://api-test.klara-epost.tech", einstellung="base_url",
                 auswahl=(("https://api-test.klara-epost.tech", "Test"), ("https://api.epost.ch", "Produktion"))),
            BENUTZER, PASSWORT,
            Feld("mandant", "Mandant (tenant_id)", pflicht=False, hilfe="leer = der Dienst fragt ePost"),
            Feld("firma", "Firma (company_id)", pflicht=False, hilfe="leer = der Dienst fragt ePost")),
            _epost, _BEHALTEN),
        Art("schluessel", "ePost mit API-Schlüssel", (
            Feld("umgebung", "Umgebung", "select", vorgabe="https://api-test.klara-epost.tech", einstellung="base_url",
                 auswahl=(("https://api-test.klara-epost.tech", "Test"), ("https://api.epost.ch", "Produktion"))),
            Feld("api_schluessel", "API-Schlüssel", "password")), _fremd("/epost/v2/letters/inbox/count"))),
        ("dokumente", "schreiben", "loeschen", "versand", "schuetzenswert")),
    Connector("clicktime", (
        Art("api", "ClickTime-API", (Feld("kunde", "Kundennummer", muster=r"[A-Za-z0-9_-]{1,40}"), CLIENT_ID,
                                     CLIENT_SECRET), _fremd(), _BEHALTEN),), ("schreiben", "loeschen")),
    Connector("entra", (
        Art("app", "App-Registrierung (Microsoft Graph)", (
            Feld("tenant_id", "Mandant (Tenant-ID)", muster=GUID), CLIENT_ID, CLIENT_SECRET), _fremd(),
            "Anwendungsberechtigungen in Entra, z. B. User.Read.All. " + _BEHALTEN),
        Art("microsoft", "Mit dem Microsoft-Konto", (), _microsoft,
            "Das Passwort bleibt bei Microsoft. Hier liegen nur Zugriffstoken, bis zum Ende der Sitzung im Arbeitsspeicher.",
            verfuegbar=lambda: microsoft.einrichtung() is not None)),
        ("dokumente", "schreiben", "loeschen", "versand", "schuetzenswert")),
    Connector("jamf", (
        Art("api", "API-Rolle in Jamf Pro", (Feld("base_url", "Adresse", "url", beispiel="https://schule.jamfcloud.com"),
                                             CLIENT_ID, CLIENT_SECRET), _fremd(), _BEHALTEN),),
        ("dokumente", "schreiben", "loeschen", "versand", "schuetzenswert")),
    Connector("inventory360", (
        Art("token", "API-Token", (Feld("base_url", "Adresse", "url"), Feld("token", "Token", "password")),
            _fremd("/api/2.0/status")),), ("dokumente", "schreiben", "loeschen")),
    Connector("lmvz", (
        Art("token", "LMVZ Digital mit Zugriffstoken", (Feld("digital_token", "Zugriffstoken", "password"),), _fremd(),
            "Inoffizielle Schnittstelle aus einer Aufzeichnung (Oktober 2026)."),
        Art("ohne", "Nur öffentlicher Shop", (), _fremd(), "Nur die Artikelseiten, im erweiterten Modus.", basisdienste=False)), ("schreiben",)),
    Connector("ida", (
        Art("token", "IDA mit Zugriffstoken", (Feld("base_url", "Adresse", "url"), Feld("token", "Token", "password")),
            _fremd("/up"), "IDA bietet die meisten Endpunkte noch nicht an."),), ("schreiben",)),
    Connector("confluence", (
        Art("token", "Atlassian-Konto mit API-Token", (
            Feld("seite", "Name der Site", muster=r"[A-Za-z0-9][A-Za-z0-9-]{0,62}", beispiel="schule",
                 hilfe="Teil vor .atlassian.net"),
            Feld("benutzer", "E-Mail des Atlassian-Kontos"), Feld("token", "API-Token", "password")),
            _fremd("/wiki/rest/api/user/current"), "API-Token ohne Scopes, im Atlassian-Konto unter «Sicherheit» erstellen."),),
        ("dokumente", "schreiben", "loeschen", "versand", "schuetzenswert")),
    Connector("glossary", (
        OHNE, Art("token", "Mit Servicekonto", (Feld("token", "Token", "password"),), _fremd("/api/v1/service/whoami"),
                  "Nur nötig, um Begriffe vorzuschlagen.")), ("schreiben", "loeschen")),
    Connector("sbb", (OHNE,)),
    Connector("schulferien", (OHNE,)),
    Connector("geoadmin", (OHNE,)),
)}


def _nicht_erreichbar(e: httpx.HTTPError) -> AnmeldeFehler:
    if isinstance(e, ZielGesperrt):
        return AnmeldeFehler("Diese Adresse ist nicht erlaubt", 400)
    return AnmeldeFehler("Das Fremdsystem ist zurzeit nicht erreichbar", 502)


def konto(connector: str, art_id: str | None, zugang: Mapping[str, Any]) -> str:
    """Kennung des Kontos für die Bremse: Connector, Server und Benutzername, unabhängig von der Schreibweise. Andere
    Angaben (z. B. Firma oder Vorlagen) zählen nicht, sonst liesse sich die Bremse mit ihnen umgehen. Leer bei
    Anmeldewegen ohne Konto (Token): Zufällige Token lassen sich nicht erraten, und eine Sperre träfe alle am Server."""
    c = CONNECTORS.get(connector)
    art = next((a for a in c.arten if a.id == (art_id or c.arten[0].id)), None) if c else None
    if art is None:
        return ""
    felder = {f.name: f for f in art.felder}
    name = next((n for n in ("benutzer", "client_id") if n in felder), "")
    if not name:
        return ""

    def norm(n: str) -> str:
        f = felder[n]
        wert = str(zugang.get(n) or f.vorgabe).strip()
        if f.typ == "url":
            try:
                wert = urlsplit(adresse(wert)).hostname or ""
            except AnmeldeFehler:
                pass  # die Anmeldung weist die Adresse ohnehin ab
        return " ".join(unicodedata.normalize("NFKC", wert).casefold().split())

    ziele = ("base_url", "umgebung", "seite", "tenant_id", "kunde", *(("mandant",) if connector == "cmi" else ()))
    return "\n".join([connector, *(norm(n) for n in ziele if n in felder), norm(name)])


def anmelden(connector: str, art_id: str | None, zugang: Mapping[str, Any], rechte: list[str],
             modus: str) -> tuple[Sitzung, Art, Ergebnis]:
    """Meldet an und gibt Sitzung, Anmeldeweg und Ergebnis zurück. Bei einem Fehler bleibt nichts übrig."""
    c = CONNECTORS.get(connector)
    if c is None:
        raise AnmeldeFehler("Diesen Connector gibt es nicht", 404)
    art = next((a for a in c.wege if a.id == art_id), None) if art_id else c.arten[0]
    if art is None:
        raise AnmeldeFehler("Diesen Anmeldeweg gibt es nicht: " + ", ".join(a.id for a in c.wege), 400)
    unpassend = sorted(set(rechte) - set(c.rechte))
    if unpassend:
        raise AnmeldeFehler("Rechte, die dieser Connector nicht kennt: "
                            + ", ".join(r[:40] for r in unpassend[:5] if r in RECHTE or r.isascii()), 400)
    werte = _werte(art, zugang)
    if not freigegeben(connector, art, werte):
        raise AnmeldeFehler("Diese Schule ist hier noch nicht freigegeben", 403)
    s = Sitzung(connector, art.id, werte, rechte, modus)
    try:
        with mit(s):
            try:
                r = art.anmelden(s)
            except httpx.HTTPError as e:
                raise _nicht_erreichbar(e) from None
    except BaseException:
        s.schliessen()
        raise
    s.status = str(r["status"])
    return s, art, r
