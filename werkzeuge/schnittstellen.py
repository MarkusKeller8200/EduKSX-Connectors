#!/usr/bin/env python3
"""Erzeugt ``apis/<name>/<name>_api/schnittstelle.tsv`` aus den offiziellen Beschreibungen der Hersteller.

    pip install pyyaml
    python3 werkzeuge/schnittstellen.py jamf confluence     # holen, vergleichen, schreiben
    python3 werkzeuge/schnittstellen.py --pruefen           # nur zeigen, was sich beim Hersteller geändert hat
    python3 werkzeuge/schnittstellen.py --aus /tmp/spec …   # bereits geholte Dateien verwenden (Name = URL ohne Sonderzeichen)

Jede Zeile ist ein offizieller Aufruf mit dem Recht, das er im öffentlichen Service braucht (Bedeutung in
``shared/katalog.py``). Das Recht folgt aus Methode und den Regeln unten; die erste passende Regel je Recht zählt. Nach
einem Lauf die Änderungen im Diff ansehen: Neue Aufrufe mit Kennwörtern, Versand oder Löschwirkung brauchen eine Regel.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from shared.katalog import METHODEN, RECHTE, Schnittstelle  # noqa: E402

Zeile = tuple[str, str, str, str, str, str]  # Methode, Pfad, Titel, Inhalt, Parameter, Felder


@dataclass
class System:
    quellen: tuple[tuple[str, str], ...]             # (Adresse der Beschreibung, Anfang vor jedem Pfad)
    titel: str
    format: str = "openapi"
    lesend: str = r"(?!)"                            # POST-Aufrufe, die nichts ändern
    regeln: tuple[tuple[str, str], ...] = ()         # (Recht, Ausdruck auf «METHODE Pfad»)
    gesperrt: tuple[tuple[str, str], ...] = ()       # (Ausdruck, Grund)
    ohne_parameter: str = r"(?!)"                    # Parameter, die bei jedem Aufruf gleich sind
    felder: bool = True                              # Felder des Inhalts aufnehmen
    xml: str = r"(?!)"                               # Inhalt ist XML, auch wo die Beschreibung keinen nennt
    zusatz: tuple[Zeile, ...] = ()                   # dokumentiert, fehlt aber in der maschinenlesbaren Beschreibung
    nur: str = ""                                    # nur Aufrufe «METHODE Pfad», auf die dieser Ausdruck passt
    kopf: dict[str, str] = field(default_factory=dict)


_G = "/v1.0"
SYSTEME: dict[str, System] = {
    "confluence": System(
        (("https://dac-static.atlassian.com/cloud/confluence/openapi-v2.v3.json", "/wiki/api/v2"),
         ("https://dac-static.atlassian.com/cloud/confluence/swagger.v3.json", "")),
        "Confluence Cloud REST API v2 und v1",
        lesend=r"/convert-ids-to-types$|/users-bulk$|/check-access-by-email$|/permission/check$|/convert/async",
        regeln=(("loeschen", r"/redact$|/access-removals$|^POST .*/archive$"),
                ("dokumente", r"attachment.*/(download|data)$|^(POST|PUT) .*/child/attachment$|/audit/export$"),
                ("versand", r"/invite-by-email$"),
                ("schuetzenswert", r"/user/email|/audit(/|$)|/check-access-by-email$")),
        gesperrt=((r"/atlassian-connect/", "nur für Connect-Apps, nicht mit einem API-Token"),)),
    "entra": System(
        (("https://raw.githubusercontent.com/microsoftgraph/msgraph-metadata/master/openapi/v1.0/openapi.yaml", _G),),
        "Microsoft Graph v1.0", ohne_parameter=r"\$|ConsistencyLevel|If-Match", felder=False,
        lesend=r"/(check|get)Member(Groups|Objects)$|/getByIds$|/validateProperties$|/search/query$|/getSchedule$|"
               r"/findMeetingTimes$|/getMailTips$|/translateExchangeIds$|/getPresencesByUserId$|/getAvailableExtensionProperties$|"
               r"/reports/(get|retrieve)|/workbook/functions/|/evaluate$|/preview$|/validatePermission$|/validateCredentials$|"
               r"/runHuntingQuery$|/checkGrantedPermissionsForApp$|/getStaffAvailability$|/discover$|/parseExpression$|"
               r"/computeRightsAndInheritance$|/getPositionOfWebPart$|/extractSensitivityLabels$|/copilot/retrieval$|/copilot/search$",
        regeln=(
            ("loeschen", r"/(wipe|retire|cleanWindowsDevice|remoteLock|resetPasscode|shutDown|permanentDelete|forceDelete|"
                         r"purgeData|deleteUserFromSharedAppleDevice|removeAllDevicesFromManagement|softDelete|"
                         r"wipeManagedAppRegistrationsByDeviceTag|removeAllAccessForUser|restoreFactoryDefaults|deleteMembers|"
                         r"offboard|deleteTargetedMessage|remove|removeGroup|removeEmail|delete|bypassActivationLock|"
                         r"disableLostMode|removePassword|removeKey|removeMember|revokeGrants)$|\.(purgeData|removeHold|remediate)$"),
            ("dokumente", r"/(content|\$value|contentStream|metadataContent|createUploadSession|createDownloadUrl|importMime)$|"
                          r"/content(stream)?(\(|$)|^(POST|PUT|PATCH) .*/attachments$"),
            ("versand", r"/(sendMail|send|reply|replyAll|forward|invite|sendTestMessage|sendReminder|resend|sendInvitation|"
                        r"sendVirtualAppointment\w*Sms|sendActivityNotification\w*|replyWithQuote|createLink)$|"
                        r"^POST .*(/chats/\{[^/]+\}|/channels/\{[^/]+\}|/primaryChannel)/(messages|targetedMessages)$|"
                        r"^POST .*/messages/\{[^/]+\}/replies$|^POST /v1.0/invitations$|^POST .*/(threads|conversations)$|"
                        r"^POST .*/posts/\{[^/]+\}/(reply|forward)$|^POST .*/(events|calendarView)$|"
                        r"^POST .*/events/\{[^/]+\}/(cancel|accept|decline|tentativelyAccept|forward)$|"
                        r"^POST .*/simulations$|^POST .*/calls$|^PATCH .*/events/\{[^/]+\}$|^DELETE .*/events/\{[^/]+\}$|"
                        r"^(POST|PATCH|DELETE) .*/bookingBusinesses/.*/appointments(/|$)|^POST .*/registrations(/\{[^/]+\}/cancel|\(.*\)/cancel)?$"),
            ("schuetzenswert", r"/(mailFolders|messages|chats|mailboxes|calls|callRecords|onlineMeetings|transcripts|recordings|presence|"
                               r"presences|signIns|directoryAudits|auditLogs|riskyUsers|riskDetections|identityProtection|"
                               r"authentication|deviceLocalCredentials|recoveryKeys|subjectRightsRequests|ediscoveryCases|"
                               r"exportPersonalData|insights|inferenceClassification|messageTraces|exportItems|adhocCalls|"
                               r"synchronization/secrets|incidents|alerts|alerts_v2|submissions|shifts|timeCards|timesOff|"
                               r"getAllMessages|getAllRetainedMessages|historyItems|aiInsights|appConsentRequests)(/|\(|$)|"
                               r"/(addPassword|addKey|resetPassword|changePassword|recoverPasscode|locateDevice|revokeSignInSessions|"
                               r"acquireAccessToken|addTokenSigningCertificate|getDeploymentAccessKey\(\)|updateAdDomainPassword|"
                               r"runHuntingQuery|importMime|exportDeviceAndAppManagementData.*|regenerateDeploymentAccessKey)$|"
                               r"getOmaSettingPlainTextValue|\.(runHuntingQuery|getDeploymentAccessKey\(\)|regenerateDeploymentAccessKey)$|"
                               r"/reading|/reflectCheckIn|/speakerAssignment|/behaviou?r"),
        ),
        # Adressierung über den Dateinamen: in der Doku von OneDrive/SharePoint, nicht in der OpenAPI-Beschreibung
        zusatz=tuple(z for b in ("/drives/{drive-id}", "/users/{user-id}/drive", "/groups/{group-id}/drive", "/sites/{site-id}/drive")
                     for o, t in (("/items/{driveItem-id}:/{filename}:", "in einem Ordner"), ("/root:/{filename}:", "im Hauptordner"))
                     for z in (("PUT", f"{_G}{b}{o}/content", f"Upload a new file by name ({t})", "datei", "", ""),
                               ("GET", f"{_G}{b}{o}/content", f"Download a file by name ({t})", "", "", ""),
                               ("POST", f"{_G}{b}{o}/createUploadSession", f"Create an upload session by name ({t})", "", "", ""),
                               ("GET", f"{_G}{b}{o}", f"Get a file or folder by name ({t})", "", "", "")))),
    "epost": System(
        (("https://api.stoplight.io/projects/cHJqOjIwNjk2NQ/branches/production/export/openapi.yaml", ""),),
        "KLARA Public API mit ePost", ohne_parameter=r"Accept-Language$",
        lesend=r"/preview/|/bill-recipients/search$|/printed-document$",
        regeln=(("versand", r"^POST /epost/v2/(deliveries|single-file-deliveries|synchronous-deliveries)$|/invoices/\{id\}/send$|"
                            r"^POST /epost/signing/processes$|/epost/onboarding$|^POST /core/latest/billing$|^(POST|PUT) /core/latest/orders$"),
                ("dokumente", r"/(content|thumbnail|document|documents|images|images/\{image-id\}|printed-document|upload|payslip-file)$|"
                              r"/payslip-file/|/file/export|/employee-migration|/payroll-interface-file$"),
                ("schuetzenswert", r"/(pwb|shrm-d3|shrm-bookings|time-as|barcode-print|payroll|payroll-interface-file|"
                                   r"employee-migration|employees|iletters)(/|$)")),
        gesperrt=((r"/core/latest/(token|generic-token)(/|$)", "liefert Zugriffstoken; die Anmeldung übernimmt der Service"),
                  (r"POST /core/latest/tenants$", "verlangt Benutzername und Passwort; Verzeichnis der Mandanten: /api/v1/overview/tenants"),)),
    "jamf": System(
        (("https://developer.jamf.com/jamf-pro/openapi/jamf-pro-api.json", "/api"),
         ("https://developer.jamf.com/jamf-pro/openapi/classic-api.json", "/JSSResource")),
        "Jamf Pro API und Classic API", xml=r"^(POST|PUT) /JSSResource/",
        lesend=r"/export$|/cert/parse$|/ldap-keystore/verify$|/auth$|/validate|/preview",
        regeln=(("loeschen", r"/erase$|/unmanage$|/remove-mdm-profile$|/delete-multiple$|/log-flushing/task$|"
                             r"^POST /JSSResource/(computer|mobiledevice)commands/"),
                ("dokumente", r"/(download|upload|csv|download-profile|images|icon)$|/download/|/attachments(/\{|$)|/fileuploads/|/export"),
                ("versand", r"/(invitations?|invite|send|test)$|/(computer|mobiledevice)invitations/|/session/.*invite"),
                ("schuetzenswert", r"view-device-lock-pin|view-recovery-lock-password|local-admin-password|filevault|/client-credentials$|"
                                   r"supervision-identities/\{id\}/download|change-password|/csa/token$|lost-mode|/recovery|"
                                   r"device-enrollments/.*token|remote-assist|/accounts|computerhistory|mobiledevicehistory|"
                                   r"computerapplicationusage|/location|renew-credentials|initialize")),
        gesperrt=((r"/api/(v1/)?auth/(token|keepAlive|keep-alive|invalidateToken|invalidate-token)$|/oauth/token$|/oauth2/session-tokens$",
                   "liefert oder beendet Zugriffstoken; die Anmeldung übernimmt der Service"),)),
    "inventory360": System(
        (("https://docs.enteksystems.de/inventory360/api/2.0/api_data.json", "/api/2.0"),),
        "Inventory360 API 2.0", format="apidoc", lesend=r"/(checkToken|me|version)$",
        regeln=(("dokumente", r"/files?(/|$)"), ("schuetzenswert", r"/licensekeys?|/passwords?"),)),
    "deepsign": System(
        (("https://apidocs.deepcloud.swiss/app/deep-sign-api/index.html", ""),),
        "DeepSign API", format="deepsign", lesend=r"/signature/preview$|/scan-predefined$",
        regeln=(("versand", r"/start$|/resend-invitation$"), ("loeschen", r"/withdraw$"),
                ("dokumente", r"/file(s|/|$)|/attachments|/download|/deepbox$|/preview$|/document-access-url$"))),
    "schulferien": System(
        (("https://openholidaysapi.org/swagger/v1/swagger.json", ""),), "OpenHolidays API"),
    "sbb": System(
        (("https://data.sbb.ch/api/explore/v2.1/swagger.json", "@daten/api/explore/v2.1"),),
        "transport.opendata.ch v1 und data.sbb.ch Explore API v2.1", lesend=r"/fare$",
        zusatz=(("GET", "/v1/locations", "Haltestellen, Adressen und Orte suchen", "", "query,x,y,type", ""),
                ("GET", "/v1/connections", "Verbindungen von A nach B", "", "from*,to*,via,date,time,isArrivalTime,transportations,limit,page", ""),
                ("GET", "/v1/stationboard", "Abfahrten oder Ankünfte einer Haltestelle", "", "station,id,limit,transportations,datetime,type", ""),
                ("GET", "/v1/trip", "Eine Fahrt mit allen Halten", "", "id,number,date", ""),
                ("GET", "/v1/formation", "Wagenreihung eines Zugs", "", "id*,date", ""),
                ("POST", "/v1/fare", "Preis einer Verbindung", "", "", ""))),
    "glossary": System((("https://glossary.eduksx.ch/api/openapi.json", "/api"),), "EduKSX-Glossary API"),
    "geoadmin": System(
        (("https://data.geo.admin.ch/api/stac/static/spec/v1/openapi.yaml", "@daten/api/stac/v1"),),
        "geo.admin.ch REST API, Karten- und Kacheldienste, STAC (nur lesen)", nur=r"^GET (?!/\{assetObjectHref\})|^POST /search$",
        lesend=r"/(height|profile\.(json|csv)|search)$",
        zusatz=tuple((m, p, t, "", a, "") for m, p, t, a in (
            ("GET", "/rest/services/{map}/MapServer", "Angaben zu allen Ebenen", "searchText,lang,sr"),
            ("GET", "/rest/services/{map}/MapServer/layersConfig", "Einstellungen aller Ebenen", "lang"),
            ("GET", "/rest/services/{map}/MapServer/layersTable", "Tabelle der Ebenen", "lang"),
            ("GET", "/rest/services/{map}/MapServer/{layerBodId}", "Felder einer Ebene", "lang"),
            ("GET", "/rest/services/{map}/MapServer/{layerBodId}/attributes/{attribute}", "Werte eines Felds", "lang"),
            ("GET", "/rest/services/{map}/MapServer/{layerBodId}/legend", "Legende einer Ebene", "lang"),
            ("GET", "/rest/services/{map}/MapServer/identify", "Objekte an einer Stelle (interaktiv, nicht in Schleifen)",
             "geometry*,geometryType*,layers*,tolerance*,mapExtent,imageDisplay,returnGeometry,geometryFormat,sr,lang,limit,offset,timeInstant,layerDefs,where"),
            ("GET", "/rest/services/{map}/MapServer/find", "Objekte nach Feldwert",
             "layer*,searchText*,searchField*,contains,returnGeometry,geometryFormat,sr,lang,layerDefs"),
            ("GET", "/rest/services/{map}/MapServer/{layerBodId}/{featureId}", "Ein Objekt (mehrere mit Komma)", "geometryFormat,returnGeometry,sr,lang"),
            ("GET", "/rest/services/{map}/MapServer/{layerBodId}/{featureId}/htmlPopup", "Beschreibung eines Objekts", "lang,sr"),
            ("GET", "/rest/services/{map}/SearchServer", "Orte, Ebenen und Objekte suchen",
             "searchText*,type*,origins,bbox,sr,limit,features,lang,returnGeometry,geometryFormat,sortbbox"),
            ("GET", "/rest/services/height", "Höhe eines Punkts", "easting*,northing*,sr"),
            ("GET", "/rest/services/profile.json", "Höhenprofil als JSON", "geom*,sr,nb_points,offset,distinct_points"),
            ("GET", "/rest/services/profile.csv", "Höhenprofil als CSV", "geom*,sr,nb_points,offset,distinct_points"),
            ("POST", "/rest/services/profile.json", "Höhenprofil als JSON (lange Linien)", ""),
            ("POST", "/rest/services/profile.csv", "Höhenprofil als CSV (lange Linien)", ""),
            ("GET", "@daten/{collectionId}/{featureId}/{assetId}", "Datei eines Datensatzes herunterladen", ""),
            ("GET", "@daten/{collectionId}/{assetId}", "Datei einer Sammlung herunterladen", ""),
            ("GET", "@wms", "Kartendienst WMS", "SERVICE*,REQUEST*,VERSION,LAYERS,CRS,BBOX,WIDTH,HEIGHT,FORMAT,STYLES,LANG,TIME,TRANSPARENT"),
            ("GET", "@wmts/EPSG/{epsg}/1.0.0/WMTSCapabilities.xml", "Beschreibung des Kacheldienstes WMTS", "lang"),
            ("GET", "@wmts/1.0.0/{layer}/{style}/{time}/{srid}/{z}/{x}/{y}", "Kachel WMTS", ""),
            ("GET", "@vektor/tiles/{layer}/v1.0.0/{z}/{x}/{y}", "Vektorkachel", ""),
            ("GET", "@vektor/tiles/{layer}/v1.0.0/tiles.json", "Beschreibung einer Vektorkarte", ""),
            ("GET", "@vektor/styles/{style}/style.json", "Stil einer Vektorkarte", ""),
            ("GET", "@gelaende/ch.swisstopo.terrain.3d/v1/layer.json", "Beschreibung des Geländemodells", ""),
            ("GET", "@gelaende/ch.swisstopo.terrain.3d/v1/{time}/{z}/{x}/{y}", "Kachel des Geländemodells", "v"),
        ))),
}


# ----------------------------------------------------------------------------------------------- Beschreibungen lesen
def holen(url: str, ordner: Path | None) -> str:
    if ordner:
        datei = ordner / re.sub(r"\W+", "_", url)
        if datei.exists():
            return datei.read_text(encoding="utf-8")
    anfrage = urllib.request.Request(url, headers={"User-Agent": "connector-schnittstellen", "Accept": "*/*"})
    with urllib.request.urlopen(anfrage, timeout=180) as r:
        text = r.read().decode("utf-8")
    if ordner:
        ordner.mkdir(parents=True, exist_ok=True)
        datei.write_text(text, encoding="utf-8")
    return text


def _laden(text: str) -> Any:
    if text.lstrip()[:1] in "{[":
        return json.loads(text)
    import yaml
    return yaml.load(text, getattr(yaml, "CSafeLoader", yaml.SafeLoader))


def _ref(spec: dict, d: Any) -> Any:
    for _ in range(10):
        if not isinstance(d, dict) or "$ref" not in d:
            break
        ziel: Any = spec
        for teil in d["$ref"].lstrip("#/").split("/"):
            ziel = ziel[teil.replace("~1", "/").replace("~0", "~")]
        d = ziel
    return d


def _felder(spec: dict, schema: Any, tiefe: int = 0) -> list[str]:
    schema = _ref(spec, schema) or {}
    if schema.get("type") == "array" and tiefe < 3:
        return _felder(spec, schema.get("items"), tiefe + 1)
    pflicht = set(schema.get("required") or [])
    aus = [n + ("*" if n in pflicht else "") for n, w in (schema.get("properties") or {}).items() if not (_ref(spec, w) or {}).get("readOnly")]
    for teil in schema.get("allOf") or []:
        if tiefe < 4:
            aus += _felder(spec, teil, tiefe + 1)
    return list(dict.fromkeys(aus))


def openapi(text: str, vor: str, s: System) -> Iterator[Zeile]:
    spec = _laden(text)
    for pfad, eintrag in spec["paths"].items():
        for m, o in eintrag.items():
            if m.upper() not in METHODEN or not re.search(s.nur, f"{m.upper()} {pfad}"):
                continue
            namen = []
            for p in [*(eintrag.get("parameters") or []), *(o.get("parameters") or [])]:
                p = _ref(spec, p)
                if p.get("in") == "query" and not re.match(s.ohne_parameter, p["name"]):
                    namen.append(p["name"] + ("*" if p.get("required") else ""))
            inhalt = (_ref(spec, o.get("requestBody")) or {}).get("content") or {}
            art = "" if not inhalt or any("json" in a for a in inhalt) else \
                "datei" if any(a.startswith(("multipart", "application/octet", "image", "*/*", "text/csv")) for a in inhalt) else \
                "xml" if any("xml" in a for a in inhalt) else "formular" if any("form-url" in a for a in inhalt) else "datei"
            if re.search(s.xml, f"{m.upper()} {vor}{pfad}"):
                art = "xml"
            felder = _felder(spec, next(iter(inhalt.values())).get("schema")) if inhalt and s.felder else []
            titel = o.get("summary") or o.get("description") or o.get("operationId") or ""
            if o.get("deprecated"):
                titel = "[veraltet] " + titel
            # Graph schreibt Textwerte in Funktionen als ''{name}''; in der Adresse steht ein einfaches Anführungszeichen
            yield m.upper(), vor + pfad.replace("''", "'"), titel, art, ",".join(dict.fromkeys(namen)), ",".join(felder)


def apidoc(text: str, vor: str, s: System) -> Iterator[Zeile]:
    for e in json.loads(text):
        namen: dict[str, list[str]] = {"q": [], "b": []}
        for gruppe, liste in ((e.get("parameter") or {}).get("fields") or {}).items():
            for p in liste:
                ziel = "q" if "query" in gruppe.lower() or e["type"].lower() == "get" else "b"
                if ":" + p["field"] not in e["url"]:
                    namen[ziel].append(p["field"] + ("" if p.get("optional") else "*"))
        pfad = re.sub(r":(\w+)", r"{\1}", e["url"])
        art = "datei" if pfad.endswith("/files") and e["type"].lower() == "post" else ""
        yield e["type"].upper(), vor + pfad, re.sub(r"<[^>]*>", "", e["title"]), art, ",".join(dict.fromkeys(namen["q"])), ",".join(dict.fromkeys(namen["b"]))


def deepsign(text: str, vor: str, s: System, ordner: Path | None = None) -> Iterator[Zeile]:
    """Die Doku von DeepCloud ist eine Seite je Aufruf (Docusaurus); Methode und Pfad stehen im Quelltext."""
    from concurrent.futures import ThreadPoolExecutor
    basis = s.quellen[0][0].rsplit("/", 1)[0]
    seiten: dict[str, str] = {}
    neu = [text]
    with ThreadPoolExecutor(8) as pool:
        while neu:  # Übersicht → Gruppen → Aufrufe
            namen = sorted({n for t in neu for n in re.findall(r'href="[^"]*/app/deep-sign-api/([a-z0-9-]+)/?"', t)} - set(seiten))
            neu = list(pool.map(lambda n: holen(f"{basis}/{n}/", ordner), namen))
            seiten.update(zip(namen, neu, strict=True))
    for name, seite in sorted(seiten.items()):
        t = re.search(r'openapi__method-endpoint.*?<span[^>]*>(\w+)</span>.*?openapi__method-endpoint-path">(.*?)</h2>', seite, re.S)
        if t:
            pfad = re.sub(r":(\w+)", r"{\1}", re.sub(r"<[^>]*>", "", t[2]).strip())
            titel = re.search(r"<h1[^>]*>(.*?)</h1>", seite, re.S)
            yield t[1].upper(), pfad[pfad.index("/api/"):], re.sub(r"<[^>]*>", "", titel[1]) if titel else name, \
                "datei" if "multipart/form-data" in seite else "", "", ""


# ----------------------------------------------------------------------------------------------- Rechte und Ausgabe
def recht(s: System, m: str, pfad: str) -> tuple[str, str]:
    zeile = f"{m} {pfad}"
    for ausdruck, grund in s.gesperrt:
        if re.search(ausdruck, zeile):
            return "gesperrt", grund
    r = {"lesen"} if m == "GET" or (m == "POST" and re.search(s.lesend, pfad)) else {"schreiben"}
    if m == "DELETE":
        r.add("loeschen")
    r |= {name for name, ausdruck in s.regeln if re.search(ausdruck, zeile) and not (name in ("loeschen", "versand") and "lesen" in r)}
    return "+".join(n for n in RECHTE if n in r), ""


def erzeugen(name: str, ordner: Path | None) -> str:
    s = SYSTEME[name]
    zeilen: dict[tuple[str, str], str] = {}
    for url, vor in s.quellen:
        text = holen(url, ordner)
        lesen = {"openapi": openapi, "apidoc": apidoc}.get(s.format)
        eintraege = [*(lesen(text, vor, s) if lesen else deepsign(text, vor, s, ordner))]
        for m, pfad, titel, *rest in [*eintraege, *(s.zusatz if (url, vor) == s.quellen[-1] else ())]:
            r, grund = recht(s, m, pfad)
            titel = re.sub(r"\s+", " ", titel).strip()[:140]
            form = re.sub(r"\{[^{}]+\}", "{}", pfad)  # gleicher Aufruf mit anders benanntem Platzhalter zählt einmal
            zeilen.setdefault((form, m), "\t".join((m, pfad, r, f"{grund} ({titel})" if grund else titel, *rest)))
    kopf = [f"# System: {s.titel}", "# Quelle: " + " ".join(u for u, _ in s.quellen),
            f"# Stand: {datetime.date.today():%Y-%m-%d}", "# Erzeugt mit werkzeuge/schnittstellen.py, nicht von Hand ändern"]
    return "\n".join([*kopf, *(zeilen[k] for k in sorted(zeilen))]) + "\n"


def _satz(text: str) -> set[str]:
    return {" ".join(z.split("\t")[:3]) for z in text.splitlines() if z and not z.startswith("#")}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("systeme", nargs="*", choices=[*SYSTEME, []], help="Vorgabe: alle")
    p.add_argument("--pruefen", action="store_true", help="nur vergleichen; Ende mit 1, wenn sich etwas geändert hat")
    p.add_argument("--aus", type=Path, help="Ordner für geholte Beschreibungen")
    a = p.parse_args()
    anders = False
    for name in a.systeme or SYSTEME:
        datei = REPO / "apis" / name / f"{name}_api" / "schnittstelle.tsv"
        alt = datei.read_text(encoding="utf-8") if datei.exists() else ""
        neu = erzeugen(name, a.aus)
        Schnittstelle(neu)  # prüft jede Zeile
        dazu, weg = _satz(neu) - _satz(alt), _satz(alt) - _satz(neu)
        print(f"{name}: {len(_satz(neu))} Aufrufe, {len(dazu)} neu, {len(weg)} weg")
        for z in [*(f"  + {z}" for z in sorted(dazu)), *(f"  - {z}" for z in sorted(weg))][: 40 if alt else 0]:
            print(z)
        anders |= bool(dazu or weg)
        if not a.pruefen and neu.split("\n", 4)[4:] != alt.split("\n", 4)[4:]:  # nur Datum anders: Datei lassen
            datei.write_text(neu, encoding="utf-8")
    return int(a.pruefen and anders)


if __name__ == "__main__":
    raise SystemExit(main())
