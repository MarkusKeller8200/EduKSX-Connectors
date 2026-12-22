# Register der Datenschutz-Auflagen – EduKSX-Connectors

Hier stehen die Auflagen aus den Datenschutzprüfungen (anwendbares Recht: IDG (Kanton Zürich)). Das Register gilt ab
Personendaten. Berührt eine Arbeit Personendaten, Anmeldung, Rechte, Protokolle, Exporte, Schnittstellen oder externe Dienste, prüft sie der
Subagent `privacy-reviewer`: zuerst den Plan, dann die Umsetzung. Eine solche Arbeit gilt erst als fertig, wenn ihre
Auflagen hier erfüllt sind. Das Register ist keine Rechtsauskunft und keine Aussage, dass das Projekt
datenschutzkonform ist. Es enthält keine Personendaten.

**Status je Auflage:** Offen, In Arbeit, Im Test, 🟢 Erledigt. Eine Auflage setzt erst die Nachprüfung bzw.
Projektverantwortliche:r auf «Erledigt». Offene Auflagen werden nachgeführt, nie stillschweigend gestrichen.

## Prüfungen

Geprüft hat jeweils der `privacy-reviewer` in eigenem Kontext, nicht die Stelle, die geplant oder umgesetzt hat.

| Prüfung | Datum | Gegenstand (Plan, Issue, PR) | Urteil | Auflagen |
| ------- | ----- | ---------------------------- | ------ | -------- |
| P1 | 22.12.2026 | Ausgehende Aufrufe, Abruflimit, Basis-Images (#298, #305, PR #306) | unbedenklich mit Auflagen | 1–4 |

Urteile: «unbedenklich», «unbedenklich mit Auflagen» oder «nicht freigeben». Ein Urteil über einen Plan gilt nicht für
die Umsetzung.

**Nicht geprüft:** P1: Server, Firewall und echte Konfiguration, Verträge, Hosting, Rechtsgrundlagen, DSFA bzw.
Vorabkontrolle.

## Auflagen

| Nr. | Prüfung | Schwere | Kurztext | Fundstelle bzw. Umsetzung | Status |
| --- | ------- | ------- | -------- | ------------------------- | ------ |
| 1 | P1 | vor dem Echtbetrieb | Ausnahmen für interne Ziele eng fassen | `shared/ausgehend.py`: Eintrag gilt genau für Schema, Name und Port; er gilt für alle APIs des Servers (keine Liste je API) | Im Test |
| 2 | P1 | vor dem Echtbetrieb | Beschreibung der ausgehenden Aufrufe genau halten | `docs/DATENSCHUTZ.md`, Zeile «Ausgehende Aufrufe» | Im Test |
| 3 | P1 | vor dem Echtbetrieb | Traefik im Server-Stack per Digest, Anbindung an Docker prüfen | `server/compose.yaml`, `server/traefik/` (#307): Digest gesetzt, Routen aus Dateien, kein Docker-Socket | Im Test |
| 4 | P1 | Hinweis | Weitere reservierte Bereiche und Metadatendienste sperren | `shared/ausgehend.py`, `shared/tests/test_ausgehend.py` | Im Test |

Schwere: blockierend (vor dem Merge), vor dem Echtbetrieb, Hinweis. Nummern werden nicht neu vergeben.
