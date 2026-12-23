# Connector-Server und DEV-Betrieb (#52)

Entscheid Markus 11.12.2026: **eigener Infomaniak-VPS** (CHF 7.20/Monat, 2 vCPU, 4 GB) für den Connector-Server und
die Testplattform DEV, getrennt vom Intranet (`sekbuelach-dev` bleibt bei «nur Testdaten»).

| Dienst | Was | Erreichbar |
|---|---|---|
| `connectors` | alle APIs aus `apis/` in einem Python-Prozess: `/escola`, `/cmi`, `/slplaner`, `/deepsign`, `/clicktime`, `/entra`, `/jamf`, `/inventory360`, `/epost`, `/lmvz`, `/ida`, `/glossary`, `/sbb`, `/geoadmin`, `/schulferien`, `/confluence`, `/health` | nur intern (keine Ports nach aussen) |
| `testplattform` | Testplattform DEV (`testplattform-dev/`), Anmeldung mit 2FA | `https://connectors-dev.sekbuelach.ch` |
| `dienst` | öffentlicher Service (`server/dienst`), Anmeldung mit dem eigenen Konto am Fremdsystem; ohne Zugangsdaten und ohne Verbindung zu `connectors` | ausgeschaltet; mit `COMPOSE_PROFILES=oeffentlich` unter `CONNECTORS_DIENST_HOST` |
| `traefik` | HTTPS mit Let's Encrypt, leitet HTTP auf HTTPS um | Ports 80 und 443 |

Auf dem eigenen Rechner läuft `dienst` allein mit `start-docker.bat` bzw. `start-docker.command`
(`compose.lokal.yaml`, [Anleitung](../docs/OEFFENTLICHER-SERVICE.md#mit-docker)).

Ein Worker, weil die Escola-Sitzung im Speicher liegt. Die Testplattform ruft die APIs über das interne Netz auf
(`http://connectors:8080/<api>`); die API-Keys kennen nur die beiden Container.

**Schlüsselpflicht (#239):** Der Connector-Server bindet nur APIs ein, deren `<NAME>_API_KEY` in `connectors.env` gesetzt
ist. Eine API ohne Schlüssel antwortet unter ihrem Pfad mit 404; `/health` nennt sie unter `ohne_schluessel`, das
Protokoll beim Start ebenfalls. Vor einem Update prüfen, dass alle 15 Schlüssel gesetzt sind (`einrichten.sh` ergänzt
fehlende; denselben Wert als `<NAME>_LIVE_API_KEY` in `testplattform.env`). `CONNECTORS_KEY_PFLICHT=0` schaltet die
Pflicht ab und ist nur für lokale Versuche gedacht.

**Schlüsselwechsel ohne Unterbruch (#248):**

1. Neuen Schlüssel erzeugen (`openssl rand -base64 24`).
2. In `connectors.env` den bisherigen Wert nach `<NAME>_API_KEY_VORHER` verschieben, den neuen in `<NAME>_API_KEY`
   setzen, Server neu starten. Ab jetzt gelten beide.
3. Den neuen Schlüssel bei allen Abnehmern eintragen (Testplattform: `<NAME>_LIVE_API_KEY`).
4. Im Protokoll prüfen, dass die Meldung «Vorgänger-Schlüssel von <name> verwendet» nicht mehr erscheint.
5. `<NAME>_API_KEY_VORHER` entfernen, Server neu starten. Der alte Schlüssel liefert danach 401.

Abnehmer dürfen den Schlüssel als `X-API-Key` oder als `Authorization: Bearer <Schlüssel>` senden.

**Abruflimit (#248):** `CONNECTORS_LIMIT_PRO_MINUTE` (Vorgabe 120, `0` = aus) gilt je API für den gültigen
Schlüssel, sonst je Absender. Darüber antwortet der Server mit 429 und `Retry-After`. Der Zähler lebt im Prozess.
Nur `0` schaltet das Limit aus; ein ungültiger Wert gilt als Vorgabe (#298). `/up` und `/health` zählen nicht.

**Ausgehende Aufrufe (#298):** Der Server ruft Fremdsysteme nur über HTTPS (Port 443) und nur an öffentlichen Adressen auf.
Steht ein Fremdsystem im eigenen Netz oder auf einem anderen Port, gehört sein Name in `connectors.env`, zum Beispiel
`CONNECTORS_INTERNE_ZIELE=jamf.schule.example:8443` (nur `http`: `http://name:port`). Der Eintrag gilt genau für Schema,
Name und Port, aber für alle APIs des Servers. Eine gesperrte Adresse zeigt sich als «nicht erreichbar» bzw. Fehler 500
und im Protokoll als «Ziel gesperrt: …» mit dem Grund, ohne Namen und Adresse.

**Traefik ohne Zugriff auf Docker (#307):** Traefik liest seine Routen aus `server/traefik/` statt aus Docker-Labels und
erhält den Docker-Socket nicht. Ein Socket-Proxy ist damit nicht nötig. Ein neuer öffentlicher Dienst braucht eine Route
in diesem Ordner; Traefik übernimmt sie ohne Neustart. Das Image ist per Version und Digest festgelegt, Dependabot
schlägt neue Stände vor. Traefik pflegt nur die neuesten Nebenversionen, darum diese PRs nicht liegen lassen.

## Dateien

| Datei | Zweck |
|---|---|
| `connectors_server.py` | hängt jede API unter ihren Pfad (`uvicorn connectors_server:app`) |
| `Dockerfile` | Image des Connector-Servers (Build-Kontext = Repository) |
| `dienst/` | öffentlicher Service (`uvicorn dienst.app:app`), siehe [Anleitung](../docs/OEFFENTLICHER-SERVICE.md) |
| `compose.yaml` | Traefik, Connector-Server, Testplattform DEV, öffentlicher Service |
| `traefik/` | Routen und Antwortköpfe für Traefik |
| `einrichten.sh` | einmalige Einrichtung des VPS (Firewall, Docker, Benutzer `deploy`, Klon, Konfiguration mit API-Keys) |
| `protokolle.sh` | Aufbewahrung der Protokolle: Systemjournal höchstens 30 Tage (ruft `einrichten.sh` auf; auf einem bestehenden Server einmal von Hand) |
| `.env.example`, `connectors.env.example`, `testplattform.env.example` | Vorlagen; die echten Dateien liegen nur auf dem Server (chmod 600) |
| `../.github/workflows/deploy-dev.yml` | Deploy per SSH, nur von Hand |

## Einrichten (einmal)

1. VPS im Infomaniak-Manager bestellen (Ubuntu 24.04, Schweiz) und mit SSH als root anmelden.
2. `einrichten.sh` herunterladen, durchlesen und ausführen (siehe Kopf der Datei). Es erzeugt zufällige API-Keys in
   `connectors.env` und trägt sie in `testplattform.env` ein.
3. DNS bei Cloudflare: A-Eintrag `connectors-dev.sekbuelach.ch` → IP des VPS, **«Nur DNS»** (sonst scheitert die
   Let's-Encrypt-Prüfung).
4. Zugangsdaten eintragen: `server/.env` (ACME_EMAIL), `server/connectors.env` (Escola, CMI, SL-Planer, Deepsign, ClickTime, Entra, Jamf, Inventory360, ePost, LMVZ),
   `server/testplattform.env` (Mail). Schreiben bleibt in den APIs aus (`<API>_SCHREIBEN=0`), bis die Schlusstests es
   brauchen.
5. Deploy-Schlüssel: `ssh-keygen -t ed25519 -f deploy -C deploy-dev`; `deploy.pub` in
   `/home/deploy/.ssh/authorized_keys`; in GitHub unter Settings › Environments › `dev` die Secrets
   `DEPLOY_SSH_KEY` (Inhalt von `deploy`) und `DEPLOY_KNOWN_HOSTS` (`ssh-keyscan -t ed25519 <host>`) sowie die Variable
   `DEPLOY_HOST` anlegen.
6. Actions › «deploy-dev» › Run workflow. Danach erstes Konto anlegen:
   `docker compose -f /opt/eduksx-connectors/server/compose.yaml exec testplattform php artisan testplattform:konto-anlegen <mail> "<Name>" --rolle=admin`

## Protokolle: 30 Tage (#295)

Die drei Dienste schreiben ins Systemjournal (`logging: journald` in `compose.yaml`), das Zeilen nach 30 Tagen löscht.
Die Grenze gilt für das ganze Journal des Servers, auch für Meldungen des Systems. Lesen wie bisher:
`docker compose -f server/compose.yaml logs connectors` oder als root `journalctl CONTAINER_TAG=eduksx-connectors/<container>`.
Wird das Journal grösser als 1 GB, löscht es schon früher (`SystemMaxUse`). Das Journal lesen können root und die
Gruppen `systemd-journal` und `adm`, über Docker auch die Gruppe `docker`; sie sehen das ganze Journal des Servers.

Stand 19.12.2026: Den Server gibt es noch nicht. Beim Einrichten setzt `einrichten.sh` die Grenze von selbst; die
folgenden Schritte braucht es nur für einen Server, der vor #295 eingerichtet wurde. Nach dem ersten Deploy Schritt 3
ausführen (Status: Offen).

Bestehender Server, einmalig:

1. Als root, ohne den laufenden Stand zu wechseln: Skript holen, durchlesen, ausführen.
   `cd /opt/eduksx-connectors && sudo -u deploy git fetch origin main && sudo -u deploy git show FETCH_HEAD:server/protokolle.sh > /root/protokolle.sh`,
   dann `less /root/protokolle.sh && bash /root/protokolle.sh`. Der Deploy verweigert den Start, solange dieser Schritt fehlt.
2. Actions › «deploy-dev» › Run workflow. Die Container entstehen neu; ihre bisherigen Protokolldateien von Docker
   fallen mit den alten Containern weg.
3. Prüfen: `journalctl --no-pager -q --until "-31d" -n 5` zeigt keine Zeile (das Journal löscht ganze Tagesdateien,
   darum ein Tag Spielraum), und `ls /var/lib/docker/containers/*/*-json.log` findet für die drei Dienste keine Datei mehr.

Nicht erfasst: weitere Protokolldateien des Servers unter `/var/log` (z. B. `auth.log`, `syslog`, falls `rsyslog` läuft;
das Skript meldet es) und der Dateikanal der Testplattform im Volume, falls er statt `stderr` gewählt wird (dort gelten
30 Tagesdateien).

Kopien: Legt der Anbieter oder ein eigener Lauf Sicherungen oder Schnappschüsse des Servers an, enthalten sie das
Journal mit. Ihre Aufbewahrung zählt zur Frist dazu und ist in `docs/DATENSCHUTZ.md` als offener Punkt geführt.

## Hinweise

- Datenschutz (#52): Betrieb in der Schweiz, HTTPS, Zugangsdaten nur auf dem Server, keine gespeicherten Personendaten
  in den APIs; die Testplattform speichert Importdateien verschlüsselt und löscht sie nach der Kontrolle.
- Die eigenen Testseiten der APIs (`/escola/testseite` usw.) sind von aussen nicht erreichbar; getestet wird über die
  Testplattform DEV.
- Lokal prüfen: `python3 pruefen.py server` (startet alle APIs im Testclient und fragt `/health` und `plugin.json` ab).
