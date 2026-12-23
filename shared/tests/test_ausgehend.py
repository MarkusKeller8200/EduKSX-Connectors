"""Schutz der ausgehenden Aufrufe (#298). Ohne Netzwerk: Auflösung und innerer Transport sind nachgebaut."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

import httpx
import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from shared import ausgehend  # noqa: E402

OEFFENTLICH = "93.184.215.14"
NAMEN = {
    "api.example": [OEFFENTLICH],
    "zwei.example": ["2606:2800:21f:cb07::1", OEFFENTLICH],
    "gemischt.example": [OEFFENTLICH, "10.0.0.5"],
    "intern.example": ["10.0.0.5"],
    "metadaten.example": ["169.254.169.254"],
    "localhost": ["127.0.0.1"],
    "aws.example": ["fd00:ec2::254"],
    "nat64.example": ["64:ff9b::a9fe:a9fe"],
}


class Innen(httpx.BaseTransport):
    def __init__(self, antwort=None):
        self.anfragen: list[httpx.Request] = []
        self.inhalte: list[bytes] = []
        self.antwort = antwort or (lambda r: httpx.Response(200, json={"ok": True}))

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        self.anfragen.append(request)
        self.inhalte.append(b"".join(request.stream))
        return self.antwort(request)


@pytest.fixture(autouse=True)
def _ohne_ausnahmen(monkeypatch) -> None:
    monkeypatch.delenv(ausgehend.EINSTELLUNG, raising=False)


def _client(innen: Innen, namen=None, **kw) -> httpx.Client:
    tabelle = NAMEN if namen is None else namen

    def aufloesen(host: str, port: int) -> list[str]:
        if host in tabelle:
            return list(tabelle[host])
        try:
            ausgehend._ip(host)
        except ValueError:
            raise OSError("unbekannt") from None
        return [host]

    return httpx.Client(transport=ausgehend.GeprueftesZiel(aufloesen, lambda: innen), **kw)


@pytest.mark.parametrize("ip", [
    "127.0.0.1", "10.1.2.3", "172.16.0.1", "192.168.1.1", "169.254.169.254", "100.64.0.1", "0.0.0.0", "192.0.0.8",
    "198.18.0.1", "224.0.0.1", "255.255.255.255", "::1", "::", "fe80::1", "fe80::1%eth0", "fd00:ec2::254", "ff02::1",
    "::ffff:10.0.0.1", "::ffff:127.0.0.1", "::7f00:1", "64:ff9b::a00:1", "2002:a00:1::", "2001:0:a00:1::", "fec0::1", "192.88.99.1",
    "kein-ip"])
def test_interne_adressen_gelten_nie_als_oeffentlich(ip: str) -> None:
    assert not ausgehend.oeffentlich(ip)


@pytest.mark.parametrize("ip", [OEFFENTLICH, "1.1.1.1", "2606:2800:21f:cb07::1", "::ffff:1.1.1.1"])
def test_oeffentliche_adressen(ip: str) -> None:
    assert ausgehend.oeffentlich(ip)


@pytest.mark.parametrize("url", [
    "http://api.example/x", "https://api.example:8443/x", "https://benutzer:geheim@api.example/x",
    "https://intern.example/x", "https://metadaten.example/latest", "https://gemischt.example/x", "https://localhost/x",
    "https://127.0.0.1/x", "https://[::1]/x", "https://[::ffff:10.0.0.1]/x"])
def test_gesperrte_ziele_senden_nichts(url: str, caplog) -> None:
    innen = Innen()
    with pytest.raises(ausgehend.ZielGesperrt) as e:
        _client(innen).get(url)
    assert innen.anfragen == []
    host = httpx.URL(url).host
    for text in (str(e.value), " ".join(z.getMessage() for z in caplog.records)):
        assert "gesperrt" in text and host not in text and "geheim" not in text


def test_verbindet_mit_der_geprueften_adresse_und_prueft_das_zertifikat_fuer_den_namen() -> None:
    innen = Innen()
    r = _client(innen).post("https://api.example/a%2Fb/c?x=1%7C2", json={"n": 1}, headers={"X-Probe": "ja"})
    assert r.json() == {"ok": True}
    a = innen.anfragen[0]
    assert a.url.host == OEFFENTLICH and a.url.raw_path == b"/a%2Fb/c?x=1%7C2"
    assert a.headers["host"] == "api.example" and a.headers["x-probe"] == "ja"
    assert a.extensions["sni_hostname"] == "api.example" and "timeout" in a.extensions
    assert innen.inhalte[0] == b'{"n":1}'
    assert str(r.request.url).startswith("https://api.example/"), "nach aussen bleibt der Name sichtbar"


def test_name_wird_je_aufruf_nur_einmal_aufgeloest() -> None:
    """DNS-Rebinding: Die zweite Auflösung zeigte ins interne Netz; sie findet gar nicht statt."""
    antworten = [[OEFFENTLICH], ["127.0.0.1"]]
    innen = Innen()
    client = httpx.Client(transport=ausgehend.GeprueftesZiel(lambda h, p: antworten.pop(0), lambda: innen))
    assert client.get("https://wechsel.example/").status_code == 200
    assert [a.url.host for a in innen.anfragen] == [OEFFENTLICH] and len(antworten) == 1
    with pytest.raises(ausgehend.ZielGesperrt):
        client.get("https://wechsel.example/")


def test_weitere_adresse_wenn_die_erste_nicht_antwortet() -> None:
    def antwort(r: httpx.Request) -> httpx.Response:
        if ":" in r.url.host:
            raise httpx.ConnectError("kein IPv6")
        return httpx.Response(200)

    innen = Innen(antwort)
    client = _client(innen)
    assert client.get("https://zwei.example/").status_code == 200
    assert client.get("https://zwei.example/").status_code == 200
    assert [":" in a.url.host for a in innen.anfragen] == [True, False, False], "danach zuerst die erreichbare"


def test_nach_dem_senden_kein_zweiter_versuch() -> None:
    def antwort(r: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("zu langsam")

    innen = Innen(antwort)
    with pytest.raises(httpx.ReadTimeout):
        _client(innen).post("https://zwei.example/", content=b"x")
    assert len(innen.anfragen) == 1


def test_weiterleitung_ins_interne_netz_wird_gesperrt() -> None:
    innen = Innen(lambda r: httpx.Response(302, headers={"Location": "https://metadaten.example/latest"}))
    with pytest.raises(ausgehend.ZielGesperrt):
        _client(innen, follow_redirects=True).get("https://api.example/")
    assert len(innen.anfragen) == 1


def test_unbekannter_name_ist_ein_verbindungsfehler() -> None:
    with pytest.raises(httpx.ConnectError):
        _client(Innen()).get("https://gibt-es-nicht.example/")


def test_je_name_eigener_verbindungsvorrat() -> None:
    erzeugt: list[Innen] = []

    def innen() -> Innen:
        erzeugt.append(Innen())
        return erzeugt[-1]

    client = httpx.Client(transport=ausgehend.GeprueftesZiel(lambda h, p: [OEFFENTLICH], innen))
    for host in ("a.example", "b.example", "a.example"):
        client.get(f"https://{host}/")
    assert [len(i.anfragen) for i in erzeugt] == [2, 1]


def test_ausnahme_fuer_eingetragene_interne_ziele(monkeypatch) -> None:
    monkeypatch.setenv(ausgehend.EINSTELLUNG, " http://Intern.example:8443 , localhost, metadaten.example,"
                       " aws.example, nat64.example, :1, x.example:abc, ftp://y.example")
    innen = Innen()
    client = _client(innen)
    assert client.get("http://intern.example:8443/").status_code == 200
    assert client.get("https://localhost/").status_code == 200
    for url in ("https://intern.example/", "https://intern.example:8443/", "http://localhost/", "https://localhost:9000/",
                "https://metadaten.example/", "https://aws.example/", "https://nat64.example/", "http://api.example/"):
        with pytest.raises(ausgehend.ZielGesperrt):
            client.get(url)
    assert ausgehend.interne_ziele() == {
        ("http", "intern.example", 8443), ("https", "localhost", 443), ("https", "metadaten.example", 443),
        ("https", "aws.example", 443), ("https", "nat64.example", 443)}


def test_jeder_client_der_apis_nutzt_den_schutz() -> None:
    """Neue Clients dürfen den Schutz nicht vergessen: ``httpx``-Aufrufe in apis/ und shared/ nur mit Transport."""
    dateien = [p for w in ("apis", "shared", "server") for p in (REPO / w).rglob("*.py") if "tests" not in p.parts]
    ohne, clients = [], 0
    for datei in dateien:
        if datei.name in ("ausgehend.py", "fremd_testhilfe.py"):
            continue
        text = datei.read_text(encoding="utf-8")
        for k in ast.walk(ast.parse(text)):
            if not (isinstance(k, ast.Call) and isinstance(k.func, ast.Attribute)
                    and isinstance(k.func.value, ast.Name) and k.func.value.id == "httpx"):
                continue
            if k.func.attr in ("get", "post", "put", "patch", "delete", "request", "stream", "AsyncClient"):
                ohne.append(f"{datei.name}:{k.lineno}")
            elif k.func.attr == "Client":
                clients += 1
                if not any(a.arg == "transport" for a in k.keywords) or "ausgehend.transport(" not in text:
                    ohne.append(f"{datei.name}:{k.lineno}")
    assert not ohne, f"ohne Schutz: {ohne}"
    assert clients >= 6


def test_troepfelnde_antwort_wird_abgebrochen(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ein Server, der Stück für Stück liefert, belegt keinen Thread auf Dauer."""
    zeit = iter(range(0, 10_000, 100))
    monkeypatch.setattr(ausgehend.time, "monotonic", lambda: next(zeit))
    anfrage = httpx.Request("GET", "https://fremd.example/")
    strom = ausgehend._Begrenzt(httpx.ByteStream(b"x"), 100, anfrage)
    strom._innen = [b"x"] * 50  # type: ignore[assignment]
    with pytest.raises(httpx.ReadTimeout):
        list(strom)
