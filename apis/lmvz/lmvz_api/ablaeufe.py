"""Abläufe aus dem Intranet-Plugin LMVZ: Lizenzübersicht der Schule und Artikel aus Links des Shops nachschlagen."""
from __future__ import annotations

import html
import re
from typing import Any
from urllib.parse import unquote, urlsplit

from fastapi import FastAPI, HTTPException, Path as Pfad, Query
from pydantic import BaseModel, ConfigDict, Field

from shared.fremd_api import FremdApi, teil

THEMEN = [{"name": "Auswertungen", "description": "Lizenzübersicht der Schule, Artikel aus Links nachschlagen."}]
SHOP = "shop.lmvz.ch"


class Links(BaseModel):
    model_config = ConfigDict(extra="forbid")
    urls: list[str] = Field(..., min_length=1, max_length=50, description="Links zu Artikelseiten auf shop.lmvz.ch",
                            examples=[["https://shop.lmvz.ch/de/Katalog/Beispielreihe/Beispielband-12345.html"]])


def produkt_pfad(url: str) -> tuple[str, str] | None:
    try:
        t = urlsplit(url.strip())
        if t.scheme != "https" or (t.hostname or "").lower() != SHOP or t.port not in (None, 443):
            return None
    except ValueError:
        return None
    m = re.fullmatch(r"/de/Katalog/([\w.~%-]+)/([\w.~%-]+)\.html", t.path, re.I | re.A)
    return (unquote(m[1]), unquote(m[2])) if m else None


def artikel(seite: str) -> dict[str, str | None]:
    """Angaben einer Artikelseite: Meta-Daten (Open Graph, product:price) und Seitentext."""
    def meta(*namen: str) -> str:
        for tag in re.findall(r"<meta\b[^>]*>", seite, re.I):
            werte = {k.lower(): v for k, _, v in re.findall(r"""([\w:-]+)\s*=\s*(["'])(.*?)\2""", tag, re.S)}
            if (werte.get("property") or werte.get("name") or "").lower() in namen:
                return html.unescape(werte.get("content", "")).strip()
        return ""

    def nur_text(t: str) -> str:
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", t))).strip()

    titel = meta("og:title")
    if not titel and (h1 := re.search(r"<h1[^>]*>(.*?)</h1>", seite, re.I | re.S)):
        titel = nur_text(h1[1])
    text = nur_text(re.sub(r"<(script|style)\b.*?</\1>", " ", seite, flags=re.I | re.S))
    isbn = re.search(r"(?<!\d)97[89][-\s]?(?:\d[-\s]?){9}\d(?!\d)", text)
    nr = re.search(r"Artikel(?:-?nummer|-?nr\.?)\D{0,20}(\d{5,7}\.\d{2})", text, re.I) or re.search(r"(?<![\d.])(\d{6}\.\d{2})(?![\d.])", text)
    return {"title": titel or None, "article_number": nr[1] if nr else None, "isbn": isbn[0] if isbn else None,
            "price": meta("product:price:amount", "meta-product:price:amount") or None}


def lizenzen(d: Any) -> list[dict]:
    """``licenseOverviewOneYearEP`` → Zeilen. Lizenzschlüssel werden nie übernommen."""
    zeilen = d.get("licenseOverviewOneYearEP") if isinstance(d, dict) else None

    def zahl(e: dict, *namen: str) -> int:
        return next((int(e[n]) for n in namen if isinstance(e.get(n), (int, float))), 0)

    return [{"media": e.get("fullMediaName") or e.get("mediaName"), "part": e.get("mediaPart"), "model": e.get("licenseModel"),
             "duration": e.get("licenseDuration"), "purchased": zahl(e, "numSlotsPurchased", "numSlotsTotal"), "assigned": zahl(e, "numSlotsAssigned"),
             "available": zahl(e, "numSlotsAvailableTotal"), "expired": zahl(e, "numSlotsExpired"), "validity": e.get("validityMsg")}
            for e in zeilen or [] if isinstance(e, dict)]


def einbinden(app: FastAPI, fa: FremdApi) -> None:
    app.openapi_tags = [*(app.openapi_tags or []), *THEMEN]

    @app.get("/api/v1/overview/schools/{org_id}/licenses", tags=["Auswertungen"], summary="Lizenzübersicht der Schule (nur Zahlen je Lehrmittel)",
             openapi_extra={"x-eduksx": {"id": "overview-licenses", "status": "partial"}})
    def uebersicht(org_id: str = Pfad(..., pattern=r"^[\w-]{1,64}$", description="Organisations-ID in LMVZ Digital", examples=["1234"]),
                   view: str = Query(..., pattern=r"^[\w-]{1,64}$", description="Pfadwert der Lizenzübersicht, sichtbar in LMVZ Digital", examples=["overview"])) -> dict:
        zeilen = lizenzen(fa.holen("POST", f"/rest/lizenzpakete/{teil(view)}/orgId/{teil(org_id)}", "/rest/lizenzpakete/{view}/orgId/{orgId}",
                                   body={"sorting": [], "offset": 0, "limit": 0}, host="digital"))
        return {"count": len(zeilen), "assigned": sum(z["assigned"] for z in zeilen), "available": sum(z["available"] for z in zeilen), "licenses": zeilen}

    @app.post("/api/v1/overview/articles", tags=["Auswertungen"], summary="Artikel aus Links des Shops nachschlagen (Titel, Nummer, ISBN, Preis)",
              openapi_extra={"x-eduksx": {"id": "overview-articles", "effect": "read", "danger": False}})
    def nachschlagen(body: Links) -> dict:
        aus, ausgelassen = [], []
        for url in dict.fromkeys(u.strip() for u in body.urls if u.strip()):
            if (p := produkt_pfad(url)) is None:
                ausgelassen.append(url)
                continue
            try:
                seite = fa.holen("GET", f"/de/Katalog/{teil(p[0])}/{teil(p[1])}.html", "/de/Katalog/{series}/{article}.html", roh=True)
            except HTTPException as f:
                aus.append({"url": url, "found": False, "error": str(f.detail)})
                continue
            nr = re.search(r"-(\d+)$", p[1])
            aus.append({"url": url, "found": True, **artikel(seite), "product_id": nr[1] if nr else None})
        return {"count": len(aus), "articles": aus, "skipped": ausgelassen}
