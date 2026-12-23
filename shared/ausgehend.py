"""Schutz der ausgehenden Aufrufe an Fremdsysteme (#298, API-Richtlinie C8 «SSRF»).

Jeder HTTP-Client der APIs läuft über ``transport()``. Vor jedem Aufruf wird das Ziel geprüft:

- nur ``https`` auf Port 443, keine Zugangsdaten in der Adresse,
- der Name wird einmal aufgelöst; zeigt eine der Adressen ins interne Netz (privat, Loopback, Link-Local, Metadaten-
  dienste, reservierte Bereiche, auch in IPv6 eingebettet), geht nichts hinaus,
- verbunden wird genau mit den geprüften Adressen (gegen DNS-Rebinding); Zertifikat und SNI gelten weiter für den Namen,
- Proxys aus der Umgebung (``HTTPS_PROXY``) gelten nicht, sonst löste der Proxy den Namen selbst auf.

Die Prüfung sitzt im Transport und nicht bei den Einstellungen: So gilt sie auch für Adressen, die ein Fremdsystem in
seiner Antwort liefert (z. B. ``documentUrl`` von Deepsign, ``next`` vom SL-Planer), und für jede Weiterleitung.

Ausnahme für Systeme im eigenen Netz: ``CONNECTORS_INTERNE_ZIELE=jamf.schule.example:8443,http://inventar.schule.example``.
Ein Eintrag gilt genau für Schema, Name und Port (ohne Schema ``https``, ohne Port 443 bzw. 80) und für alle APIs dieses
Servers, nie aber für Sitzungen des öffentlichen Dienstes (``server/dienst``), weil dort die angemeldete Person eine
Adresse angeben kann. Link-Local-Adressen, bekannte Metadatendienste und IPv6 mit eingebetteter IPv4-Adresse bleiben immer gesperrt.
"""
from __future__ import annotations

import ipaddress
import logging
import os
import socket
import threading
import time
import zlib
from collections.abc import Iterator
from typing import Callable

import httpx

from shared import sitzung
from shared.vertrag import aktuelle_id

EINSTELLUNG = "CONNECTORS_INTERNE_ZIELE"
log = logging.getLogger("connectors.ausgehend")
# httpx/httpcore protokollieren sonst jede Adresse samt Abfrageteil (Kennungen, Token) → nur Warnungen
for _name in ("httpx", "httpcore"):
    logging.getLogger(_name).setLevel(logging.WARNING)

# Nicht öffentliche Bereiche, die ``is_global`` je nach Python-Version durchlässt, vor allem Formen mit eingebetteter
# IPv4-Adresse (IPv4-kompatibel, NAT64, 6to4, Teredo); gleiche Liste wie ``UrlGuard`` in EduKSX-Ident
_GESPERRT = tuple(ipaddress.ip_network(n) for n in (
    "0.0.0.0/8", "100.64.0.0/10", "192.0.0.0/24", "192.88.99.0/24", "198.18.0.0/15",
    "::/96", "64:ff9b::/96", "64:ff9b:1::/48", "100::/64", "2001::/32", "2002::/16", "fec0::/10"))
# Auch für eingetragene interne Ziele gesperrt: Metadatendienste ausserhalb von Link-Local, eingebettete IPv4-Adressen
_IMMER_GESPERRT = tuple(ipaddress.ip_network(n) for n in (
    "0.0.0.0/8", "100.100.100.200/32", "fd00:ec2::/32", "64:ff9b::/96", "64:ff9b:1::/48", "2001::/32", "2002::/16"))
_PORTS = {"https": 443, "http": 80}

ANTWORT_GRENZE = 60 * 1024 * 1024  # Bytes je Antwort im öffentlichen Dienst
ANTWORT_SEKUNDEN = 180  # Höchstdauer je Antwort im öffentlichen Dienst: ein tröpfelnder Server soll keinen Thread belegen

Aufloesung = Callable[[str, int], list[str]]


class ZielGesperrt(httpx.TransportError):
    """Das Ziel ist nicht erlaubt; es wurde nichts gesendet. Die Meldung nennt weder Name noch Adresse."""


class UnerwarteteAntwort(httpx.HTTPError):
    """Das Fremdsystem antwortet in einer anderen Form als erwartet; nach aussen 502 (``vertrag.status_fuer``)."""


def objekt(d: object) -> dict:
    """Stellt sicher, dass die gelesene JSON-Antwort ein Objekt ist. Die Meldung nennt keine Inhalte."""
    if not isinstance(d, dict):
        raise UnerwarteteAntwort(f"JSON-Objekt erwartet, erhalten: {type(d).__name__}")
    return d


def _ip(adresse: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    ip = ipaddress.ip_address(adresse.split("%", 1)[0])
    return getattr(ip, "ipv4_mapped", None) or ip  # ::ffff:a.b.c.d: die eingebettete Adresse zählt


def oeffentlich(adresse: str) -> bool:
    """Öffentliche Adresse (nicht privat, lokal, reserviert oder Multicast)?"""
    try:
        ip = _ip(adresse)
    except ValueError:
        return False
    if ip.is_multicast or not ip.is_global:
        return False
    return not any(ip in netz for netz in _GESPERRT if netz.version == ip.version)


def _intern_erlaubt(adresse: str) -> bool:
    """Adresse, die ein ausdrücklich eingetragenes internes Ziel haben darf."""
    try:
        ip = _ip(adresse)
    except ValueError:
        return False
    if ip.is_link_local or ip.is_multicast or ip.is_unspecified:
        return False
    return not any(ip in netz for netz in _IMMER_GESPERRT if netz.version == ip.version)


def _aufloesen(host: str, port: int) -> list[str]:
    return list(dict.fromkeys(str(e[4][0]) for e in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)))


def interne_ziele() -> set[tuple[str, str, int]]:
    """Einträge aus ``CONNECTORS_INTERNE_ZIELE`` als (Schema, Name, Port); Ungültiges zählt nicht."""
    aus: set[tuple[str, str, int]] = set()
    for eintrag in os.environ.get(EINSTELLUNG, "").split(","):
        schema, trenner, rest = eintrag.strip().lower().rpartition("://")
        schema = schema if trenner else "https"
        name, doppelpunkt, port = rest.rstrip("/").partition(":")
        if name and schema in _PORTS and (port.isdecimal() or not doppelpunkt):
            aus.add((schema, name, int(port) if port else _PORTS[schema]))
    return aus


class _Begrenzt(httpx.SyncByteStream):
    """Bricht ab, wenn ein Fremdsystem mehr liefert als erlaubt (nur im öffentlichen Dienst, gegen vollen Speicher).

    Gezählt wird der entpackte Inhalt: Komprimierte Antworten packt der Strom selbst in begrenzten Stücken aus, sonst
    könnte eine kleine Antwort den Speicher beim Auspacken füllen."""

    STUECK = 256 * 1024

    def __init__(self, innen: httpx.SyncByteStream, grenze: int, request: httpx.Request, kodierung: str = ""):
        self._innen, self._grenze, self._request = innen, grenze, request
        # 32: gzip- oder zlib-Kopf selbst erkennen
        self._auspacker = zlib.decompressobj(zlib.MAX_WBITS | 32) if kodierung else None

    def _stuecke(self) -> Iterator[bytes]:
        for teil in self._innen:
            if self._auspacker is None:
                yield teil
                continue
            while teil:
                try:
                    stueck = self._auspacker.decompress(teil, self.STUECK)
                except zlib.error as e:
                    raise httpx.DecodingError("Antwort des Fremdsystems nicht lesbar", request=self._request) from e
                teil = self._auspacker.unconsumed_tail
                if stueck:
                    yield stueck

    def __iter__(self) -> Iterator[bytes]:
        summe = 0
        ende = time.monotonic() + ANTWORT_SEKUNDEN
        for stueck in self._stuecke():
            summe += len(stueck)
            if time.monotonic() > ende:
                raise httpx.ReadTimeout("Antwort des Fremdsystems dauert zu lange", request=self._request)
            if summe > self._grenze:
                raise httpx.ReadError("Antwort des Fremdsystems zu gross", request=self._request)
            yield stueck

    def close(self) -> None:
        self._innen.close()


def _begrenzen(antwort: httpx.Response, anfrage: httpx.Request) -> None:
    kodierung = antwort.headers.get("content-encoding", "").strip().lower()
    if kodierung in ("", "identity"):
        kodierung = ""
    elif kodierung not in ("gzip", "x-gzip", "deflate"):
        antwort.close()
        raise httpx.DecodingError("Unbekannte Kodierung der Antwort", request=anfrage)
    else:
        del antwort.headers["content-encoding"]
        if "content-length" in antwort.headers:
            del antwort.headers["content-length"]
    antwort.stream = _Begrenzt(antwort.stream, ANTWORT_GRENZE, anfrage, kodierung)  # type: ignore[arg-type]


class GeprueftesZiel(httpx.BaseTransport):
    """Transport für ``httpx.Client``: prüft das Ziel und verbindet nur mit den geprüften Adressen."""

    def __init__(self, aufloesen: Aufloesung = _aufloesen,
                 innen: Callable[[], httpx.BaseTransport] = httpx.HTTPTransport):
        self._aufloesen = aufloesen
        self._innen = innen
        # Je Name ein eigener Verbindungsvorrat: Verbunden wird mit der IP-Adresse, zwei Namen auf derselben Adresse
        # dürfen sich keine Verbindung (und damit kein geprüftes Zertifikat) teilen.
        self._je_host: dict[str, httpx.BaseTransport] = {}
        self._zuletzt: dict[str, str] = {}
        self._lock = threading.Lock()

    def _gesperrt(self, grund: str, request: httpx.Request) -> ZielGesperrt:
        log.warning("%s Ziel gesperrt: %s", aktuelle_id(), grund)
        return ZielGesperrt(f"Ziel gesperrt: {grund}", request=request)

    def pruefen(self, request: httpx.Request) -> tuple[str, list[str]]:
        """(Name, geprüfte IP-Adressen); sonst ``ZielGesperrt``."""
        url = request.url
        host = url.raw_host.decode("ascii").lower()
        name = host.rstrip(".")
        port = url.port or _PORTS.get(url.scheme, 0)
        if not name or url.scheme not in _PORTS:
            raise self._gesperrt("keine gültige Adresse", request)
        if url.userinfo:
            raise self._gesperrt("Zugangsdaten in der Adresse", request)
        # Im öffentlichen Dienst kann die Adresse von der angemeldeten Person stammen: dort gibt es keine Ausnahmen
        intern = sitzung.aktuell() is None and (url.scheme, name, port) in interne_ziele()
        if not intern and url.scheme != "https":
            raise self._gesperrt("nur HTTPS erlaubt", request)
        if not intern and port != 443:
            raise self._gesperrt("nur Port 443 erlaubt", request)
        try:
            adressen = self._aufloesen(host, port)
        except (OSError, UnicodeError) as e:
            raise httpx.ConnectError("Name nicht auflösbar", request=request) from e
        if not adressen:
            raise httpx.ConnectError("Name nicht auflösbar", request=request)
        if not all((_intern_erlaubt if intern else oeffentlich)(a) for a in adressen):
            raise self._gesperrt("interne Adresse", request)
        return host, adressen

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        host, adressen = self.pruefen(request)
        if sitzung.aktuell() is not None:
            request.headers["Accept-Encoding"] = "gzip"
        with self._lock:
            innen = self._je_host.get(host)
            if innen is None:
                innen = self._je_host[host] = self._innen()
            zuletzt = self._zuletzt.get(host)
        adressen.sort(key=lambda a: a != zuletzt)  # bestehende Verbindung weiterverwenden
        fehler: httpx.TransportError | None = None
        for adresse in adressen:
            anfrage = httpx.Request(request.method, request.url.copy_with(host=adresse), headers=request.headers,
                                    stream=request.stream, extensions={**request.extensions, "sni_hostname": host})
            try:
                antwort = innen.handle_request(anfrage)
            except (httpx.ConnectError, httpx.ConnectTimeout) as e:  # noch nichts gesendet: nächste geprüfte Adresse
                fehler = e
                continue
            self._zuletzt[host] = adresse
            if sitzung.aktuell() is not None:
                _begrenzen(antwort, anfrage)
            return antwort
        assert fehler is not None
        raise fehler

    def close(self) -> None:
        with self._lock:
            offene, self._je_host = list(self._je_host.values()), {}
        for t in offene:
            t.close()


def transport(eigener: httpx.BaseTransport | None = None) -> httpx.BaseTransport:
    """Transport für einen Client zu einem Fremdsystem; ``eigener`` (Tests ohne Netzwerk) geht vor."""
    return eigener if eigener is not None else GeprueftesZiel()
