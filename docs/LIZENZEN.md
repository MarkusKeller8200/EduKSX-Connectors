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

| Komponente                                                       | Verwendung                                                     | Lizenz       | Vermarkten |
| ---------------------------------------------------------------- | -------------------------------------------------------------- | ------------ | ---------- |
| [python-multipart](https://github.com/Kludex/python-multipart)   | Datei-Upload der CMI- und der Deepsign-API (FastAPI-Formulare) | Apache-2.0   | ❔ offen   |
| [fastapi](https://github.com/fastapi/fastapi)                    | Web-Framework aller APIs und der Testplattform                 | MIT          | ❔ offen   |
| [uvicorn](https://github.com/encode/uvicorn)                     | ASGI-Server für APIs und Testplattform                         | BSD-3-Clause | ❔ offen   |
| [httpx](https://github.com/encode/httpx)                         | HTTP-Client zu Escola, CMI, SL-Planer; Testclient              | BSD-3-Clause | ❔ offen   |
| [beautifulsoup4](https://www.crummy.com/software/BeautifulSoup/) | HTML auswerten (Escola-API)                                    | MIT          | ❔ offen   |
| [lxml](https://github.com/lxml/lxml)                             | HTML-Parser für beautifulsoup4 (Escola-API)                    | BSD-3-Clause | ❔ offen   |

### Bau, Tests und Entwicklung (nicht ausgeliefert)

| Komponente                                     | Verwendung                             | Lizenz | Vermarkten |
| ---------------------------------------------- | -------------------------------------- | ------ | ---------- |
| [pytest](https://github.com/pytest-dev/pytest) | Tests aller APIs und der Testplattform | MIT    | ❔ offen   |

### Online-Dienste

| Komponente                                                         | Verwendung                                                      | Lizenz                          | Vermarkten |
| ------------------------------------------------------------------ | --------------------------------------------------------------- | ------------------------------- | ---------- |
| [Deepsign / DeepCloud (DeepCloud AG)](https://www.deepcloud.swiss) | Fremdsystem der Deepsign-API (digitale Unterschrift AES/ZertES) | proprietär (Vertrag der Schule) | ❔ offen   |
| [CMI Cloud / CMI-Proxy (CM Informatik AG)](https://cmiag.ch)       | Fremdsystem der CMI-API                                         | proprietär (Vertrag der Schule) | ❔ offen   |

### Vorlagen, Formatbeschreibungen und Texte

| Komponente                                                                                                                                                          | Verwendung                                                 | Lizenz                                             | Vermarkten |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- | -------------------------------------------------- | ---------- |
| [Deepsign API-Dokumentation](https://apidocs.deepcloud.swiss/deepsign-api-docs/index.html)                                                                          | Beschreibung der Deepsign-API (nur gelesen, nicht kopiert) | proprietär (öffentlich lesbar)                     | ❔ offen   |
| [CMI Power-Platform-Connector, apiDefinition.swagger.json](https://github.com/microsoft/PowerPlatformConnectors/tree/dev/certified-connectors/CM%20Informatik%20AG) | Beschreibung der CMI-API (nur gelesen, nicht kopiert)      | MIT (Repository microsoft/PowerPlatformConnectors) | ❔ offen   |

**Noch zu klären (Vermarkten):** python-multipart, Deepsign / DeepCloud (DeepCloud AG), Deepsign API-Dokumentation, CMI Cloud / CMI-Proxy (CM Informatik AG), CMI Power-Platform-Connector, apiDefinition.swagger.json, fastapi, uvicorn, httpx, beautifulsoup4, lxml, pytest

<!-- /third-party:liste -->
