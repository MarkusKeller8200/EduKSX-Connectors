"""Weg über die Weboberfläche von CMI (#317). Ohne Netzwerk, alles erfunden."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cmi_api import web  # noqa: E402
from cmi_api.client import CMIConfig, CMIFehler, SessionAbgelaufen  # noqa: E402

API = "https://proxy.cmicloud.ch/schule/webapiprivate/api"
G1, G2 = "11111111-2222-4333-8444-555555555555", "aaaaaaaa-2222-4333-8444-555555555555"


def client(antworten, gesehen: list) -> web.CMIWebClient:
    def antwort(r: httpx.Request) -> httpx.Response:
        assert r.headers["authorization"] == "Bearer tok"
        name = r.url.path.rsplit("/", 1)[-1]
        gesehen.append((name, json.loads(r.content) if r.headers.get("content-type") == "application/json" else r.content))
        a = antworten[name]
        return httpx.Response(200, json=a.pop(0) if isinstance(a, list) else a)
    c = web.CMIWebClient(CMIConfig(base_url=API, mandant="schule", token="tok"), httpx.MockTransport(antwort))
    c.gueltig_bis(time.time() + 600)
    return c


def test_suche_prueft_gleichheit_nach_und_entschaerft_anfuehrungszeichen() -> None:
    gesehen: list = []
    c = client({"ExecuteFacetedSearch": {"totalCount": 2, "hits": [{"guid": G1}, {"guid": G2}], "entities": [
        {"guid": G1, "nachname": "Muster", "pLZ": "8180"}, {"guid": G2, "nachname": "Mustermann"}]}}, gesehen)
    assert c.gleich(nachname='x"] OR a["') == 'nachname["x   OR a"]'
    treffer = c.suchen("Kontakt", c.gleich(nachname="Muster"))
    assert [t["guid"] for t in treffer] == [G1] and treffer[0]["plz"] == "8180"
    assert gesehen[0][1]["tentaQl"] == '(Kontakt WHERE nachname["Muster"])'


def test_aendern_sendet_nur_unterschiede() -> None:
    gesehen: list = []
    c = client({"GetEntities": {"entities": [{"guid": G1, "typeKey": "Kontakt", "objVersion": 3, "nachname": "Alt", "ort": "Bülach"}]},
                "InsertOrUpdate": {}}, gesehen)
    c.aendern("Kontakt", G1, {"nachname": "Neu", "ort": "Bülach"})
    assert gesehen[-1] == ("InsertOrUpdate", {G1: {"guid": G1, "objVersion": 3, "typeKey": "Kontakt", "nachname": "Neu"}})
    c.aendern("Kontakt", G1, {"ort": "Bülach"})
    assert [n for n, _ in gesehen].count("InsertOrUpdate") == 1


def test_assistent_bricht_vor_dem_anlegen_ab_wenn_felder_fehlen() -> None:
    gesehen: list = []
    c = client({"ExecuteAction": [{"wizard": {"steps": [{}], "f": ["obj_1_nachname", "takenotice_step_1"]}}]}, gesehen)
    with pytest.raises(CMIFehler, match="nichts angelegt: vorname"):
        c.anlegen("Kontakt", {"nachname": "Muster", "vorname": "Mia"})
    assert len(gesehen) == 1


def test_assistent_legt_an() -> None:
    gesehen: list = []
    c = client({"ExecuteAction": [{"wizard": {"steps": [{}], "f": ["obj_1_nachname", "takenotice_step_1"]}}, {"progressInfoToken": "p"}],
                "GetProgressInfo": {"state": "Complete", "result": {"guid": G2}}}, gesehen)
    assert c.anlegen("Kontakt", {"nachname": "Muster"}) == G2
    assert gesehen[1][1]["state"] == {"obj_1_nachname": "Muster", "takenotice_step_1": True}


def test_nie_loeschen_nie_fremde_adresse_und_ablauf() -> None:
    c = client({"GetEntities": {"entities": [{"guid": G1, "downloadUrl": "https://boese.example/x"}]}}, [])
    with pytest.raises(RuntimeError, match="löscht nie"):
        c._http.request("DELETE", f"{API}/core/x")
    with pytest.raises(web.AnmeldungFehlgeschlagen, match="fremde Adresse"):
        c.datei(G1)
    c.gueltig_bis(time.time() - 1)
    with pytest.raises(SessionAbgelaufen):
        c.lesen("Kontakt", G1)
