"""Klassenlisten mehrerer Schulen für EduKSX-Registry (#386), nur lesend.

- Feste Liste der Schulen (Kürzel und Adresse) aus ``ESCOLA_SCHULEN``; ein Aufruf nennt nur das Kürzel.
- Eigener Schlüssel ``ESCOLA_LISTEN_API_KEY``. Sitzungen mit Zweck «klassenliste» gelten nur für die Aufrufe hier.
- Je Kind eine Zeile mit den verlangten Spalten aus ``SPALTEN``. Gelesen werden nur die Reiter, die es dafür braucht.
- Personen ohne bestätigtes Sorgerecht werden nicht gelesen, nur gezählt.
- Ganz oder gar nicht: Jeder Fehler bricht ab, nach aussen gehen nur feste Codes (``ListenFehler``).

Escola merkt sich Person und Ansicht in der Sitzung, darum laufen alle Abfragen einer Liste nacheinander. Die Felder zeigt
Escola nur im Bearbeitungsmodus; er wird für die Dauer der Liste eingeschaltet und danach zurückgestellt.
"""
from __future__ import annotations

import datetime as dt
import logging
import os
import re
import threading
import time
from collections.abc import Callable, Iterable
from urllib.parse import urlsplit

import httpx

from . import personen as PP
from .client import EscolaClient, EscolaConfig, SessionAbgelaufen, Zeitlimit

log = logging.getLogger("escola_api.klassenliste")

ZWECK = "klassenliste"
STUFE = 6  # der Zweck ist die Aufnahme in die 1. Sek, andere Stufen gibt es nicht
SITZUNG_SEKUNDEN = 15 * 60
FRIST_SEKUNDEN = 105  # der Abnehmer wartet 120 Sekunden
AUFRAEUM_SEKUNDEN = 8
GLEICHZEITIG = 2  # Abrufe aller Schulen zusammen
PFADE = ("/api/v1/import-lists", "/api/v1/import-lists/classes")

_KUERZEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])")
_platz = threading.BoundedSemaphore(GLEICHZEITIG)


class ListenFehler(Exception):
    """Fester Code für die Antwort; nie Text aus Escola."""

    def __init__(self, status: int, code: str):
        super().__init__(code)
        self.status = status
        self.code = code


# ------------------------------------------------------------------ Schulen
def schulen(roh: str | None = None) -> dict[str, EscolaConfig]:
    """``ESCOLA_SCHULEN``: ``kuerzel=https://adresse/`` mit ``;`` getrennt, optional ``|1:Schulhaus,2:Schulhaus``.
    Ein ungültiger Eintrag fehlt in der Liste; das Protokoll nennt nur seine Stelle."""
    aus: dict[str, EscolaConfig] = {}
    roh = os.getenv("ESCOLA_SCHULEN", "") if roh is None else roh
    for nr, eintrag in enumerate((e.strip() for e in roh.split(";")), 1):
        if not eintrag:
            continue
        kuerzel, _, rest = eintrag.partition("=")
        adresse, _, einheiten = rest.partition("|")
        kuerzel, adresse = kuerzel.strip(), adresse.strip()
        try:
            u = urlsplit(adresse)
            gueltig = (_KUERZEL.fullmatch(kuerzel) and kuerzel not in aus and u.scheme == "https" and u.hostname
                       and u.port in (None, 443) and u.username is None and not u.query and not u.fragment)
            haeuser = {int(k): v.strip() for k, _, v in (t.partition(":") for t in einheiten.split(",") if t.strip())}
        except ValueError:
            gueltig, haeuser = False, {}
        if not gueltig:
            log.error("ESCOLA_SCHULEN: Eintrag %d ist ungültig und wird ausgelassen", nr)
            continue
        aus[kuerzel] = EscolaConfig(base_url=adresse.rstrip("/") + "/", schuleinheiten=haeuser or {1: ""})
    return aus


# ------------------------------------------------------------------ Spalten
# Quelle: (Reiter, Feldnamen in dieser Reihenfolge)
_PERSON: dict[str, tuple[str, tuple[str, ...]]] = {
    "Name": ("name", ("name",)), "Vorname": ("name", ("vorname",)), "Titel": ("name", ("titel",)),
    "Rufname": ("name", ("alternative_first_name",)), "Geschlecht": ("name", ("geschlecht",)),
    "Geburtsdatum": ("personalien", ("geburtstag",)),
    "Strasse": ("privat", ("strasse",)), "PLZ": ("privat", ("private_town_id", "plz")),
    "Ort": ("privat", ("private_town_id", "ort")), "Telefon privat": ("privat", ("telefon",)),
}
_KIND: dict[str, tuple[str, tuple[str, ...]]] = {
    **{"S_" + k: v for k, v in _PERSON.items()},
    "S_AHV-Nummer": ("personalien", ("ahv",)),
    "S_Nationalität": ("personalien", ("nationality_id", "nationalitaet")),
    "S_Erstsprache": ("personalien", ("mothertongue_id", "muttersprache")),
    "S_Umgangssprache": ("personalien", ("colloquial_language_id", "sprache")),
    "S_E-Mail": ("privat", ("email_privat",)), "S_Telefon mobil": ("privat", ("natel",)),
    "S_Land": ("privat", ("private_country_id", "land")),
    "S_Heimatort": ("personalien", ("heimatort",)), "S_Zuzugsdatum": ("personalien", ("arrival_timestamp",)),
    "Eintrittsdatum": ("personalien", ("eintritt",)),
    "Eintritt Kindergarten": ("personalien", ("entry_date_kindergarden",)),
    "Lehrplanstatus": ("additional_fields_2", ("bista_plan_stat",)),
    "Schulort Vorjahr": ("additional_fields_2", ("bista_former_school_location",)),
    "BISTA-Code": ("additional_fields_2", ("specific_bista_school_type",)),
    "ISR": ("additional_fields_2", ("bista_is",)),
    "Notfallnummer 1": ("privat", ("emergency_phone",)), "Notfallperson 1": ("privat", ("emergency_phone_person",)),
    "Notfallnummer 2": ("privat", ("emergency_phone_2",)), "Notfallperson 2": ("privat", ("emergency_phone_2_person",)),
    "Konfession": ("personalien", ("konfession",)), "Bemerkungen": ("personalien", ("bemerkungen",)),
}
# Reiter «Gesundheit & Ernährung»: interne Namen nicht erhoben (Auflage 2291), darum nur über die genaue Beschriftung
_GESUNDHEIT = {
    "Beschwerden": "Körperliche Beschwerden", "Allergien": "Allergien allgemein",
    "Medikamente": "nimmt folgende Medikamente ein", "Ernährungsform": "Ernährungsform",
    "Lebensmittel-Allergien": "Lebensmittel-Allergien", "Bemerkungen Ernährung": "Weitere Bemerkungen (Ernährung)",
}
_BEZUG: dict[str, tuple[str, tuple[str, ...]]] = {
    **_PERSON, "E-Mail": ("privat", ("email_privat",)), "Mobile": ("privat", ("natel",)), "c/o": ("privat", ("care_of",)),
    "Telefon Geschäft": ("geschaeft", ("telefon_g",)), "E-Mail Geschäft": ("geschaeft", ("email",)),
}
_KLP = {"KLP Name": ("name", ("name",)), "KLP Vorname": ("name", ("vorname",)),
        "KLP Telefon": ("geschaeft", ("telefon_g",)), "KLP E-Mail": ("geschaeft", ("email",))}
_KLASSE = ("Escola-ID", "Schulhaus", "Klasse", "Lehrperson", "Stufe")
_BEZIEHUNG = ("Beziehung", "Sorgeberechtigt")
# Im Vertrag mit der Registry, in Escola aber nicht vorhanden: erlaubt, die Antwort nennt sie unter «weggelassen»
_OHNE_QUELLE = ("S_Anrede", "S_Vornamen", "S_Adressart", "S_Herkunftsland", "S_Bildverwendung", "Klassenlehrplan", "Abteilung",
                "Externe Schule", "Schweinefleisch-Verzicht")
_BEZUG_OHNE_QUELLE = ("Anrede", "Vornamen", "Adressart", "Korrespondenzberechtigt")
PLAETZE = ("A", "B")

SPALTEN = frozenset([*_KIND, *_GESUNDHEIT, *_KLP, *_KLASSE, *_OHNE_QUELLE,
                     *(f"{p}_{s}" for p in PLAETZE for s in (*_BEZUG, *_BEZIEHUNG, *_BEZUG_OHNE_QUELLE))])

_LEERE_AUSWAHL = re.compile(r"(kein|keine|anderes?|anderer|andere|nicht definiert|bitte)\b.*|[-–—]*", re.I)


def _wert(f: PP.Feld) -> str:
    if f.typ == "checkbox":
        return "Ja" if f.wert else "Nein"
    if f.typ in ("auswahl", "auswahlknopf"):
        text = (f.text or "").strip()
        return "" if f.typ == "auswahl" and _LEERE_AUSWAHL.fullmatch(text) else text
    return "" if f.wert is None else str(f.wert).strip()


def _plz_ort(spalte: str, f: PP.Feld, wert: str) -> str:
    if f.name != "private_town_id":
        return wert
    m = re.fullmatch(r"(\d{4,5})\s+(.+)", wert)
    if m is None:
        return wert if wert and spalte.endswith("Ort") else ""
    return m.group(1 if spalte.endswith("PLZ") else 2)


def _aus_feldern(quellen: dict[str, tuple[str, tuple[str, ...]]], felder: list[PP.Feld]) -> dict[str, str]:
    """Werte je Spalte; eine Spalte ohne passendes Feld fehlt im Ergebnis."""
    nach_name = {f.name: f for f in felder}
    aus: dict[str, str] = {}
    for spalte, (_, namen) in quellen.items():
        for f in (nach_name[n] for n in namen if n in nach_name):
            aus[spalte] = _plz_ort(spalte, f, _wert(f))
            if aus[spalte]:
                break
    return aus


def _gesundheit(spalten: Iterable[str], felder: list[PP.Feld]) -> dict[str, str]:
    norm = lambda s: re.sub(r"[\s:*]+", " ", s).strip().casefold()
    nach_label = {norm(f.label): f for f in felder if f.abschnitt == "health"}
    return {s: _wert(nach_label[norm(_GESUNDHEIT[s])]) for s in spalten if norm(_GESUNDHEIT[s]) in nach_label}


# ------------------------------------------------------------------ Stufe
def stufe_aus_text(text: str | None) -> int | None:
    """Jahrgangsstufe als Zahl: Primarschule 1–6, Sekundarschule 9–11 (wie Escola), Kindergarten 0, unklar ``None``."""
    t = (text or "").strip().lower()
    if "kindergarten" in t:
        return 0
    m = re.fullmatch(r"(\d{1,2})\.?\s*(sek\w*|klasse|kl\.?|primar\w*(?:\s+klasse)?)?", t)
    if m is None:
        return None
    n = int(m.group(1))
    if (m.group(2) or "").startswith("sek"):
        return 8 + n if 1 <= n <= 3 else None
    return n if 1 <= n <= 6 or (not m.group(2) and 9 <= n <= 11) else None


def _stufe_der_klasse(c: EscolaClient, k: dict) -> int | None:
    """Stufe aus dem Klassenformular (nur gelesen); ``None`` bei Mischklassen und ohne Einsicht ins Formular."""
    def lesen() -> int | None:
        try:
            with c._lock:
                felder, _ = c._klassen_formular(k["id"])
        except ValueError:
            return None
        except httpx.HTTPStatusError as e:
            if e.response.status_code in (403, 404):
                return None
            raise
        return stufe_aus_text(dict(felder).get("real_class_0"))
    return c._cached(f"liste:stufe:{k['id']}", lesen)


def _stufe_des_kindes(c: EscolaClient, pid: int) -> int | None:
    def lesen() -> int | None:
        jahr, heute = c._sj_start(), dt.date.today().isoformat()
        eintraege = [e for e in c.schullaufbahn(pid) if e["schuljahr"] == jahr and e["felder"].get("Jahrgangsstufe")]
        jetzt = [e for e in eintraege if (e["von"] or "") <= heute <= (e["bis"] or "9999")]
        stufen = {stufe_aus_text(e["felder"]["Jahrgangsstufe"]) for e in jetzt or eintraege}
        return stufen.pop() if len(stufen) == 1 else None
    return c._cached(f"liste:kindstufe:{pid}", lesen)


def _klassen(c: EscolaClient) -> list[dict]:
    return [k for k in c._klassen_nur() if k["name"]]


def _schulhaus(k: dict) -> str:
    return "" if k["schulhaus"] == "Klassen" else k["schulhaus"]  # Gruppe ohne Namen: nur ein Schulhaus


# ------------------------------------------------------------------ Abrufe
def _abruf(c: EscolaClient, fn: Callable[[], dict]) -> dict:
    """Frist, Obergrenze und feste Fehlercodes um einen ganzen Abruf."""
    if not _platz.acquire(blocking=False):
        raise ListenFehler(429, "ausgelastet")
    try:
        if not c._lock.acquire(blocking=False):
            raise ListenFehler(429, "abruf_laeuft")
        try:
            c.frist = time.monotonic() + FRIST_SEKUNDEN
            return fn()
        finally:
            c.frist = None
            c._lock.release()
    except ListenFehler:
        raise
    except SessionAbgelaufen as e:
        raise _fehler(503, "sitzung_abgelaufen", e) from None
    except (Zeitlimit, httpx.TimeoutException) as e:
        raise _fehler(504, "zeitlimit", e) from None
    except httpx.HTTPError as e:
        raise _fehler(502, "escola_fehler", e) from None
    except Exception as e:  # unerwartete Antwort: nie eine Teilliste, nie der Text der Ausnahme
        raise _fehler(502, "antwort_unerwartet", e) from None
    finally:
        _platz.release()


def _fehler(status: int, code: str, e: Exception) -> ListenFehler:
    # Nie den Text, auch nicht mit CONNECTORS_FEHLERTEXT_PROTOKOLL: Escola nennt darin Personen
    log.warning("Klassenliste abgebrochen: %s, %s", code, type(e).__name__)
    return ListenFehler(status, code)


def klassen(c: EscolaClient, stufe: int) -> dict:
    """Klassen mit Kindern dieser Stufe; ``anzahl`` zählt nur diese Kinder."""
    def lesen() -> dict:
        aus, unklar, leer = [], 0, 0
        for k in _klassen(c):
            fest = _stufe_der_klasse(c, k)
            if fest is not None and fest != stufe:
                continue
            kinder = c.schueler_der_klasse(k)
            leer += not kinder
            stufen = [fest] * len(kinder) if fest is not None else [_stufe_des_kindes(c, s["id"]) for s in kinder]
            unklar += None in stufen
            if stufe in stufen:
                aus.append({"id": k["id"], "name": k["name"], "schulhaus": _schulhaus(k), "lehrperson": k["klassenlehrperson"],
                            "stufen": sorted({s for s in stufen if s is not None}), "anzahl": stufen.count(stufe)})
        return {"klassen": aus, "klassen_mit_unklarer_stufe": unklar, "klassen_ohne_kinder": leer}
    return _abruf(c, lesen)


def _person(c: EscolaClient, pid: int, kategorie: str, reiter: set[str]) -> list[PP.Feld]:
    abschnitte = [a for a in PP.DATEN_ABSCHNITTE if a in reiter | {"name"}]
    return c._person_laden(pid, kategorie, abschnitte, "health" in reiter)[1]


def _bearbeitungsmodus(c: EscolaClient, an: bool) -> None:
    c._raw(c.PERS + "ajax_functions_persons.php", f"type=1&edit_mode={int(an)}")


def _bearbeitungsmodus_aus(c: EscolaClient, pid: int) -> bool:
    """Ist der Bearbeitungsmodus aus? Nur eine Ansicht, sie ändert keine Daten."""
    c._raw(c.PERS + "show_reiter.php", f"active_person={pid}&pageRequest=154&personCategory=schueler&searchMode=false")
    html = c._raw(c.PERS + "show_person_details.php",
                  "active_section=name&pageRequest=154&personCategory=schueler&searchMode=false")
    return PP.bearbeitungsmodus_an(html) is False


def _anzahl(n: int, eins: str, viele: str) -> list[str]:
    return [f"{n} {eins if n == 1 else viele}"] if n else []


def liste(c: EscolaClient, klassen_ids: list[int], stufe: int, spalten: list[str]) -> dict:
    """Je Kind der Stufe eine Zeile in der Reihenfolge der verlangten Spalten."""
    if len(set(spalten)) != len(spalten) or not SPALTEN.issuperset(spalten):
        raise ListenFehler(422, "spalte_nicht_erlaubt")

    def lesen() -> dict:
        nach_id = {k["id"]: k for k in _klassen(c)}
        if not nach_id.keys() >= set(klassen_ids):
            raise ListenFehler(404, "klasse_unbekannt")
        umgestellt = False
        try:
            def vorbereiten(pid: int) -> None:
                nonlocal umgestellt
                if not umgestellt and _bearbeitungsmodus_aus(c, pid):
                    umgestellt = True
                    _bearbeitungsmodus(c, True)
            return _liste(c, [nach_id[i] for i in dict.fromkeys(klassen_ids)], stufe, spalten, vorbereiten)
        finally:
            if umgestellt:
                c.frist = time.monotonic() + AUFRAEUM_SEKUNDEN
                try:
                    _bearbeitungsmodus(c, False)
                except (httpx.HTTPError, RuntimeError) as e:
                    log.warning("Bearbeitungsmodus nicht zurückgestellt: %s", type(e).__name__)
    return _abruf(c, lesen)


def _liste(c: EscolaClient, gewaehlt: list[dict], stufe: int, spalten: list[str], vorbereiten: Callable[[int], None]) -> dict:
    kind_q = {s: _KIND[s] for s in spalten if s in _KIND}
    gesund = [s for s in spalten if s in _GESUNDHEIT]
    klp_q = {s: _KLP[s] for s in spalten if s in _KLP}
    bezug = {s[2:] for s in spalten if s[:2] in ("A_", "B_")}
    bezug_q = {s: _BEZUG[s] for s in _BEZUG if s in bezug}
    kind_reiter = {r for r, _ in kind_q.values()} | ({"health"} if gesund else set())
    zeilen: list[dict[str, str]] = []
    eltern: list[list[dict]] = []  # je Zeile die sorgeberechtigten Personen
    ohne_stufe = ohne_sorge = weitere = nicht_lesbar = 0

    # 1. Kinder je Klasse: Escola findet eine Person nur in der zuletzt geladenen Gruppe
    for k in gewaehlt:
        fest = _stufe_der_klasse(c, k)
        if fest is not None and fest != stufe:
            continue
        kinder, alle = [], c.schueler_der_klasse(k)
        if not alle:  # gewählt werden nur Klassen mit Kindern: leer heisst, dass Escola die Liste nicht geliefert hat
            raise ListenFehler(502, "antwort_unerwartet")
        for s in alle:
            eigene = fest if fest is not None else _stufe_des_kindes(c, s["id"])
            ohne_stufe += eigene is None
            if eigene == stufe:
                kinder.append(s)
        for s in kinder:
            vorbereiten(s["id"])
            felder = _person(c, s["id"], "schueler", kind_reiter)
            if not any(f.name == "name" for f in felder):
                raise ListenFehler(403, "rechte_fehlen")  # ohne Bearbeitungsrecht zeigt Escola keine Felder
            zeilen.append({"_klasse": str(k["id"]), "Escola-ID": str(s["id"]), "Schulhaus": _schulhaus(k), "Klasse": k["name"],
                           "Lehrperson": k["klassenlehrperson"], "Stufe": str(stufe),
                           **_aus_feldern(kind_q, felder), **_gesundheit(gesund, felder)})
            personen = c.bezugspersonen(s["id"]) if bezug else []
            erlaubt = [b for b in personen if b["sorgerecht"] == "sorgeberechtigt" and b["person_id"]]
            ohne_sorge += len(personen) - len(erlaubt)
            weitere += max(0, len(erlaubt) - len(PLAETZE))
            eltern.append(erlaubt[:len(PLAETZE)])

    # 2. Erwachsene, jede Person einmal (Geschwister teilen sich die Eltern)
    gruppe_geladen = False
    gelesen: dict[int, list[PP.Feld] | None] = {}

    def erwachsene(pid: int, reiter: set[str]) -> list[PP.Feld] | None:
        nonlocal gruppe_geladen
        if pid not in gelesen:
            try:
                gelesen[pid] = _person(c, pid, "allActive", reiter)
            except KeyError:
                gelesen[pid] = None
                if not gruppe_geladen:
                    c.personen("allActive", refresh=True)
                    gruppe_geladen = True
                    try:
                        gelesen[pid] = _person(c, pid, "allActive", reiter)
                    except KeyError:
                        pass
        return gelesen[pid]

    erwachsenen_reiter = {r for r, _ in (*bezug_q.values(), *klp_q.values())}
    lesbar: set[str] = set()  # Spalten der Bezugspersonen, die es in Escola gibt
    luecken: dict[str, int] = {}  # Spalte -> Anzahl Personen, bei denen sie fehlt
    for zeile, personen in zip(zeilen, eltern):
        platz = 0
        for b in personen:
            felder = erwachsene(b["person_id"], erwachsenen_reiter)
            if felder is None or not any(f.name == "name" for f in felder):
                nicht_lesbar += 1
                continue
            werte = {**_aus_feldern(bezug_q, felder), "Beziehung": b["funktion"] or "", "Sorgeberechtigt": "Ja"}
            lesbar |= werte.keys()
            for s in bezug_q.keys() - werte.keys():
                if f"{PLAETZE[platz]}_{s}" in spalten:
                    luecken[f"{PLAETZE[platz]}_{s}"] = luecken.get(f"{PLAETZE[platz]}_{s}", 0) + 1
            zeile.update({f"{PLAETZE[platz]}_{s}": w for s, w in werte.items()})
            platz += 1
    if klp_q:
        for k in {z["_klasse"] for z in zeilen}:
            try:
                ids = [x["id"] for x in c.klassenlehrpersonen(int(k))["aktuell"]]
            except ValueError:  # keine Einsicht ins Klassenformular
                continue
            felder = erwachsene(ids[0], erwachsenen_reiter) if ids else None
            werte = _aus_feldern(klp_q, felder) if felder else dict.fromkeys(klp_q, "") if not ids else {}
            for z in zeilen:
                if z["_klasse"] == k:
                    z.update(werte)

    # 3. Spalten, die Escola nirgends führt, fehlen in der Antwort und werden genannt, damit «leer» nie «unbekannt» heisst
    ohne_quelle = {*_OHNE_QUELLE, *(f"{p}_{s}" for p in PLAETZE for s in _BEZUG_OHNE_QUELLE)}
    mit_eltern = bool(lesbar)
    aus, fehlend, teilweise = [], [], []
    for s in spalten:
        if s in ohne_quelle:
            fehlend.append(s)
        elif s[:2] in ("A_", "B_"):
            (fehlend if mit_eltern and s[2:] not in lesbar else aus).append(s)
            if aus[-1:] == [s] and (n := luecken.get(s)):
                teilweise.append(f"{s} (bei {n} {'Person' if n == 1 else 'Personen'} nicht lesbar)")
        else:
            n = sum(s not in z for z in zeilen)
            (fehlend if n and n == len(zeilen) else aus).append(s)
            if 0 < n < len(zeilen):
                teilweise.append(f"{s} (bei {n} {'Kind' if n == 1 else 'Kindern'} nicht lesbar)")
    return {"spalten": aus, "zeilen": [[z.get(s, "") for s in aus] for z in zeilen], "weggelassen": [
        *fehlend, *teilweise,
        *_anzahl(ohne_stufe, "Kind ohne Stufe", "Kinder ohne Stufe"),
        *_anzahl(ohne_sorge, "Person ohne bestätigtes Sorgerecht", "Personen ohne bestätigtes Sorgerecht"),
        *_anzahl(weitere, "weitere sorgeberechtigte Person (nur 2 je Kind)", "weitere sorgeberechtigte Personen (nur 2 je Kind)"),
        *_anzahl(nicht_lesbar, "sorgeberechtigte Person nicht lesbar", "sorgeberechtigte Personen nicht lesbar")]}
