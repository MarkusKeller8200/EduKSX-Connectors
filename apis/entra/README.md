# Entra-API

Personen und Gruppen aus **Microsoft Entra ID** (Microsoft Graph v1.0) für das Intranet und weitere
EduKSX-Module. Übernommen aus dem Intranet-Plugin «Microsoft 365 / Entra ID» 1.0 (sek-intranet, `plugins/Entra`).

Zielbild «schärfere Trennung» (11.12.2026): Zugriffe auf Fremdsysteme laufen über den Connector-Server, die
Laravel-Apps sprechen nur die Connector-API. Das Intranet-Plugin bleibt unverändert in Betrieb; eine Umstellung des
Intranets auf diese API braucht ein separates Ja. Issue #225, Meilenstein «Entra-API 0.1.0».

Version und Stand: siehe `api.json` und [Versionen](#versionen).

## Stand

- 7 Endpunkte aus dem Intranet-Plugin, mit deutschen Pfaden, als Durchreiche (`shared/fremd_api.py`).
- Tests nur gegen ein nachgebautes Fremdsystem (`tests/test_api.py`, ohne Netzwerk). **Über den Connector nicht
  live geprüft.**
- Nicht übernommen: «Termine eines Kalenders» (im Plugin nur geplant, braucht weitere Berechtigungen) und die Kachel.
- Mitglied hinzufügen prüft, dass `@odata.id` auf ein Verzeichnisobjekt dieses Graph zeigt.

## Einrichten

1. App-Registrierung im Entra-Tenant mit Anwendungsberechtigungen (Administratorzustimmung): Organization.Read.All,
   User.Read.All, GroupMember.Read.All; zum Hinzufügen GroupMember.ReadWrite.All.
2. `.env.example` nach `.env` kopieren, `ENTRA_TENANT_ID`, `ENTRA_CLIENT_ID`, `ENTRA_CLIENT_SECRET`, `ENTRA_API_KEY`
   setzen (auf dem Connector-Server in `connectors.env`).
3. `uvicorn entra_api.app:app --port 8085`, dann `GET /status` → `konfiguriert: true`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`ENTRA_SCHREIBEN=1`, API-Key, `?probelauf=true`) · 🗑️ zusätzlich
`ENTRA_LOESCHEN=1` · ⏳ geplant · 👤 liefert Personendaten. Jeder Aufruf braucht `X-API-Key`, sobald `ENTRA_API_KEY`
gesetzt ist. Parameter heissen wie im Fremdsystem; Antworten kommen unverändert zurück.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler (ohne Geheimnisse) | – |
| GET | `/organisation` | 🔓 | Organisation (Tenant) | `GET /organization` |
| GET | `/benutzer` | 🔓 | Benutzer | `GET /users` |
| GET | `/benutzer/{id}` | 🔓 | Ein Benutzer | `GET /users/{id}` |
| GET | `/benutzer/{id}/gruppen` | 🔓 | Gruppen eines Benutzers | `GET /users/{id}/memberOf` |
| GET | `/gruppen` | 🔓 | Gruppen | `GET /groups` |
| GET | `/gruppen/{id}/mitglieder` | 🔓 | Mitglieder einer Gruppe | `GET /groups/{id}/members` |
| POST | `/gruppen/{id}/mitglieder` | ✏️ | Mitglied hinzufügen | `POST /groups/{id}/members/$ref` |

## Besonderheiten

- Token per Client Credentials an `login.microsoftonline.com/{tenant}/oauth2/v2.0/token`, Scope
  `https://graph.microsoft.com/.default`, nur im Speicher; nach 401 einmal neu.
- OData-Parameter (`$select`, `$top`, `$filter`) werden unverändert weitergegeben.
- Fehler des Fremdsystems: 400/422 mit Meldung, 401/403 → 401/403, 404 → 404, 429 → 429, 5xx → 502; fehlende
  Zugangsdaten → 501. Protokoll nur mit Methode, Pfad-Muster und Statuscode.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 11.12.2026 | Erste Version: Endpunkte aus dem Intranet-Plugin übernommen (#225) |
