"""Anmeldung am SL-Planer mit Benutzername und Passwort, für den öffentlichen Dienst (``server/dienst``).

Der SL-Planer ist eine Rails-Anwendung mit üblichem Anmeldeformular (``/my/users/sign_in``, geprüft am 23.12.2026 ohne
Anmeldung). Die Angaben gehen einmal dorthin und werden danach verworfen; behalten wird nur das Sitzungs-Cookie.

ZU PRÜFEN (#202): ob die Datenschnittstelle mit diesem Cookie antwortet und unter welcher Adresse. Angenommen ist
``https://slplaner.ch``; der Dienst erlaubt eine andere Basisadresse.
"""
from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

import httpx

from .client import SLPlanerClient, SLPlanerConfig

from shared import ausgehend  # noqa: E402 – Suchpfad setzt client.py

BASIS = "https://slplaner.ch"
LOGIN = "/my/users/sign_in"


class AnmeldungFehlgeschlagen(RuntimeError):
    pass


class _Felder(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.versteckt: dict[str, str] = {}
        self.passwort = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "input":
            self.passwort = self.passwort or a.get("type") == "password"
            if a.get("type") == "hidden" and a.get("name"):
                self.versteckt[a["name"]] = a.get("value") or ""


def anmelden(benutzer: str, passwort: str, base_url: str = BASIS,
             transport: httpx.BaseTransport | None = None) -> SLPlanerClient:
    """Meldet sich an und gibt einen lesenden Client mit der angemeldeten Sitzung zurück."""
    base_url = (base_url or BASIS).rstrip("/")
    with httpx.Client(base_url=base_url, timeout=30.0, follow_redirects=False,
                      transport=ausgehend.transport(transport), headers={"User-Agent": "eduksx-slplaner-api"}) as http:
        r = http.get(LOGIN)
        f = _Felder()
        f.feed(r.text if r.status_code == 200 else "")
        if not f.passwort or "authenticity_token" not in f.versteckt:
            raise AnmeldungFehlgeschlagen(f"SL-Planer zeigt kein Anmeldeformular ({r.status_code})")
        r = http.post(LOGIN, data={**f.versteckt, "user[username]": benutzer, "user[password]": passwort,
                                   "commit": "Anmelden"}, headers={"Referer": base_url + LOGIN})
        ziel = urlsplit(urljoin(base_url + LOGIN, r.headers.get("location", "")))
        # Rails leitet nach dem Anmelden weiter; bei falschen Angaben kommt das Formular wieder (200 bzw. 422)
        if not r.is_redirect or ziel.path.rstrip("/") == LOGIN:
            raise AnmeldungFehlgeschlagen("Benutzername oder Passwort ist falsch")
        if ziel.hostname != urlsplit(base_url).hostname:
            raise AnmeldungFehlgeschlagen("SL-Planer verweist auf eine fremde Adresse")
        cookies = httpx.Cookies(http.cookies)
    return SLPlanerClient(SLPlanerConfig(base_url=base_url), transport, cookies=cookies)
