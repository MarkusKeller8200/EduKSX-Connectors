"""Abgelegter Stand des Vertrags je API und Vergleich in der CI (#249).

Jede API führt in ``apis/<name>/vertrag.json`` den Stand, den Abnehmer kennen: die Vertragsversion und je Endpunkt
die ID mit Methode und Pfad. ``pruefen.py`` vergleicht die erzeugte Beschreibung (``/plugin.json``) damit:

- **Bruch** (Endpunkt fehlt, Methode oder Pfad geändert) ohne höhere Vertragsversion: Fehler.
- Jede andere Abweichung (neuer Endpunkt, Bruch mit höherer Version): Der Stand ist veraltet und wird mit
  ``python3 pruefen.py --stand-schreiben`` neu abgelegt; die Änderung steht damit im Pull Request.
"""
from __future__ import annotations

import json
from pathlib import Path

DATEI = "vertrag.json"


def stand(manifest: dict) -> dict:
    """Stand aus einer Plugin-Beschreibung: Version und Endpunkte (ID → «METHODE Pfad»), nach ID sortiert."""
    endpunkte = {str(e.get("id")): f"{str(e.get('method', 'GET')).upper()} {e.get('path')}"
                 for e in (manifest.get("service") or {}).get("endpoints") or []}
    return {"vertrag": str((manifest.get("x-eduksx") or {}).get("vertrag") or ""),
            "endpunkte": dict(sorted(endpunkte.items()))}


def _version(wert: str) -> tuple[int, ...]:
    try:
        return tuple(int(t) for t in str(wert).split("."))
    except ValueError:
        return ()


def brueche(alt: dict, neu: dict) -> list[str]:
    """Änderungen, die einen Abnehmer brechen: Endpunkt entfernt oder Methode bzw. Pfad geändert."""
    liste = []
    for kennung, wert in (alt.get("endpunkte") or {}).items():
        aktuell = (neu.get("endpunkte") or {}).get(kennung)
        if aktuell is None:
            liste.append(f"Endpunkt «{kennung}» ({wert}) fehlt")
        elif aktuell != wert:
            liste.append(f"Endpunkt «{kennung}»: {wert} → {aktuell}")
    return liste


def vergleichen(alt: dict | None, neu: dict) -> list[str]:
    """Fehlerliste für ``pruefen.py``; leer = abgelegter Stand und Beschreibung stimmen überein."""
    if alt is None:
        return [f"{DATEI} fehlt (python3 pruefen.py --stand-schreiben)"]
    if alt == neu:
        return []
    gebrochen = brueche(alt, neu)
    if gebrochen and not _version(neu.get("vertrag", "")) > _version(alt.get("vertrag", "")):
        return [f"Bruch ohne höhere Vertragsversion (abgelegt {alt.get('vertrag') or '–'}): {b}" for b in gebrochen]
    if _version(neu.get("vertrag", "")) < _version(alt.get("vertrag", "")):
        return [f"Vertragsversion {neu.get('vertrag')} ist tiefer als der abgelegte Stand {alt.get('vertrag')}"]
    return [f"{DATEI} ist veraltet (python3 pruefen.py --stand-schreiben)"]


def lesen(api_ordner: str | Path) -> dict | None:
    pfad = Path(api_ordner) / DATEI
    if not pfad.is_file():
        return None
    return json.loads(pfad.read_text(encoding="utf-8"))


def schreiben(api_ordner: str | Path, neu: dict) -> list[str]:
    """Stand ablegen. Ein Bruch ohne höhere Vertragsversion wird nicht abgelegt (Fehlerliste)."""
    alt = lesen(api_ordner)
    if alt is not None:
        fehler = [f for f in vergleichen(alt, neu) if not f.startswith(DATEI)]
        if fehler:
            return fehler
    (Path(api_ordner) / DATEI).write_text(json.dumps(neu, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return []
