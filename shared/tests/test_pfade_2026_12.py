"""Pfade auf Englisch (#250, Vertrag 2.0): alte Pfade liefern 404, neue Pfade tragen das Präfix /api/v1 und keinen
deutschen Pfadteil der Zuordnung (``docs/pfade-2026-12.json``)."""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
ZUORDNUNG = json.loads((REPO / "docs" / "pfade-2026-12.json").read_text(encoding="utf-8"))

# Läuft in apis/<name>: App laden, alte Pfade abfragen (Platzhalter durch «1» ersetzen), neue Pfade der Beschreibung
SKRIPT = """
import json, sys
from starlette.testclient import TestClient
sys.path.insert(0, {repo!r})
from shared.plugin_export import api_info, manifest
from {paket}.app import app
alt = json.loads({alt!r})
c = TestClient(app, raise_server_exceptions=False)
codes = {{}}
for methode, pfad in alt:
    codes[methode + " " + pfad] = c.request(methode, pfad.replace("{{", "").replace("}}", "")).status_code
m = manifest(app.openapi(), api_info("."))
print(json.dumps({{"codes": codes, "pfade": [e["path"] for e in m["service"]["endpoints"]]}}))
"""


@pytest.mark.parametrize("api", sorted(ZUORDNUNG))
def test_alte_pfade_404_und_neue_pfade_englisch(api):
    zeilen = ZUORDNUNG[api]
    alt = [(r["methode"], re.sub(r"\{[^}]+\}", "1", r["alt"])) for r in zeilen]
    paket = api.lstrip("_") + "_api"
    code = SKRIPT.format(repo=str(REPO), paket=paket, alt=json.dumps(alt))
    r = subprocess.run([sys.executable, "-c", code], cwd=REPO / "apis" / api, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-800:]
    aus = json.loads(r.stdout.strip().splitlines()[-1])
    # 1. jeder alte Pfad (ausser identischem) liefert 404, auch mit eingesetztem Wert
    nicht_404 = {k: v for k, v in aus["codes"].items() if v != 404}
    assert not nicht_404, nicht_404
    # 2. jeder neue Pfad der Zuordnung ist da (spätere Endpunkte kommen dazu), Präfix, kein deutscher Pfadteil
    assert not Counter(z["neu"] for z in zeilen) - Counter(aus["pfade"])
    deutsch = {t for z in zeilen for t in z["alt"].split("/") if t and not t.startswith("{")}
    englisch = {t for z in zeilen for t in z["neu"].split("/") if t and not t.startswith("{")}
    for pfad in aus["pfade"]:
        assert pfad.startswith("/api/v1/"), pfad
        uebrig = [t for t in pfad.split("/") if t in deutsch - englisch]
        assert not uebrig, (pfad, uebrig)


def test_zuordnung_ist_eindeutig():
    for api, zeilen in ZUORDNUNG.items():
        neu = [(z["methode"], z["neu"]) for z in zeilen]
        assert len(neu) == len(set(neu)), f"{api}: zwei Endpunkte fallen auf dieselbe Methode und denselben Pfad"
        assert len({(z["methode"], z["alt"]) for z in zeilen}) == len(zeilen)
