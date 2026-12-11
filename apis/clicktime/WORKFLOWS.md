# ClickTime-API – Workflows

Status: ✅ umgesetzt und live geprüft · ⚠️ umgesetzt, nicht live geprüft · ❌ offen

| Nr | Geschäftsfall | Status | Aufrufe |
|---|---|---|---|
| CT-1 | Verbindung prüfen | ⚠️ | `GET /status`, `GET /abteilungen` |
| CT-2 | Mitarbeitende abgleichen (Intranet ↔ ClickTime) | ⚠️ | `GET /mitarbeitende?filters=…`, `GET /abteilungen/{department}/vorgesetzte` |
| CT-3 | Monatsblatt einer Person | ⚠️ | `GET /buchungen?filters=employee_no::EQ::…|date::GE::…|date::LE::…`, `GET /genehmigungen`, `GET /kumulative`, `GET /salden` |
| CT-4 | Buchungen erfassen (Stempeln aus dem Intranet) | ⚠️ | `POST /buchungen?probelauf=true`, dann ohne Probelauf |

## Testdaten und Aufräumen

Lesend mit dem eigenen Konto. Schreibend nur mit einer Test-Person in ClickTime (im Intranet-Plugin «Endtest»);
Buchungen danach mit `DELETE /buchungen/{entry}` (`CLICKTIME_LOESCHEN=1`) entfernen und erneut lesen.
