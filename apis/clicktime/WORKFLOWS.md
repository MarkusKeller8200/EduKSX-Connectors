# ClickTime-API – Workflows

Status: ✅ umgesetzt und live geprüft · ⚠️ umgesetzt, nicht live geprüft · ❌ offen

| Nr | Geschäftsfall | Status | Aufrufe |
|---|---|---|---|
| CT-1 | Verbindung prüfen | ⚠️ | `GET /api/v1/status`, `GET /api/v1/departments` |
| CT-2 | Mitarbeitende abgleichen (Intranet ↔ ClickTime) | ⚠️ | `GET /api/v1/employees?filters=…`, `GET /api/v1/departments/{department}/supervisors` |
| CT-3 | Monatsblatt einer Person | ⚠️ | `GET /api/v1/bookings?filters=employee_no::EQ::…|date::GE::…|date::LE::…`, `GET /api/v1/approvals`, `GET /api/v1/cumulatives`, `GET /api/v1/balances` |
| CT-4 | Buchungen erfassen (Stempeln aus dem Intranet) | ⚠️ | `POST /api/v1/bookings?probelauf=true`, dann ohne Probelauf |

## Testdaten und Aufräumen

Lesend mit dem eigenen Konto. Schreibend nur mit einer Test-Person in ClickTime (im Intranet-Plugin «Endtest»);
Buchungen danach mit `DELETE /api/v1/bookings/{entry}` (`CLICKTIME_LOESCHEN=1`) entfernen und erneut lesen.
