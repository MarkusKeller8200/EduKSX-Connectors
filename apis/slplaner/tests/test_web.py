"""Anmeldung über das Formular des SL-Planers (#317). Ohne Netzwerk, alles erfunden."""
from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import parse_qs

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from slplaner_api import web  # noqa: E402

FORMULAR = '<form><input type="hidden" name="authenticity_token" value="t1"><input type="password"></form>'


def planer(ziel: str = "/my/dashboard", formular: str = FORMULAR):
    def antwort(r: httpx.Request) -> httpx.Response:
        if r.method == "GET":
            return httpx.Response(200, html=formular, headers={"set-cookie": "_s=neu; path=/"})
        f = parse_qs(r.content.decode())
        assert f["authenticity_token"] == ["t1"] and r.headers["cookie"] == "_s=neu"
        if f["user[password]"] != ["richtig"]:
            return httpx.Response(422, html=formular)
        return httpx.Response(302, headers={"location": ziel, "set-cookie": "_s=angemeldet; path=/"})
    return httpx.MockTransport(antwort)


def test_anmelden_behaelt_nur_das_cookie() -> None:
    c = web.anmelden("lea", "richtig", transport=planer())
    assert dict(c._http.cookies) == {"_s": "angemeldet"}
    assert "richtig" not in repr(vars(c))


@pytest.mark.parametrize("passwort,transport,text", [
    ("falsch", planer(), "falsch"),
    ("richtig", planer(ziel=web.LOGIN), "falsch"),
    ("richtig", planer(ziel="https://boese.example/"), "fremde Adresse"),
    ("richtig", planer(formular="<p>Wartung</p>"), "kein Anmeldeformular"),
])
def test_abgelehnt(passwort: str, transport: httpx.BaseTransport, text: str) -> None:
    with pytest.raises(web.AnmeldungFehlgeschlagen, match=text):
        web.anmelden("lea", passwort, transport=transport)
