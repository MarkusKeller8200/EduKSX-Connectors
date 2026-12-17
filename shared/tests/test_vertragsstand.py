"""Abgelegter Stand des Vertrags und Vergleich (#249)."""
import json

from shared import vertragsstand
from shared.plugin_export import VERTRAG


def _manifest(endpunkte, vertrag=VERTRAG):
    return {"service": {"endpoints": [{"id": i, "method": m, "path": p} for i, m, p in endpunkte]},
            "x-eduksx": {"vertrag": vertrag}}


ALT = vertragsstand.stand(_manifest([("status", "GET", "/status"), ("geraete", "GET", "/geraete")]))


def test_stand_nennt_version_und_endpunkte_sortiert():
    assert ALT == {"vertrag": VERTRAG, "endpunkte": {"geraete": "GET /geraete", "status": "GET /status"}}


def test_gleicher_stand_ohne_fehler():
    assert vergleichen_mit([("status", "GET", "/status"), ("geraete", "GET", "/geraete")]) == []


def vergleichen_mit(endpunkte, vertrag=VERTRAG):
    return vertragsstand.vergleichen(ALT, vertragsstand.stand(_manifest(endpunkte, vertrag)))


def test_umbenannter_pfad_ohne_neue_version_ist_ein_fehler():
    fehler = vergleichen_mit([("status", "GET", "/status"), ("geraete", "GET", "/devices")])
    assert len(fehler) == 1 and "Bruch ohne höhere Vertragsversion" in fehler[0] and "/devices" in fehler[0]


def test_entfernter_endpunkt_und_geaenderte_methode_sind_brueche():
    fehler = vergleichen_mit([("status", "POST", "/status")])
    assert len(fehler) == 2 and all("Bruch" in f for f in fehler)


def test_bruch_mit_hoeherer_version_verlangt_nur_den_neuen_stand():
    fehler = vergleichen_mit([("status", "GET", "/status"), ("geraete", "GET", "/devices")], vertrag="1.1")
    assert fehler == ["vertrag.json ist veraltet (python3 pruefen.py --stand-schreiben)"]


def test_neuer_endpunkt_verlangt_den_neuen_stand_ohne_neue_version():
    fehler = vergleichen_mit([("status", "GET", "/status"), ("geraete", "GET", "/geraete"), ("neu", "GET", "/neu")])
    assert fehler == ["vertrag.json ist veraltet (python3 pruefen.py --stand-schreiben)"]


def test_tiefere_version_ist_ein_fehler():
    assert "tiefer" in vergleichen_mit([("status", "GET", "/status"), ("geraete", "GET", "/geraete")], vertrag="0.9")[0]


def test_fehlender_stand_ist_ein_fehler():
    assert vertragsstand.vergleichen(None, ALT) == ["vertrag.json fehlt (python3 pruefen.py --stand-schreiben)"]


def test_schreiben_legt_ab_und_verweigert_einen_bruch(tmp_path):
    assert vertragsstand.schreiben(tmp_path, ALT) == []
    assert json.loads((tmp_path / "vertrag.json").read_text(encoding="utf-8")) == ALT
    gebrochen = vertragsstand.stand(_manifest([("status", "GET", "/status")]))
    assert vertragsstand.schreiben(tmp_path, gebrochen) and vertragsstand.lesen(tmp_path) == ALT
    erweitert = vertragsstand.stand(_manifest([("status", "GET", "/status"), ("geraete", "GET", "/geraete"),
                                               ("neu", "GET", "/neu")]))
    assert vertragsstand.schreiben(tmp_path, erweitert) == [] and vertragsstand.lesen(tmp_path) == erweitert
