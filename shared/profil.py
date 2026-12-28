"""Profile der Connectors (EduKSX-Architektur `spec/v1`, SP10) gegen Beschreibung und Antworten einer API prüfen (#285)."""
from __future__ import annotations

import json
import re
from pathlib import Path

ORDNER = Path(__file__).resolve().parent / "profile"


def laden(name: str) -> dict:
    return json.loads((ORDNER / f"{name}.schema.json").read_text(encoding="utf-8"))


def namen(api: str) -> list[str]:
    """Profile, die für diese API gelten."""
    alle = sorted(p.name.removesuffix(".schema.json") for p in ORDNER.glob("*.schema.json"))
    return [n for n in alle if laden(n)["x-eduksx-profile"]["api"] == api]


def pruefen(manifest: dict, name: str) -> list[str]:
    """Bietet die Beschreibung (`/plugin.json`) alle Operationen des Profils mit Methode und Pfad an?"""
    p = laden(name)["x-eduksx-profile"]
    fehler = []
    vertrag = str((manifest.get("x-eduksx") or {}).get("vertrag"))
    if not re.fullmatch(rf"{re.escape(p['contract'])}\.\d+", vertrag):
        fehler.append(f"Profil {name}: verlangt den Vertrag {p['contract']}.x, die API führt {vertrag}")
    vorhanden = {(e.get("method"), e.get("path")) for e in (manifest.get("service") or {}).get("endpoints") or []}
    fehler += [f"Profil {name}: Operation «{o['key']}» fehlt ({o['method']} {o['path']})"
               for o in p["operations"] if (o["method"], o["path"]) not in vorhanden]
    return fehler


def abweichungen(name: str, daten, baustein: str | None = None) -> list[str]:
    """Daten gegen einen Baustein (`$defs`) des Profils prüfen, ohne Baustein die Beschreibung gegen das ganze Schema.
    Nur für Tests: braucht `jsonschema`. Nennt Ort und Regel, nie den Wert."""
    from jsonschema import Draft202012Validator
    schema = laden(name)
    if baustein:
        schema = {"$schema": schema["$schema"], "$defs": schema["$defs"], "$ref": f"#/$defs/{baustein}"}
    return [f"{e.json_path}: {e.validator}" for e in Draft202012Validator(schema).iter_errors(daten)]
