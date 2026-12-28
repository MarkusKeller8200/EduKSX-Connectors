#!/usr/bin/env python3
"""Alle Prüfungen des Repos: Tests jeder API in apis/<name>/, gültige Version in deren api.json, gültige
Plugin-Beschreibung (#42: jeder Endpunkt beschrieben, schreibende mit «danger», Version = api.json) sowie Tests von
shared/, der Testplattform und des Connector-Servers (server/).

    python3 pruefen.py              alles
    python3 pruefen.py escola       nur eine API (bzw. «testplattform», «shared», «server»)

Jede API läuft in ihrem eigenen Ordner (eigene Abhängigkeiten, eigenes Paket). Fehlen die Pakete einer API,
zuerst `pip install -r apis/<name>/requirements.txt`.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
from shared import profil, vertragsstand  # noqa: E402
from shared.plugin_export import manifest, pruefen as manifest_pruefen  # noqa: E402

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
PFAD_PRAEFIX = "/api/v1"  # alle fachlichen Endpunkte (technische wie /up, /health, /plugin.json bleiben an der Wurzel)


def apis(auswahl: list[str]) -> list[Path]:
    alle = sorted(p for p in (HIER / "apis").iterdir() if p.is_dir() and (p / "api.json").exists())
    return [p for p in alle if not auswahl or p.name in auswahl]


def plugin_pruefen(api: Path, info: dict, stand_schreiben: bool = False) -> list[str]:
    """OpenAPI der API erzeugen (ohne Netzwerk), daraus das Plugin-Manifest, dann prüfen und mit dem abgelegten
    Stand des Vertrags vergleichen (``apis/<name>/vertrag.json``, #249)."""
    paket = f"{info.get('name', api.name).lstrip('_')}_api"
    code = f"import json; from {paket}.app import app; print(json.dumps(app.openapi()))"
    r = subprocess.run([sys.executable, "-c", code], cwd=api, capture_output=True, text=True)
    if r.returncode != 0:
        return [f"{api.name}: OpenAPI nicht erzeugbar: {r.stderr.strip().splitlines()[-1] if r.stderr else '?'}"]
    m = manifest(json.loads(r.stdout), info)
    probleme = manifest_pruefen(m, info)
    probleme += [f"{e.get('method')} {e.get('path')}: fachliche Pfade beginnen mit {PFAD_PRAEFIX} (Vertrag 2.0, #250)"
                 for e in (m.get("service") or {}).get("endpoints") or []
                 if not str(e.get("path")).startswith(PFAD_PRAEFIX + "/")]
    for name in profil.namen(api.name):  # Ausschnitt, auf den sich Module verlassen (#285)
        probleme += profil.pruefen(m, name)
    neu = vertragsstand.stand(m)
    if stand_schreiben:
        probleme += vertragsstand.schreiben(api, neu)
    else:
        probleme += vertragsstand.vergleichen(vertragsstand.lesen(api), neu)
    print(f"Plugin-Beschreibung: {len(m['service']['endpoints'])} Endpunkte, "
          f"{'in Ordnung' if not probleme else f'{len(probleme)} Probleme'}")
    return [f"{api.name}: {p}" for p in probleme]


def weitere(auswahl: list[str]) -> list[Path]:
    return [p for p in (HIER / "shared", HIER / "testplattform", HIER / "server")
            if (p / "tests").is_dir() and (not auswahl or p.name in auswahl)]


def testplattform_dev(auswahl: list[str]) -> list[str]:
    """Testplattform DEV (Laravel, #209): PHP-Tests nur, wenn vendor/ installiert ist und PHP 8.5 vorhanden ist;
    sonst Hinweis (die Python-CI hat kein PHP 8.5)."""
    ordner = HIER / "testplattform-dev"
    if auswahl and "testplattform-dev" not in auswahl or not (ordner / "composer.json").is_file():
        return []
    print("\n=== testplattform-dev ===", flush=True)
    php = shutil.which("php")
    if not (ordner / "vendor").is_dir() or php is None:
        print("übersprungen (composer install bzw. PHP fehlt)")
        return []
    v = subprocess.run([php, "-r", "echo PHP_VERSION_ID;"], capture_output=True, text=True).stdout.strip()
    if not v.isdigit() or int(v) < 80500:
        print("übersprungen (braucht PHP 8.5)")
        return []
    return [] if subprocess.run([php, "artisan", "test"], cwd=ordner).returncode == 0 else ["testplattform-dev: Tests fehlgeschlagen"]


def main() -> int:
    fehler = []
    stand_schreiben = "--stand-schreiben" in sys.argv[1:]
    auswahl = [a for a in sys.argv[1:] if not a.startswith("--")]
    liste = apis(auswahl)
    if not liste and not weitere(auswahl) and auswahl != ["testplattform-dev"]:
        print("Keine API gefunden (apis/<name>/api.json).")
        return 1
    for ordner in weitere(auswahl):
        print(f"\n=== {ordner.name} ===", flush=True)
        if subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ordner).returncode != 0:
            fehler.append(f"{ordner.name}: Tests fehlgeschlagen")
    fehler += testplattform_dev(auswahl)
    for api in liste:
        print(f"\n=== {api.name} ===", flush=True)
        try:
            version = json.loads((api / "api.json").read_text(encoding="utf-8")).get("version", "")
        except ValueError as e:
            version = ""
            print(f"api.json ungültig: {e}")
        else:
            fehler += plugin_pruefen(api, json.loads((api / "api.json").read_text(encoding="utf-8")), stand_schreiben)
        if not SEMVER.match(str(version)):
            fehler.append(f"{api.name}: api.json ohne gültige Version (z. B. 1.2.0)")
        if (api / "tests").is_dir():
            r = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=api)
            if r.returncode != 0:
                fehler.append(f"{api.name}: Tests fehlgeschlagen")
        else:
            fehler.append(f"{api.name}: Ordner tests/ fehlt")
    print()
    for f in fehler:
        print("✗", f)
    print("✓ alle Prüfungen bestanden" if not fehler else f"{len(fehler)} Fehler")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
