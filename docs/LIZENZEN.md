# Lizenzen

Eigene Einschätzungen (Rechte am Code, Dienste, Vorlagen) gehören hierher; beim Neuerzeugen ersetzt `third_party.py --lizenzen` nur den markierten Block unten.

## Komponenten und Lizenzen

<!-- third-party:liste -->

Erzeugt aus `docs/third-party.json` mit `python3 .github/blueprint/third_party.py --lizenzen`. Die Spalte «Vermarkten» sagt, ob ein vermarktetes bzw. kostenpflichtiges Angebot die Komponente so einsetzen darf.

### Dieses Projekt

| Komponente                                                                 | Verwendung     | Lizenz | Vermarkten |
| -------------------------------------------------------------------------- | -------------- | ------ | ---------- |
| [EduKSX-Connectors](https://github.com/MarkusKeller8200/eduksx-connectors) | Dieses Projekt | –      | ❔ offen   |

### Im Programm bzw. auf dem Server enthalten

| Komponente                                                     | Verwendung                                   | Lizenz     | Vermarkten |
| -------------------------------------------------------------- | -------------------------------------------- | ---------- | ---------- |
| [python-multipart](https://github.com/Kludex/python-multipart) | Datei-Upload der CMI-API (FastAPI-Formulare) | Apache-2.0 | ❔ offen   |

### Online-Dienste

| Komponente                                                   | Verwendung              | Lizenz                          | Vermarkten |
| ------------------------------------------------------------ | ----------------------- | ------------------------------- | ---------- |
| [CMI Cloud / CMI-Proxy (CM Informatik AG)](https://cmiag.ch) | Fremdsystem der CMI-API | proprietär (Vertrag der Schule) | ❔ offen   |

### Vorlagen, Formatbeschreibungen und Texte

| Komponente                                                                                                                                                          | Verwendung                                            | Lizenz                                             | Vermarkten |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- | -------------------------------------------------- | ---------- |
| [CMI Power-Platform-Connector, apiDefinition.swagger.json](https://github.com/microsoft/PowerPlatformConnectors/tree/dev/certified-connectors/CM%20Informatik%20AG) | Beschreibung der CMI-API (nur gelesen, nicht kopiert) | MIT (Repository microsoft/PowerPlatformConnectors) | ❔ offen   |

**Noch zu klären (Vermarkten):** python-multipart, CMI Cloud / CMI-Proxy (CM Informatik AG), CMI Power-Platform-Connector, apiDefinition.swagger.json

<!-- /third-party:liste -->
