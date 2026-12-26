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

| Komponente                                                                    | Verwendung                                                                                          | Lizenz       | Vermarkten |
| ----------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- | ------------ | ---------- |
| [python-multipart](https://github.com/Kludex/python-multipart)                | Datei-Upload der CMI- und der Deepsign-API (FastAPI-Formulare)                                      | Apache-2.0   | ❔ offen   |
| [fastapi](https://github.com/fastapi/fastapi)                                 | Web-Framework aller APIs und der Testplattform                                                      | MIT          | ❔ offen   |
| [uvicorn](https://github.com/encode/uvicorn)                                  | ASGI-Server für APIs und Testplattform                                                              | BSD-3-Clause | ❔ offen   |
| [httpx](https://github.com/encode/httpx)                                      | HTTP-Client zu Escola, CMI, SL-Planer; Testclient                                                   | BSD-3-Clause | ❔ offen   |
| [beautifulsoup4](https://www.crummy.com/software/BeautifulSoup/)              | HTML auswerten (Escola-API)                                                                         | MIT          | ❔ offen   |
| [lxml](https://github.com/lxml/lxml)                                          | HTML-Parser für beautifulsoup4 (Escola-API)                                                         | BSD-3-Clause | ❔ offen   |
| [Laravel](https://github.com/laravel/framework)                               | Grundgerüst der Testplattform DEV                                                                   | MIT          | ❔ offen   |
| [Inertia.js (Laravel)](https://github.com/inertiajs/inertia-laravel)          | Seiten der Testplattform DEV (Server-Seite)                                                         | MIT          | ❔ offen   |
| [EduKSX Core](https://github.com/MarkusKeller8200/EduKSX-Core)                | Anmeldung mit 2FA, Rollen, Mail-Verbindungen (Testplattform DEV)                                    | MIT          | ❔ offen   |
| [OpenSpout](https://github.com/openspout/openspout)                           | CSV/XLSX lesen im Import-Assistenten (Testplattform DEV)                                            | MIT          | ❔ offen   |
| [EduKSX UI](https://github.com/MarkusKeller8200/EduKSX-UI)                    | Bausteine, Farben und Masse der Oberflächen (Testplattform DEV 0.10.0, öffentlicher Service 0.16.0) | MIT          | ❔ offen   |
| [Inertia.js (React)](https://github.com/inertiajs/inertia)                    | Seiten der Testplattform DEV (Browser-Seite)                                                        | MIT          | ❔ offen   |
| [React](https://github.com/facebook/react)                                    | Oberflächen der Testplattform DEV und des öffentlichen Service                                      | MIT          | ❔ offen   |
| [Lucide](https://github.com/lucide-icons/lucide)                              | Symbole der Testplattform DEV und des öffentlichen Service (über @eduksx/ui)                        | ISC          | ❔ offen   |
| [Inter (Fontsource)](https://github.com/rsms/inter)                           | Schrift der Oberfläche des öffentlichen Service, selbst gehostet                                    | OFL-1.1      | ❔ offen   |
| [JetBrains Mono (Fontsource)](https://github.com/JetBrains/JetBrainsMono)     | Schrift für Code in der Oberfläche des öffentlichen Service, selbst gehostet                        | OFL-1.1      | ❔ offen   |
| [Space Grotesk (Fontsource)](https://github.com/floriankarsten/space-grotesk) | Titelschrift der Stile Campus und Bühne im öffentlichen Service, selbst gehostet                    | OFL-1.1      | ❔ offen   |
| [Traefik](https://github.com/traefik/traefik)                                 | HTTPS und Weiterleitung auf dem DEV-Server (server/compose.yaml)                                    | MIT          | ❔ offen   |

### Bau, Tests und Entwicklung (nicht ausgeliefert)

| Komponente                                                          | Verwendung                                                               | Lizenz | Vermarkten |
| ------------------------------------------------------------------- | ------------------------------------------------------------------------ | ------ | ---------- |
| [pytest](https://github.com/pytest-dev/pytest)                      | Tests aller APIs und der Testplattform                                   | MIT    | ❔ offen   |
| [Tailwind CSS](https://github.com/tailwindlabs/tailwindcss)         | Gestaltung der Testplattform DEV und des öffentlichen Service (beim Bau) | MIT    | ❔ offen   |
| [Vite](https://github.com/vitejs/vite)                              | Bau der Oberfläche des öffentlichen Service                              | MIT    | ❔ offen   |
| [Vite+ (vite-plus-core)](https://github.com/voidzero-dev/vite-plus) | Bau der Oberfläche der Testplattform DEV                                 | MIT    | ❔ offen   |

### Online-Dienste

| Komponente                                                                        | Verwendung                                                      | Lizenz                           | Vermarkten |
| --------------------------------------------------------------------------------- | --------------------------------------------------------------- | -------------------------------- | ---------- |
| [Deepsign / DeepCloud (DeepCloud AG)](https://www.deepcloud.swiss)                | Fremdsystem der Deepsign-API (digitale Unterschrift AES/ZertES) | proprietär (Vertrag der Schule)  | ❔ offen   |
| [CMI Cloud / CMI-Proxy (CM Informatik AG)](https://cmiag.ch)                      | Fremdsystem der CMI-API                                         | proprietär (Vertrag der Schule)  | ❔ offen   |
| [transport.opendata.ch (Opendata.ch)](https://transport.opendata.ch)              | Fremdsystem der SBB-API (Fahrplan)                              | Nutzung frei, Limit je Tag       | ❔ offen   |
| [data.sbb.ch (SBB)](https://data.sbb.ch/conditions)                               | Fremdsystem der SBB-API (offene Daten)                          | Bedingungen der SBB              | ❔ offen   |
| [OpenHolidays API](https://www.openholidaysapi.org)                               | Fremdsystem der Schulferien-API                                 | öffentlich, siehe Website        | ❔ offen   |
| [geo.admin.ch (swisstopo)](https://www.geo.admin.ch/en/general-terms-of-use-fsdi) | Fremdsystem der GeoAdmin-API                                    | Nutzungsbedingungen des Bundes   | ❔ offen   |
| [Confluence Cloud (Atlassian)](https://developer.atlassian.com/cloud/confluence/) | Fremdsystem der Confluence-API (ICT-Wiki)                       | Vertrag der Schule mit Atlassian | ❔ offen   |

### Vorlagen, Formatbeschreibungen und Texte

| Komponente                                                                                                                                                          | Verwendung                                                 | Lizenz                                             | Vermarkten |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- | -------------------------------------------------- | ---------- |
| [Deepsign API-Dokumentation](https://apidocs.deepcloud.swiss/deepsign-api-docs/index.html)                                                                          | Beschreibung der Deepsign-API (nur gelesen, nicht kopiert) | proprietär (öffentlich lesbar)                     | ❔ offen   |
| [CMI Power-Platform-Connector, apiDefinition.swagger.json](https://github.com/microsoft/PowerPlatformConnectors/tree/dev/certified-connectors/CM%20Informatik%20AG) | Beschreibung der CMI-API (nur gelesen, nicht kopiert)      | MIT (Repository microsoft/PowerPlatformConnectors) | ❔ offen   |

**Noch zu klären (Vermarkten):** python-multipart, Deepsign / DeepCloud (DeepCloud AG), Deepsign API-Dokumentation, CMI Cloud / CMI-Proxy (CM Informatik AG), CMI Power-Platform-Connector, apiDefinition.swagger.json, fastapi, uvicorn, httpx, beautifulsoup4, lxml, pytest, Laravel, Inertia.js (Laravel), EduKSX Core, OpenSpout, EduKSX UI, Inertia.js (React), React, Lucide, Tailwind CSS, Inter (Fontsource), JetBrains Mono (Fontsource), Space Grotesk (Fontsource), Vite, Vite+ (vite-plus-core), Traefik, transport.opendata.ch (Opendata.ch), data.sbb.ch (SBB), OpenHolidays API, geo.admin.ch (swisstopo), Confluence Cloud (Atlassian)

<!-- /third-party:liste -->
