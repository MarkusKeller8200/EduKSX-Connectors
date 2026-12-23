"""Sitzung einer Person (``shared/sitzung.py``) und Verhalten ausgehender Aufrufe darin (#317)."""
from __future__ import annotations

import gzip
import threading

import httpx
import pytest

from shared import ausgehend, sitzung
from shared.sitzung import Sitzung


def test_schalter_kommen_nur_aus_den_rechten(monkeypatch: pytest.MonkeyPatch) -> None:
    s = Sitzung("jamf", "api", {"base_url": "https://x.example", "SCHREIBEN": "1"}, ["dokumente"])
    assert s.wert("BASE_URL") == "https://x.example" and s.wert("DOKUMENTE") == "1"
    assert s.wert("SCHREIBEN") == s.wert("SCHUETZENSWERT") == s.wert("ZEUGNISSE") == "0"
    assert s.wert("FEHLT", "Vorgabe") == "Vorgabe"
    assert sitzung.schalter("jamf", "SCHREIBEN", True) is True  # ohne Sitzung gilt die Vorgabe
    with sitzung.mit(s):
        assert sitzung.schalter("jamf", "SCHREIBEN", True) is False
    with pytest.raises(ValueError):
        Sitzung("jamf", "api", {}, ["admin"])


def test_fremde_sitzung_bricht_ab_und_gilt_nur_im_eigenen_ablauf() -> None:
    s = Sitzung("jamf", "api", {})
    gesehen: list[object] = []
    with sitzung.mit(s):
        assert sitzung.aktuell("jamf") is s
        with pytest.raises(RuntimeError):
            sitzung.aktuell("escola")
        t = threading.Thread(target=lambda: gesehen.append(sitzung.aktuell()))
        t.start()
        t.join()
    assert gesehen == [None] and sitzung.aktuell() is None


def test_schliessen_verwirft_alles_und_zeigt_nie_werte() -> None:
    s = Sitzung("jamf", "api", {"client_secret": "streng-geheim"})
    zu: list[int] = []
    s.setzen("client", type("C", (), {"close": lambda self: zu.append(1)})())
    assert "streng-geheim" not in repr(s) + str(s)
    s.schliessen()
    assert zu == [1] and s.wert("CLIENT_SECRET") == "" and s.status == "beendet"


def _client(inhalt: bytes, kopf: dict[str, str], gesehen: list[httpx.Request]) -> httpx.Client:
    class Innen(httpx.BaseTransport):
        def handle_request(self, r: httpx.Request) -> httpx.Response:
            gesehen.append(r)
            return httpx.Response(200, headers=kopf, stream=httpx.ByteStream(inhalt))

    return httpx.Client(transport=ausgehend.GeprueftesZiel(lambda h, p: ["1.1.1.1"], Innen))


def test_antwort_wird_in_der_sitzung_begrenzt_auch_gepackt(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ausgehend, "ANTWORT_GRENZE", 1_000_000)
    gesehen: list[httpx.Request] = []
    klein, bombe = gzip.compress(b"Hallo"), gzip.compress(b"\0" * 5_000_000)
    assert len(bombe) < 10_000
    gz = {"content-encoding": "gzip"}
    with sitzung.mit(Sitzung("jamf", "api", {})):
        r = _client(klein, gz, gesehen).get("https://a.example/")
        assert r.content == b"Hallo" and "content-encoding" not in r.headers
        assert gesehen[0].headers["accept-encoding"] == "gzip"
        for inhalt, kopf in ((bombe, gz), (b"x" * 1_000_001, {})):
            with pytest.raises(httpx.ReadError):
                _client(inhalt, kopf, gesehen).get("https://a.example/")
        for inhalt, kopf in ((b"kein gzip", gz), (b"x", {"content-encoding": "br"})):
            with pytest.raises(httpx.DecodingError):
                _client(inhalt, kopf, gesehen).get("https://a.example/")
    assert len(_client(bombe, gz, gesehen).get("https://a.example/").content) == 5_000_000  # ohne Sitzung wie bisher


def test_interne_ziele_gelten_in_sitzungen_nicht(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ausgehend.EINSTELLUNG, "jamf.schule.example")
    ziel = ausgehend.GeprueftesZiel(lambda h, p: ["10.0.0.5"])
    anfrage = httpx.Request("GET", "https://jamf.schule.example/")
    assert ziel.pruefen(anfrage)[1] == ["10.0.0.5"]
    with sitzung.mit(Sitzung("jamf", "api", {})), pytest.raises(ausgehend.ZielGesperrt):
        ziel.pruefen(anfrage)
