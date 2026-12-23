# Konventionen für alle APIs

Abgeleitet aus der Escola-API (Stand 1.12, November 2026). Neue APIs halten sich daran, damit IDA,
CONNECT und weitere Module alle Schnittstellen gleich ansprechen können.

## Technik
- Python 3.12+, FastAPI, httpx, pytest. Jede API hat ihr eigenes `requirements.txt`.
- Paketname `<system>_api`, App-Objekt `<system>_api.app:app`.
- Konfiguration nur über Umgebungsvariablen mit Präfix `<SYSTEM>_` (Vorlage `.env.example`).
- Ein Ordner = ein Dienst = eigener Port. Gemeinsamer Code erst nach `shared/`, wenn ihn zwei APIs brauchen.

## Anmeldung und Schutz
- Zugangsdaten des Fremdsystems werden nie gespeichert oder geloggt; Sitzungen nur im Arbeitsspeicher.
- Eigener Schutz der API über Header `X-API-Key` (`<SYSTEM>_API_KEY`). Geprüft wird überall mit `shared/zugang.py`
  (`schluessel_stimmt`), nie mit einem eigenen Vergleich. Auf dem Connector-Server ist der Schlüssel Pflicht (#239).
- **Zugang je Person (#317):** Einstellungen, Schalter und Clients kommen über `shared/sitzung.py` (`aktuell()`). In einer
  Sitzung gelten nur deren Werte, nie die Umgebung des Servers. Nichts zwischen Sitzungen teilen (Client, Zwischenspeicher, Token).
- Schreiben ist standardmässig **aus** (`<SYSTEM>_SCHREIBEN=1`) und verlangt einen gesetzten API-Key.
- Besonders schützenswerte Daten (Gesundheit, AHV, Bank) nur mit eigenem Schalter bzw. maskiert (`***`).
- **Ausgehende Aufrufe (#298):** Jeder `httpx.Client` zu einem Fremdsystem bekommt `transport=ausgehend.transport(transport)`
  aus `shared/ausgehend.py`, nie einen eigenen Transport und nie `httpx.get(…)` direkt (ein Test prüft das). Erlaubt sind nur
  HTTPS auf Port 443 und öffentliche Adressen; verbunden wird genau mit der geprüften Adresse. Das gilt auch für Adressen
  aus Antworten des Fremdsystems. Systeme im eigenen Netz, mit `http` oder anderem Port stehen einzeln in
  `CONNECTORS_INTERNE_ZIELE` (`name:port` bzw. `http://name:port`); ein Eintrag gilt genau für Schema, Name und Port. Proxys aus der Umgebung gelten für diese Aufrufe nicht.
- Gefährliche Aktionen des Fremdsystems (definitiv löschen, ganze Pläne löschen …) werden nicht angeboten.

## Endpunkte
- Pfade englisch (kebab-case) unter dem Präfix `/api/v1/`: `/api/v1/students`, `/api/v1/persons`, `/api/v1/classes/{class_id}/…`; IDs immer die des
  Fremdsystems. Technische Endpunkte (`/plugin.json`, `/up`, `/health`, `/metrics`, `/openapi.json`, `/docs`, `/redoc`) und Seiten für Menschen
  bleiben an der Wurzel. Feldnamen (Request, Response, Query) bleiben wie im Fremdsystem. Zuordnung alt → neu: `docs/PFADE-ZUORDNUNG-2026-12.md`
  (#250); `pruefen.py` verlangt das Präfix für jeden Endpunkt der Beschreibung.
- Listen-Endpunkte: optional `?format=csv`.
- Schreibende Endpunkte: `?probelauf=true` zeigt den Plan, ändert nichts.
- Nach jedem Schreiben neu lesen und vergleichen; übernimmt das Fremdsystem nicht → `409`.
- Abläufe mit mehreren Schritten melden pro Schritt `ok`/`fehler` und `vollstaendig`.
- Prüfen **bevor** etwas angelegt wird (Duplikate, Eindeutigkeit), damit keine halben Datensätze entstehen.

## Fehlercodes

| Code | Bedeutung |
|---|---|
| 400 | Eingabe ungültig (Format, unbekannte ID, Regel verletzt) |
| 401 | nicht angemeldet / Sitzung abgelaufen |
| 403 | Schreiben ausgeschaltet oder API-Key fehlt |
| 404 | Datensatz nicht gefunden |
| 409 | Konflikt: schon vergeben / Duplikat / Fremdsystem hat nicht übernommen – mit `personen` bzw. Details |
| 422 | einzelne Felder ungültig (Liste) |
| 501 | vorbereitet, noch nicht aktiviert |

Fehler kommen als `application/problem+json` (RFC 9457, `shared/vertrag.py`, #247) mit `type`, `title`, `status`
und `request_id`. Die bisherigen Felder bleiben, insbesondere `detail` (Text, bei 422 die Liste der Felder).
Störungen am Fremdsystem sind nie 500: unlesbar oder unerwartet 502 (`ausgehend.objekt`), nicht erreichbar 503, zu langsam 504 (#317).

## Nachverfolgung und Zustand (alle APIs und der Server)

- Jede Antwort trägt `X-Request-Id`. Ein mitgeschickter Wert wird übernommen (8–64 Zeichen aus Buchstaben, Ziffern,
  `.`, `_`, `-`), sonst entsteht ein neuer. Derselbe Wert steht im Protokoll (Logger `connectors.anfrage`: Methode,
  Pfad-Muster der Route, Status) und in jedem Fehler als `request_id`.
- Protokoll (#259): Zeilen tragen nur `request_id`, Methode, Pfad-Muster (`/api/v1/persons/{pid}`, nie den eingesetzten
  Wert, nie den Abfrageteil) und Status; bei Fehlern zusätzlich Ort und Art der Ausnahme. Keine Kennungen von Personen,
  keine Benutzernamen, Adressen oder Texte der Fremdsysteme. Der maskierte Fehlertext (200 Zeichen) kommt nur mit
  `CONNECTORS_FEHLERTEXT_PROTOKOLL=JJJJ-MM-TT` dazu: ein Ablaufdatum, höchstens 7 Tage voraus (#291); danach wirkt der
  Schalter von selbst nicht mehr, `1` schaltet nichts ein. Ein Datum weiter voraus wirkt nicht sofort, aber sobald es
  innerhalb von 7 Tagen liegt: das Datum deshalb erst beim Einschalten setzen und danach die Zeile wieder entfernen.
  Die geschriebenen Zeilen bleiben bis zum Ende der Aufbewahrung (30 Tage) im Protokoll. Aufrufe an Fremdsysteme mit
  `vertrag.ohne_werte(pfad)` oder dem Muster der Endpunkt-Tabelle protokollieren. uvicorn läuft mit `--no-access-log`.
  Unerwartete Fehler protokolliert die Schicht selbst (Art und Stelle im Code, kein Text), sie erreichen uvicorn nicht.
  Ist der Schalter gesetzt, meldet jede API beim Start als Warnung, bis wann er gilt oder dass er nicht wirkt.
  `ohne_werte` lässt Abschnitte nur aus Buchstaben stehen: Werte ohne Ziffern (Namen) als Pfadabschnitt immer über
  ein Muster protokollieren. Routen ohne `include_router` mit Präfix anlegen, sonst fehlt das Präfix im Muster.
- Schlüssel: `X-API-Key` oder `Authorization: Bearer <Schlüssel>`. Für den Wechsel gelten `<SYSTEM>_API_KEY` und
  `<SYSTEM>_API_KEY_VORHER` gleichzeitig (#248, Ablauf in `server/README.md`).
- Abruflimit am Connector-Server und für jede einzeln gestartete API: je API für den gültigen Schlüssel, sonst je Absender
  (`CONNECTORS_LIMIT_PRO_MINUTE`, Vorgabe 120, nur `0` schaltet aus): darüber `429` mit `Retry-After`. Ausgenommen sind nur
  `/up` und `/health`.
- `GET /up`: lebt der Prozess? Ohne Schlüssel, ohne Zugriff auf das Fremdsystem: `{"status": "ok"}`.
- `GET /health`: Zustand ohne Zugangsdaten und ohne Schlüssel: `{"status": "ok", "name": …, "version": …}`. Der
  Server führt unter `/health` zusätzlich die eingebundenen APIs. Einzelheiten bleiben hinter dem Schlüssel (`/api/v1/status`).

## Dokumentation je API
- `README.md`: Endpunkt-Übersicht (Tabelle mit Zugriff 🔓/🔑/✏️/⏳), Beispiele, Besonderheiten des Fremdsystems,
  Tabelle „Verwendete Aufrufe des Fremdsystems“.
- `WORKFLOWS.md`: Geschäftsfälle mit Status (✅/⚠️/❌), Aufrufen, Testdaten, Aufräumen.

## Plugin-Beschreibung (Testplattform, Intranet)

Entscheid #42 (27.11.2026): Jede API beschreibt sich **im Code**; daraus entsteht `GET /plugin.json` im Format von
`plugin.json` des Intranets (sek-intranet, `PLUGINS.md`). Die Testplattform (`testplattform/`) und das Intranet
(`php artisan intranet:plugin-from-openapi`, sek-intranet#229) lesen dieselbe Beschreibung. Umwandlung:
`shared/plugin_export.py`.

- **Standard-OpenAPI:** jeder Endpunkt mit `summary="…"` oder Docstring (erste Zeile = Beschriftung), `tags=[…]`
  (Gruppe), Beispiele mit `Field(examples=[…])`, `Query(examples=[…])`, `Form(examples=[…])`. Nur erfundene Werte.
- **Eigenes nur in `x-eduksx`:** `openapi_extra={"x-eduksx": {...}}` mit `danger`, `status` (`full`/`partial`/
  `planned`), `effect` (`read`/`write`), `permission`, `use`, `note`, `label`, `body`. Vorgaben: alles ausser GET
  ist schreibend (`danger`); POST, die nur prüfen oder anmelden, mit `{"effect": "read", "danger": false}`.
- **API-weit in `api.json` → `plugin`:** `port`, `status` (Vorgabe je Endpunkt; `partial`, solange nicht live
  geprüft), `kategorie`, `beschreibung`, `data_notice`, optional `sitzung` (`header`, `feld`, `anmeldung`, `status`,
  `hinweis`) und `auth_note`.
- **Automatisch:** `?probelauf=` → `probelauf: true`; `X-API-Key` und die Sitzungs-Kopfzeile erscheinen nicht als
  Parameter; Multipart-Formulare → `form` (+ `file` fürs Intranet).
- **Prüfung:** `python3 pruefen.py` erzeugt die Beschreibung jeder API und meldet fehlende Beschriftungen,
  schreibende Endpunkte ohne `danger`, doppelte IDs und eine Version ≠ `api.json`.
- **Export:** `python3 shared/plugin_export.py apis/<name> [https://adresse] > <name>-plugin.json` (ohne laufende API).
- **Aufrufe aus dem Browser (CORS, #51):** `einbinden` erlaubt Aufrufe von `EDUKSX_CORS_ORIGINS` (Vorgabe
  `https://markuskeller8200.github.io`, die Testplattform auf GitHub Pages), inkl. Freigabe fürs lokale Netz. Auf einem
  Server die Liste bewusst setzen (leer = keine).

## Vertragsversion (#249)

`/plugin.json` jeder API nennt unter `x-eduksx.vertrag` die Version des Vertrags (heute `2.0`, Konstante `VERTRAG` in
`shared/plugin_export.py`; Schema: EduKSX-Architektur `spec/v1/connector.schema.json`). Jede API führt dazu in
`apis/<name>/vertrag.json` den Stand, den Abnehmer kennen: Version und je Endpunkt ID, Methode und Pfad.
`python3 pruefen.py` vergleicht die erzeugte Beschreibung mit diesem Stand:

| Änderung | Folge |
|---|---|
| Endpunkt entfernt, Methode oder Pfad geändert (**Bruch**) | Fehler, solange `VERTRAG` nicht erhöht ist |
| neuer Endpunkt | `vertrag.json` ist veraltet: neu ablegen |
| Bruch mit erhöhter `VERTRAG` | `vertrag.json` ist veraltet: neu ablegen |

Gewollte Änderung: bei einem Bruch zuerst `VERTRAG` erhöhen und im `CHANGELOG.md` nennen, was Abnehmer anpassen
müssen; dann `python3 pruefen.py --stand-schreiben` ausführen und die geänderten `vertrag.json` mit in den Pull Request
nehmen. Die ID eines Endpunkts bleibt beim Umbenennen des Pfads gleich. Eine neue API aus `apis/_vorlage`: die kopierte
`vertrag.json` löschen und mit `--stand-schreiben` neu erzeugen.

## Durchreiche-APIs (Fremdsysteme mit vielen gleichartigen Endpunkten)

Für Fremdsysteme, deren Endpunkte nur weitergereicht werden (z. B. die aus dem Intranet übernommenen Plugins
ClickTime, Entra, Jamf, Inventory360, ePost, LMVZ), gibt es den Baukasten `shared/fremd_api.py`:

- Endpunkte als Tabelle `<system>_api/endpunkte.json` (`id`, `methode`, `pfad` englisch mit `/api/v1/`, `fremd`, `label`, `gruppe`,
  `params`, `body`, `datei`, `host`, `danger`/`effect`, `status`, `personendaten`). Pfadparameter heissen wie im
  Fremdsystem.
- Es gelten alle Regeln oben: `X-API-Key`, `<SYSTEM>_SCHREIBEN=1`, Löschen zusätzlich `<SYSTEM>_LOESCHEN=1`,
  `?probelauf=true`, Protokoll nur mit Pfad-Muster. Fachliche Zusatzprüfungen je Endpunkt über `pruefungen`
  (z. B. erlaubte MDM-Befehle bei Jamf, Versand-Schalter bei ePost).
- Abläufe mit mehreren Schritten, Neulesen und Vergleich gehören weiterhin in eigene, fachliche Endpunkte (wie bei
  Escola, CMI, Deepsign). Bei Durchreiche-APIs stehen sie in `<system>_api/ablaeufe.py` und rufen das Fremdsystem nur über
  `FremdApi.holen(…)` auf; so gelten Anmeldung, Schalter und Probelauf auch dort.
- Die ganze offizielle Schnittstelle liegt als `<system>_api/schnittstelle.tsv` bei und wird von `shared/katalog.py` unter
  `/api/v1/original/…` angeboten. Die Datei nie von Hand ändern, sondern mit `werkzeuge/schnittstellen.py` neu erzeugen;
  Regeln für Rechte und Sperren stehen dort je System. Nach einer Aktualisierung die Änderung an den Rechten prüfen.
- Schalter am Connector-Server für diese Aufrufe: `<SYSTEM>_SCHREIBEN`, `_LOESCHEN`, `_DOKUMENTE`, `_VERSAND` und
  `_SCHUETZENSWERT`, je `1`; ohne Eintrag gesperrt.
- Tests mit `shared/fremd_testhilfe.py`: jeder Endpunkt erreicht den richtigen Fremdpfad, Lesen schreibt nicht,
  Schreiben ohne Schalter → 403, Probelauf sendet nichts.

## Tests
- Ohne Netzwerk: echte, gekürzte Antworten in `tests/fixtures/` und nachgebaute Fremdsysteme (httpx MockTransport).
- Beobachtetes Verhalten des Fremdsystems wird im Fake nachgebildet und im Test-Docstring mit Datum festgehalten.
- Zentrale Prüfung: Lesen löst keine Schreibaufrufe aus.
