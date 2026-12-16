"""Gemeinsame Prüfung des API-Keys (#239)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from shared import zugang  # noqa: E402


def test_ohne_erwarteten_schluessel_ist_offen() -> None:
    assert zugang.schluessel_stimmt("", None)
    assert zugang.schluessel_stimmt(None, "irgendwas")


def test_richtiger_falscher_und_fehlender_schluessel() -> None:
    assert zugang.schluessel_stimmt("geheim-äöü", "geheim-äöü")
    assert not zugang.schluessel_stimmt("geheim", "geheim2")
    assert not zugang.schluessel_stimmt("geheim", "")
    assert not zugang.schluessel_stimmt("geheim", None)


def test_vergleich_in_konstanter_zeit(monkeypatch) -> None:
    aufrufe = []
    echt = zugang.hmac.compare_digest
    monkeypatch.setattr(zugang.hmac, "compare_digest", lambda a, b: aufrufe.append((a, b)) or echt(a, b))
    assert zugang.schluessel_stimmt("abc", "abc")
    assert aufrufe == [(b"abc", b"abc")]


def test_ohne_schluessel_und_pflicht() -> None:
    umgebung = {"ESCOLA_API_KEY": "x", "CMI_API_KEY": " ", "CONNECTORS_KEY_PFLICHT": "0"}
    assert zugang.ohne_schluessel(["escola", "cmi", "jamf"], umgebung) == ["cmi", "jamf"]
    assert not zugang.schluessel_pflicht(umgebung)
    assert zugang.schluessel_pflicht({})


def test_alle_apis_nutzen_das_gemeinsame_modul() -> None:
    """Kein eigener Vergleich mit != mehr in den APIs."""
    wurzel = Path(__file__).resolve().parents[2]
    for datei in [*wurzel.glob("apis/*/*_api/app.py"), wurzel / "shared" / "fremd_api.py"]:
        text = datei.read_text(encoding="utf-8")
        assert "x_api_key !=" not in text, datei
        if "x_api_key" in text:
            assert "schluessel_stimmt(" in text, datei
