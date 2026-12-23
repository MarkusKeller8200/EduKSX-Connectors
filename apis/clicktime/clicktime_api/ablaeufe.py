"""Abläufe aus mehreren ClickTime-Aufrufen, übernommen aus dem Intranet-Plugin 0.16 (Months, Stamping, Plugin).

Monatsblatt mit Genehmigungen, Feiertagen und Lücken (auch als PDF), Sollzeit pro Tag, Salden, Stand eines Monats und
Änderungen seither, Buchungsarten, Ein- und Ausstempeln, Person nachschlagen und ohne Dublette anlegen.

Gespeichert wird nichts: Den Stand eines abgeschlossenen Monats bewahrt der Abnehmer auf und schickt ihn zum Vergleich
mit. Der Abgleich mit Personen des Intranets und die Zeiterfassung bleiben dort.
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import date, timedelta
from typing import Any

from fastapi import FastAPI, HTTPException, Path as Pfad, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from shared import zeit
from shared.fremd_api import FremdApi, saetze, teil
from shared.pdf import Pdf

THEMEN = [{"name": "Auswertungen", "description": "Monatsblatt, Sollzeit, Salden, Änderungen, Person mit Abteilung und Vorgesetzten."},
          {"name": "Stempeln", "description": "Ein- und Ausstempeln, Buchung korrigieren."}]
GENEHMIGT, TEILWEISE, OFFEN = "Genehmigt", "Teilweise genehmigt", "Offen"
VERGLEICH = ("day", "time_from", "time_to", "hours", "type")  # Felder, die eine Änderung ausmachen
SENDEN = ("number", "day", "time_from", "time_to", "time_zone", "hours", "internal_rate", "external_rate", "entity_number", "activity_number",
          "category_number", "entry_type_number", "employee_no", "notes")
MONAT = Query("", pattern=r"^(\d{4}-(0[1-9]|1[0-2]))?$", description="JJJJ-MM; leer = Vormonat", examples=["2026-11"])
MONAT_PFAD = Pfad(..., pattern=r"^\d{4}-(0[1-9]|1[0-2])$", description="JJJJ-MM", examples=["2026-11"])
PERSON = Query("", max_length=254, description="E-Mail oder Personalnummer; leer = alle", examples=["3"])


class Person(BaseModel):
    model_config = ConfigDict(extra="forbid")
    first_name: str = Field(..., min_length=1, max_length=100, examples=["Fiona"])
    last_name: str = Field(..., min_length=1, max_length=100, examples=["Fiktiv"])
    email: str = Field(..., min_length=3, max_length=254, examples=["fiona.fiktiv@sekbuelach.example"])
    username: str | None = Field(None, max_length=254, description="leer = E-Mail")
    employee_no: int | None = Field(None, description="leer = ClickTime vergibt die Nummer")
    batch_number: str | None = Field(None, max_length=60, description="Badge-Nummer")
    department_number: str | None = Field(None, max_length=60, examples=["SEK"])


class Stempel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    entry_type_number: int | str | None = Field(None, description="Buchungsart; leer = Vorgabe von ClickTime")
    notes: str | None = Field(None, max_length=500)
    nur_ende: bool = Field(False, description="Beim Ausstempeln eine eigene Buchung nur mit Ende senden, statt die offene zu ergänzen")


class Korrektur(BaseModel):
    model_config = ConfigDict(extra="forbid")
    day: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="Tag der Buchung heute", examples=["2026-11-03"])
    new_day: str | None = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$", description="neuer Tag, falls verschoben")
    time_from: str | None = Field(None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$", examples=["08:00"])
    time_to: str | None = Field(None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$", examples=["12:00"])
    hours: float | None = Field(None, ge=-24, le=24, description="leer = aus Beginn und Ende berechnet")
    notes: str | None = Field(None, max_length=500)


class Stand(BaseModel):
    employees: dict[str, dict[str, dict[str, Any]]] = Field(..., description="employees aus GET /api/v1/overview/months/{month}/snapshot")


# ----------------------------------------------------------------------------------------------- Rechnen
def text(v: Any) -> str:
    if isinstance(v, dict):
        v = v.get("de") or next(iter(v.values()), "")
    return "" if v is None or isinstance(v, (dict, list)) else str(v)


def zahl(v: Any) -> float:
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return 0.0


def spanne(monat: str) -> tuple[date, date]:
    erster = date(int(monat[:4]), int(monat[5:]), 1)
    return erster, (erster + timedelta(days=32)).replace(day=1) - timedelta(days=1)


def tage(monat: str) -> list[date]:
    von, bis = spanne(monat)
    return [von + timedelta(days=i) for i in range((bis - von).days + 1)]


def vormonat() -> str:
    return f"{zeit.schweiz().date().replace(day=1) - timedelta(days=1):%Y-%m}"


def normal(r: dict) -> dict:
    """Buchung in einheitlicher Form. ClickTime liefert Namen als {de, en}, die Nummer der Art oft leer und
    Abwesenheiten sowie Pausenkorrekturen ohne Zeiten."""
    tag = str(r.get("day") or r.get("date") or "")[:10]
    nr = r.get("entry_type_number") if r.get("entry_type_number") is not None else r.get("entry_type")
    name = text(r.get("entry_type_name"))
    nr = "" if nr is None or isinstance(nr, (dict, list)) else str(nr)
    return {"number": str(r.get("number") if r.get("number") is not None else f"{r.get('employee_no') or ''}-{tag}-{r.get('time_from') or ''}"),
            "day": tag, "time_from": str(r.get("time_from") or "")[:5], "time_to": str(r.get("time_to") or "")[:5],
            "hours": zahl(r.get("hours")), "type": nr or name, "type_name": name or nr, "category": text(r.get("entry_type_type")),
            "activity": text(r.get("activity_number")), "notes": r["notes"].strip() if isinstance(r.get("notes"), str) else "",
            "approval": text(r.get("approval_status")), "approval_level": "", "approved_by": "", "approved_at": ""}


def genehmigungen(zeilen: Iterable[dict]) -> dict[str, dict]:
    """Gültige Genehmigung je Buchung: der jüngste Datensatz zählt, zurückgenommene und solche ohne Stufe fehlen."""
    neu: dict[str, dict] = {}
    for z in zeilen:
        nr = text(z.get("number"))
        if nr and (nr not in neu or str(z.get("last_update") or "") >= str(neu[nr].get("last_update") or "")):
            neu[nr] = z
    aus = {}
    for nr, z in neu.items():
        stufen = [n for n in (1, 2, 3) if str(z.get(f"approved_{n}_at") or "").strip()]
        if str(z.get("deleted")).lower() in ("true", "1") or not stufen:
            continue
        n = stufen[-1]
        ziel = max(1, min(3, int(zahl(z.get("final_approver_level")) or 1)))
        aus[nr] = {"approval": GENEHMIGT if n >= ziel else TEILWEISE, "approval_level": f"{n}/{ziel}",
                   "approved_by": text(z.get(f"approved_{n}_by")), "approved_at": str(z[f"approved_{n}_at"]).strip()}
    return aus


def soll(summen: Iterable[dict]) -> float | None:
    summen = list(summen)
    treffer = [s for s in summen if s["type"] == "0"] or [s for s in summen if s["name"].lower().startswith("soll")]
    return treffer[0]["hours"] if treffer else None


def luecken(monat: str, buchungen: Iterable[dict], feiertage: dict[str, str]) -> list[str]:
    """Arbeitstage (Mo–Fr, ohne Feiertage) ohne Buchung."""
    belegt = {b["day"] for b in buchungen}
    return [f"{t}" for t in tage(monat) if t.weekday() < 5 and f"{t}" not in feiertage and f"{t}" not in belegt]


def kurz(b: dict) -> str:
    von_bis = f" {b.get('time_from')}–{b.get('time_to')}" if b.get("time_from") else ""
    return f"{zahl(b.get('hours')):.2f} h{von_bis} ({b.get('type_name') or b.get('type') or '?'})"


def aenderungen(vorher: dict[str, dict[str, dict]], jetzt: dict[str, dict[str, dict]]) -> list[dict]:
    """Was seit dem festgehaltenen Stand neu, geändert oder gelöscht ist."""
    aus = []
    for person in sorted(set(vorher) | set(jetzt)):
        alt, neu = vorher.get(person, {}), jetzt.get(person, {})
        for nr in sorted(set(alt) | set(neu)):
            a, n = alt.get(nr), neu.get(nr)
            if a and n and all(str(a.get(f, "")) == str(n.get(f, "")) for f in VERGLEICH if f != "hours") and zahl(a.get("hours")) == zahl(n.get("hours")):
                continue
            aus.append({"employee_no": person, "number": nr, "day": str((n or a or {}).get("day", "")),
                        "change": "neu" if not a else "gelöscht" if not n else "geändert",
                        "before": kurz(a) if a else None, "after": kurz(n) if n else None})
    return sorted(aus, key=lambda c: (c["employee_no"], c["day"], c["number"]))


def stunden(von: str, bis: str) -> float:
    minuten = [int(t[:2]) * 60 + int(t[3:5]) for t in (von, bis)]
    return round(max(0, minuten[1] - minuten[0]) / 60, 2)


# ----------------------------------------------------------------------------------------------- Lesen aus ClickTime
class ClickTime:
    def __init__(self, fa: FremdApi):
        self.fa = fa

    def liste(self, pfad: str, *filter_: str, muster: str = "") -> list[dict]:
        return saetze(self.fa.holen("GET", pfad, muster, abfrage=[("filters", f) for f in filter_]))

    def abteilungen(self) -> dict[str, str]:
        return {text(d.get("number")): text(d.get("name")) for d in self.liste("/departments")}

    def vorgesetzte(self, abteilung: str) -> list[dict]:
        return [{"employee_no": text(m.get("employee_no")), "name": _name(m)}
                for m in self.liste(f"/departments/{teil(abteilung)}/managers", muster="/departments/{department}/managers")]

    def personen(self, wer: str = "") -> dict[str, dict]:
        """Nr. → Person; ``wer`` ist eine E-Mail oder Nummer. 404, wenn es sie nicht gibt."""
        aus = {text(e["employee_no"]): e for e in self.liste("/employees") if e.get("employee_no") is not None}
        if not wer.strip():
            return aus
        w = wer.strip().casefold()
        treffer = {n: e for n, e in aus.items() if n == w or str(e.get("email") or "").casefold() == w}
        if not treffer:
            raise HTTPException(404, "Diese Person gibt es in ClickTime nicht")
        return treffer

    @staticmethod
    def _nur(nummern: Iterable[str]) -> list[str]:
        n = list(nummern)
        return ["employee_no::IN::" + ",".join(n)] if n else []

    def buchungen(self, monat: str, nummern: Iterable[str] = ()) -> tuple[dict[str, dict[str, dict]], bool]:
        """Person → Nummer → Buchung (ohne gelöschte) und ob die Genehmigungen lesbar sind (Recht APPROVALS_READ)."""
        von, bis = spanne(monat)
        zeitraum = [f"day::GE::{von}", f"day::LE::{bis}"]
        aus: dict[str, dict[str, dict]] = {}
        for r in self.liste("/entries", *zeitraum, *self._nur(nummern)):
            if r.get("deleted") is not True:
                b = normal(r)
                aus.setdefault(text(r.get("employee_no")), {})[b["number"]] = b
        try:
            frei = genehmigungen(self.liste("/approvals", *zeitraum))
        except HTTPException:
            return aus, False
        for je_person in aus.values():
            for nr, b in je_person.items():
                b.update(frei.get(nr) or {"approval": OFFEN, "approval_level": "", "approved_by": "", "approved_at": ""})
        return aus, True

    def summen(self, von: date, bis: date, nummern: Iterable[str] = (), nur_soll: bool = False) -> dict[str, list[dict]]:
        aus: dict[str, list[dict]] = {}
        for z in self.liste("/cumulatives", f"valid_from::EQ::{von}", f"valid_to::EQ::{bis}", *self._nur(nummern),
                            *(["entry_type::IN::0"] if nur_soll else [])):
            werte = z.get("cumulative_values")
            for w in werte if isinstance(werte, list) else [z]:
                if not isinstance(w, dict):
                    continue
                nr = w.get("entry_type_number") if w.get("entry_type_number") is not None else w.get("entry_type")
                name = text(w.get("entry_type_name") or w.get("name"))
                art = text(nr) or name
                if art:
                    aus.setdefault(text(z.get("employee_no")), []).append({
                        "type": art, "name": name or ("Sollzeit" if art == "0" else f"Art {art}"),
                        "hours": zahl(w.get("hours") if w.get("hours") is not None else w.get("value"))})
        return aus

    def sollzeiten(self, monat: str, nummern: Iterable[str] = ()) -> dict[str, dict[str, float]]:
        """Person → Tag → Sollstunden: eine Abfrage je Tag. Liefert der Filter auf Buchungsart 0 nichts (ClickTime lässt
        die Nummer teils leer), geht es ohne ihn weiter und der Name entscheidet."""
        nummern, nur_soll = list(nummern), True
        aus: dict[str, dict[str, float]] = {}
        for t in tage(monat):
            z = self.summen(t, t, nummern, nur_soll)
            if nur_soll and all(soll(s) is None for s in z.values()):
                nur_soll = False
                z = self.summen(t, t, nummern)
            for nr, s in z.items():
                if (h := soll(s)) is not None:
                    aus.setdefault(nr, {})[f"{t}"] = h
        return aus

    def salden(self, stichtag: str, nummern: Iterable[str] = ()) -> dict[str, list[dict]]:
        aus: dict[str, list[dict]] = {}
        for z in self.liste("/balances", f"balance_at::EQ::{stichtag}", *self._nur(nummern)):
            aus.setdefault(text(z.get("employee_no")), []).append({
                "name": text(z.get("name") or z.get("balance_name")) or f"Saldo {text(z.get('balance_number'))}",
                "value": zahl(z.get("value") if z.get("value") is not None else z.get("balance")), "unit": text(z.get("unit"))})
        return aus

    def feiertage(self, jahr: int) -> dict[str, str]:
        try:
            kalender = self.liste("/public-holiday-calendars", f"year::EQ::{jahr}", "active::EQ::true")
        except HTTPException:
            return {}
        aus = {}
        for k in kalender:
            for t in next((k[n] for n in ("days", "holidays") if isinstance(k.get(n), list)), [k]):
                tag = str(t.get("day") or t.get("date") or "")[:10] if isinstance(t, dict) else ""
                if tag:
                    aus[tag] = text(t.get("name")) or "Feiertag"
        return aus

    # ---- Stempeln
    def _tag(self, nummer: str, tag: str) -> list[dict]:
        return [r for r in self.liste("/entries", f"day::GE::{tag}", f"day::LE::{tag}", f"employee_no::IN::{nummer}")
                if str(r.get("day") or "")[:10] == tag and text(r.get("employee_no")) == nummer and r.get("deleted") is not True]

    def offen(self, nummer: str, tag: str) -> dict | None:
        """Offene Buchung des Tages (Beginn ohne Ende), die jüngste zuerst."""
        offene = [r for r in self._tag(nummer, tag) if str(r.get("time_from") or "").strip() and not str(r.get("time_to") or "").strip()]
        return max(offene, key=lambda r: str(r["time_from"]), default=None)

    def senden(self, methode: str, eintrag: dict) -> Any:
        try:
            return self.fa.holen(methode, "/entries", body=[eintrag])
        except HTTPException as f:
            if f.status_code == 403:
                raise HTTPException(403, "ClickTime lehnt das Schreiben von Buchungen ab: Berechtigung ENTRIES_WRITE beim Client "
                                         "und Freischaltung durch ClickTime prüfen") from None
            raise

    @staticmethod
    def ergaenzt(buchung: dict, **neu: Any) -> dict:
        """Bestehende Buchung mit Änderungen, nur mit den Feldern, die ClickTime beim Schreiben annimmt."""
        if buchung.get("number") is None:
            raise HTTPException(409, "Diese Buchung hat keine Nummer und lässt sich nicht ändern")
        return {"time_zone": zeit.NAME, **{k: v for k, v in {**buchung, **neu}.items() if k in SENDEN}}


def _name(e: dict) -> str:
    return " ".join(t for t in (text(e.get("first_name")), text(e.get("last_name"))) if t) or text(e.get("name"))


def _nummer(wert: str) -> int | str:
    return int(wert) if wert.isdigit() else wert


def monatsblatt_pdf(monat: str, nr: str, name: str, d: dict, feiertage: dict[str, str]) -> bytes:
    titel = f"Monatsblatt {monat[5:]}.{monat[:4]}"
    p = Pdf(f"{titel} – {name}")
    p.text(50, 60, titel, 16, fett=True)
    p.text(50, 80, f"{name} (ClickTime-Nr. {nr})", 11)
    p.text(50, 94, f"Quelle: ClickTime, abgerufen am {zeit.schweiz():%d.%m.%Y %H:%M}", 8)
    y = 118.0
    for x, t in ((50, "Tag"), (130, "Zeit"), (320, "Art"), (450, "Hinweis")):
        p.text(x, y, t, fett=True)
    p.text(300, y, "Stunden", fett=True, rechts=True)
    p.linie(50, y + 4, 545, y + 4)

    def weiter(schritt: float) -> None:
        nonlocal y
        y += schritt
        if y > 790:
            p.seite()
            y = 60

    for t in tage(monat):
        for b in [b for b in d["entries"] if b["day"] == f"{t}"] or [None]:
            weiter(13)
            p.text(50, y, f"{'Mo Di Mi Do Fr Sa So'.split()[t.weekday()]} {t:%d.%m.}")
            if b:
                p.text(130, y, f"{b['time_from']}–{b['time_to']}" if b["time_from"] else "")
                p.text(300, y, f"{b['hours']:.2f}", rechts=True)
                p.text(320, y, b["type_name"], hoechstens=125)
            p.text(450, y, feiertage.get(f"{t}") or ("keine Buchung" if f"{t}" in d["gaps"] else ""), hoechstens=95)
    for ueberschrift, zeilen in (("Summen", [(s["name"], f"{s['hours']:.2f} h") for s in d["totals"]]),
                                 (f"Salden am {spanne(monat)[1]:%d.%m.%Y}", [(s["name"], f"{s['value']:.2f} {s['unit']}") for s in d["balances"]])):
        weiter(24)
        p.text(50, y, ueberschrift, 11, fett=True)
        for links, rechts in zeilen:
            weiter(14)
            p.text(50, y, links, hoechstens=180)
            p.text(300, y, rechts, rechts=True)
    if d["gaps"]:
        weiter(22)
        p.text(50, y, f"{len(d['gaps'])} Arbeitstage ohne Buchung", fett=True)
    return p.ausgabe()


# ----------------------------------------------------------------------------------------------- Routen
def einbinden(app: FastAPI, fa: FremdApi) -> None:
    ct = ClickTime(fa)
    app.openapi_tags = [*(app.openapi_tags or []), *THEMEN]

    def x(id_: str, **mehr: Any) -> dict:
        return {"x-eduksx": {"id": id_, "personendaten": True, **mehr}}

    def monat_lesen(monat: str, person: str) -> tuple[dict[str, dict], dict[str, str], bool]:
        leute = ct.personen(person)
        nur = list(leute) if person.strip() else []
        buchungen, lesbar = ct.buchungen(monat, nur)
        von, bis = spanne(monat)
        summen, salden, frei = ct.summen(von, bis, nur), ct.salden(f"{bis}", nur), ct.feiertage(von.year)
        aus = {}
        for nr, e in leute.items():
            eintraege = sorted(buchungen.get(nr, {}).values(), key=lambda b: (b["day"], b["time_from"], b["number"]))
            zustand = [b["approval"] for b in eintraege]
            aus[nr] = {"employee_no": nr, "name": _name(e), "hours": round(sum(b["hours"] for b in eintraege), 2),
                       "target": soll(summen.get(nr, [])), "entries": eintraege, "totals": summen.get(nr, []),
                       "balances": salden.get(nr, []), "gaps": luecken(monat, eintraege, frei),
                       "approved": {"yes": zustand.count(GENEHMIGT), "partly": zustand.count(TEILWEISE), "of": len(zustand)} if lesbar else None}
        return aus, frei, lesbar

    @app.get("/api/v1/overview/employees", tags=["Auswertungen"], summary="Mitarbeitende mit Abteilung und Vorgesetzten",
             openapi_extra=x("overview-employees"))
    def mitarbeitende() -> list[dict]:
        abteilungen, leute = ct.abteilungen(), ct.personen()
        gebraucht = {text(e.get("department_number")) for e in leute.values()} & set(abteilungen)
        leitung = {a: ct.vorgesetzte(a) for a in sorted(gebraucht)}
        return [{"employee_no": nr, "name": _name(e), "email": text(e.get("email")), "department_number": (a := text(e.get("department_number"))),
                 "department": abteilungen.get(a, a), "managers": leitung.get(a, [])} for nr, e in leute.items()]

    @app.get("/api/v1/overview/employees/{person}", tags=["Auswertungen"], openapi_extra=x("overview-employee"),
             summary="Eine Person mit Abteilung, Vorgesetzten, Anstellungen, Rollen und Berechtigungen")
    def mitarbeitend(person: str = Pfad(..., max_length=254, description="E-Mail oder Personalnummer", examples=["3"])) -> dict:
        nr, e = next(iter(ct.personen(person).items()))
        a = text(e.get("department_number"))
        teile = {n: ct.liste(f"/employees/{teil(nr)}/{p}", muster="/employees/{employee_no}/" + p)
                 for n, p in (("employments", "employments"), ("roles", "roles"), ("permission_groups", "permission-groups"))}
        return {"employee_no": nr, "name": _name(e), "email": text(e.get("email")), "username": text(e.get("username")),
                "department_number": a, "department": ct.abteilungen().get(a, a), "managers": ct.vorgesetzte(a) if a else [], **teile}

    @app.get("/api/v1/overview/balances", tags=["Auswertungen"], summary="Salden an einem Stichtag", openapi_extra=x("overview-balances"))
    def salden(date: str = Query("", pattern=r"^(\d{4}-\d{2}-\d{2})?$", description="Stichtag; leer = Ende des Vormonats"),
               person: str = PERSON) -> dict:
        tag, leute = date or f"{spanne(vormonat())[1]}", ct.personen(person)
        werte = ct.salden(tag, leute if person.strip() else [])
        return {"date": tag, "employees": [{"employee_no": n, "name": _name(e), "balances": werte.get(n, [])} for n, e in leute.items()]}

    @app.get("/api/v1/overview/targets", tags=["Auswertungen"], summary="Sollzeit pro Tag eines Monats", openapi_extra=x(
        "overview-targets", note="Eine Abfrage je Tag, dauert darum einige Sekunden. Zur Kontrolle steht die Sollzeit des ganzen Monats dabei."))
    def sollzeiten(month: str = MONAT, person: str = PERSON) -> dict:
        monat, leute = month or vormonat(), ct.personen(person)
        nur = list(leute) if person.strip() else []
        je_tag, ganz, frei = ct.sollzeiten(monat, nur), ct.summen(*spanne(monat), nur), ct.feiertage(int(monat[:4]))
        aus = []
        for nr, e in leute.items():
            werte = je_tag.get(nr, {})
            summe, total = round(sum(werte.values()), 2), soll(ganz.get(nr, []))
            aus.append({"employee_no": nr, "name": _name(e), "days": werte, "sum": summe, "month": total,
                        "matches": total is not None and abs(total - summe) < 0.01})
        return {"month": monat, "holidays": {t: n for t, n in frei.items() if t.startswith(monat)}, "employees": aus}

    @app.get("/api/v1/overview/months/{month}", tags=["Auswertungen"], openapi_extra=x("overview-month"),
             summary="Monatsblatt: Buchungen, Genehmigungen, Summen, Salden, Feiertage und Tage ohne Buchung")
    def monatsblatt(month: str = MONAT_PFAD, person: str = PERSON) -> dict:
        werte, frei, lesbar = monat_lesen(month, person)
        return {"month": month, "approvals_available": lesbar, "holidays": {t: n for t, n in frei.items() if t.startswith(month)},
                "employees": list(werte.values())}

    @app.get("/api/v1/overview/months/{month}/sheet", tags=["Auswertungen"], summary="Monatsblatt einer Person als PDF",
             response_class=Response, responses={200: {"content": {"application/pdf": {}}}}, openapi_extra=x("overview-month-pdf"))
    def monatsblatt_datei(month: str = MONAT_PFAD, person: str = Query(..., min_length=1, max_length=254, examples=["3"])) -> Response:
        werte, frei, _ = monat_lesen(month, person)
        nr, d = next(iter(werte.items()))
        return Response(monatsblatt_pdf(month, nr, d["name"], d, frei), media_type="application/pdf", headers={
            "Cache-Control": "no-store", "Content-Disposition": f'attachment; filename="monatsblatt-{month}-{re.sub(r"[^A-Za-z0-9_-]", "", nr)}.pdf"'})

    @app.get("/api/v1/overview/months/{month}/snapshot", tags=["Auswertungen"], openapi_extra=x("overview-month-snapshot"),
             summary="Stand eines Monats festhalten (ohne Notizen), zum späteren Vergleich selbst aufbewahren")
    def stand(month: str = MONAT_PFAD) -> dict:
        buchungen, _ = ct.buchungen(month)
        return {"month": month, "taken_at": zeit.schweiz().isoformat(timespec="seconds"), "employees": {
            p: {n: {k: v for k, v in b.items() if k != "notes"} for n, b in je.items()} for p, je in buchungen.items()}}

    @app.post("/api/v1/overview/months/{month}/changes", tags=["Auswertungen"], openapi_extra=x("overview-month-changes", effect="read", danger=False),
              summary="Änderungen seit einem festgehaltenen Stand (neu, geändert, gelöscht)")
    def seither(body: Stand, month: str = MONAT_PFAD) -> dict:
        liste = aenderungen(body.employees, ct.buchungen(month)[0])
        arten = [c["change"] for c in liste]
        return {"month": month, "counts": {a: arten.count(a) for a in ("neu", "geändert", "gelöscht")}, "changes": liste}

    @app.get("/api/v1/overview/booking-types", tags=["Auswertungen"], openapi_extra={"x-eduksx": {"id": "overview-booking-types"}},
             summary="Verwendete Buchungsarten der letzten zwölf Monate mit Kategorie")
    def buchungsarten() -> list[dict]:
        heute = zeit.schweiz().date()
        von = date(heute.year - (heute.month != 12), heute.month % 12 + 1, 1)
        aus: dict[str, dict] = {}
        for summen in ct.summen(von, spanne(f"{heute:%Y-%m}")[1]).values():
            for s in summen:
                aus.setdefault(s["name"].casefold(), {"name": s["name"], "number": s["type"] if s["type"] != s["name"] else None, "category": None})
        erster, letzter = spanne(vormonat())
        for r in ct.liste("/entries", f"day::GE::{erster}", f"day::LE::{letzter}"):
            b = normal(r)
            if b["type_name"]:
                e = aus.setdefault(b["type_name"].casefold(), {"name": b["type_name"], "number": b["type"] if b["type"] != b["type_name"] else None, "category": None})
                e["category"] = e["category"] or b["category"] or None
        return sorted(aus.values(), key=lambda e: e["name"].casefold())

    @app.post("/api/v1/employees/single", tags=["Mitarbeitende"], summary="Eine Person anlegen, wenn es sie noch nicht gibt",
              openapi_extra=x("employee-create-checked", danger=True, note="Prüft vorher Personalnummer, Benutzername, Badge-Nummer und E-Mail. "
                                                                        "Arbeitsplan und Berechtigungen danach in ClickTime zuweisen."))
    def anlegen(body: Person, probelauf: bool = Query(False, description="nur prüfen, nichts anlegen")) -> dict:
        if not probelauf:
            fa.schreib_check()
        neu = {k: v for k, v in body.model_dump().items() if v not in (None, "")}
        neu.setdefault("username", body.email)
        for nr, e in ct.personen().items():
            gleich = [f for f in ("employee_no", "username", "batch_number", "email")
                      if f in neu and text(e.get(f)).strip().casefold() == str(neu[f]).strip().casefold()]
            if gleich:
                return {"angelegt": False, "vorhanden": {"employee_no": nr, "name": _name(e)}, "gleich": gleich, "probelauf": probelauf}
        if probelauf:
            return {"angelegt": False, "vorhanden": None, "gleich": [], "probelauf": True, "body": neu}
        d = fa.holen("POST", "/employees", body=[neu])
        nr = next((text(e.get("employee_no")) for e in saetze(d if isinstance(d, list) or saetze(d) else [d])), "")
        return {"angelegt": True, "employee_no": nr or None, "probelauf": False}

    # ---- Stempeln
    NR = Pfad(..., pattern=r"^[A-Za-z0-9_-]{1,40}$", description="Personalnummer", examples=["3"])
    TROCKEN = Query(False, description="nur Plan zeigen, nichts senden")

    @app.get("/api/v1/stamping/{employee_no}", tags=["Stempeln"], summary="Ist die Person eingestempelt?", openapi_extra=x("stamp-status"))
    def stempel_stand(employee_no: str = NR) -> dict:
        o = ct.offen(employee_no, f"{zeit.schweiz().date()}")
        return {"eingestempelt": o is not None, "seit": str(o["time_from"])[:5] if o else None, "number": text(o.get("number")) or None if o else None}

    @app.post("/api/v1/stamping/{employee_no}/in", tags=["Stempeln"], summary="Einstempeln", openapi_extra=x("stamp-in", danger=True))
    def kommen(body: Stempel | None = None, employee_no: str = NR, probelauf: bool = TROCKEN) -> dict:
        if not probelauf:
            fa.schreib_check()
        jetzt, b = zeit.schweiz(), body or Stempel()
        if ct.offen(employee_no, f"{jetzt.date()}"):
            raise HTTPException(409, "Bereits eingestempelt")
        eintrag = {"day": f"{jetzt.date()}", "time_from": f"{jetzt:%H:%M}:00", "time_to": None, "time_zone": zeit.NAME,
                   "employee_no": _nummer(employee_no), "notes": b.notes or ""}
        if b.entry_type_number not in (None, ""):
            eintrag["entry_type_number"] = b.entry_type_number
        if probelauf:
            return {"probelauf": True, "aufruf": "POST /entries", "body": [eintrag], "geaendert": False}
        ct.senden("POST", eintrag)
        return {"eingestempelt": True, "zeit": f"{jetzt:%H:%M}"}

    @app.post("/api/v1/stamping/{employee_no}/out", tags=["Stempeln"], summary="Ausstempeln", openapi_extra=x("stamp-out", danger=True))
    def gehen(body: Stempel | None = None, employee_no: str = NR, probelauf: bool = TROCKEN) -> dict:
        if not probelauf:
            fa.schreib_check()
        jetzt, b = zeit.schweiz(), body or Stempel()
        o = ct.offen(employee_no, f"{jetzt.date()}")
        if o is None:
            raise HTTPException(409, "Nicht eingestempelt")
        bis = f"{jetzt:%H:%M}"
        if b.nur_ende:
            methode, eintrag = "POST", {"day": f"{jetzt.date()}", "time_from": None, "time_to": bis + ":00", "time_zone": zeit.NAME,
                                        "employee_no": _nummer(employee_no)}
        else:
            methode, eintrag = "PUT", ct.ergaenzt(o, time_to=bis + ":00", hours=stunden(str(o["time_from"]), bis),
                                                  **({"notes": b.notes} if b.notes else {}))
        if probelauf:
            return {"probelauf": True, "aufruf": f"{methode} /entries", "body": [eintrag], "geaendert": False}
        ct.senden(methode, eintrag)
        return {"eingestempelt": False, "zeit": bis}

    @app.put("/api/v1/stamping/{employee_no}/bookings/{number}", tags=["Stempeln"], summary="Eine Buchung korrigieren",
             openapi_extra=x("stamp-correct", danger=True, note="Alle anderen Felder der Buchung bleiben, wie sie in ClickTime sind."))
    def korrigieren(body: Korrektur, employee_no: str = NR, number: str = Pfad(..., max_length=60, examples=["12345"]),
                    probelauf: bool = TROCKEN) -> dict:
        if not probelauf:
            fa.schreib_check()
        alt = next((r for r in ct._tag(employee_no, body.day) if text(r.get("number")) == number), None)
        if alt is None:
            raise HTTPException(404, "Diese Buchung gibt es an diesem Tag nicht")
        if body.hours is None and not (body.time_from and body.time_to):
            raise HTTPException(400, "Beginn und Ende oder die Stunden angeben")
        neu = {"day": body.new_day or body.day, "time_from": body.time_from + ":00" if body.time_from else None,
               "time_to": body.time_to + ":00" if body.time_to else None,
               "hours": body.hours if body.hours is not None else stunden(body.time_from or "", body.time_to or "")}
        eintrag = ct.ergaenzt(alt, **neu, **({"notes": body.notes} if body.notes is not None else {}))
        if probelauf:
            return {"probelauf": True, "aufruf": "PUT /entries", "body": [eintrag], "geaendert": False}
        ct.senden("PUT", eintrag)
        return {"geaendert": True, "number": number}
