# Deepsign-API – Workflows

Stand API: 0.6.0 · erste Fassung 05.12.2026. Übersicht aller Systeme: [docs/workflows.md](../../docs/workflows.md).

**Status:** ✅ mit der API vollständig möglich · ⚠️ teilweise · ❌ fehlt noch · 💡 neu, noch nicht geprüft
**Live:** 🧪 noch nicht live getestet · ✔️ live getestet (Datum)

| Nr | Workflow | Status | Live | Offen |
|---|---|---|---|---|
| WF-28 | Formular digital unterschreiben lassen und signiertes PDF ablegen (Übertritt Primar → Sek) | ⚠️ | 🧪 | Zugang/Testkonto Deepsign, live prüfen (README › ZU PRÜFEN, #280), Ablage in registry, Escola-Import |

Testdaten: nur erfundene PDFs mit Titel «TEST …», Unterzeichnende ausschliesslich Test-Postfächer des
Projektverantwortlichen; keine echten Eltern, keine Mobilnummern. Mitteilungen (Einladungen von Deepsign) nur nach
ausdrücklicher Freigabe im Chat mit genanntem Testempfänger (AGENTS.md).

## WF-28 Formular digital unterschreiben lassen und ablegen

**Ziel:** Das von KLP und Eltern ausgefüllte Übertrittsformular wird über Deepsign fortgeschritten (AES, ZertES)
unterschrieben, das signierte PDF in registry beim Kind abgelegt und später ins Escola-Dossier übernommen
(Entscheide U18–U25, Projekt EduKSX-Registry). Drei getrennte Dokumente: ZE1, ZE2, Rückseite.

**Schritte**
1. registry erzeugt das PDF (ohne AHV, neutraler Titel «Übertrittsformular Sek Bülach – Ref. …»).
2. `POST /api/v1/documents?probelauf=true` mit PDF und Auftrag (KLP `reihenfolge` 1, Eltern 2, Felder) – Plan prüfen.
3. `POST /api/v1/documents` mit `"starten": true` (oder zuerst Entwurf, dann `POST /api/v1/documents/{id}/start`);
   `dokument_id` und `signee_id` in registry speichern. Webhook: `webhook_url` von registry (U23).
4. Status: Webhook-Ereignis bzw. `GET /api/v1/documents/{id}` höchstens alle 15 Minuten; bei Bedarf
   `POST /api/v1/documents/{id}/remind`.
5. Bei `unterschrieben`: `GET /api/v1/documents/{id}/signed` innert 14 Tagen, Prüfsumme `X-Sha256` kontrollieren,
   verschlüsselt in registry ablegen.
6. Danach bei Deepsign löschen (`DELETE /api/v1/documents/{id}`, Z7) – sonst löscht Deepsign nach 14 Tagen.
7. Abbruch: `POST /api/v1/documents/{id}/withdraw`, dann löschen; Papier als Rückfallweg.
8. Später: Import ins Escola-SuS-Dossier über `apis/escola` (`POST /api/v1/students/{id}/documents/{folder_id}`).

**Aufräumen (Test):** Testdokumente zurückziehen und löschen (`DEEPSIGN_LOESCHEN=1` nur für den Test).

**Lücken:** L1 Mobilnummer/zweiter Faktor bei AES nicht über die API steuerbar (Z4) · L2 Löschen signierter
Dokumente braucht das Recht `canDelete` (Z7) · L3 `accessLevel` beim Escola-Upload (Issue in Escola-API).
