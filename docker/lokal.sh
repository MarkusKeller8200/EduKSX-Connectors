#!/usr/bin/env bash
# Connector-Service auf dem eigenen Rechner in Docker bauen und starten (#346), Container «eduksx-connectors»,
# http://localhost:8096. Nur für lokale Versuche, nie auf einem Server (dort server/compose.yaml). Unter Windows in der
# Git Bash oder per Doppelklick auf start-docker.bat.
#
#   bash docker/lokal.sh --ohne-pull    ausgecheckten Stand bauen, danach den Container ersetzen
#   bash docker/lokal.sh --nur-bauen    nur das Image bauen, der laufende Container bleibt unberührt
#
# Vertrag für Werkzeuge, die alle Module gleich bedienen (GitHub-Blueprint, GITHUB-ABLAUF.md §6 «Lokal in Docker»):
#   - keine Rückfrage, keine Tests und Prüfungen, nichts von GitHub holen
#   - schlägt das Bauen fehl, läuft der bisherige Container weiter
#   - Rückgabewert 0 nur, wenn der Container gesund läuft (bei --nur-bauen: wenn das Image gebaut ist)
#   - letzte Zeile bei Erfolg: «Bereit: <Adresse> (Stand <Commit>)» bzw. «Gebaut: Stand <Commit>»
#
# Der Service speichert nichts und hat kein Volume. Sitzungen liegen im Speicher: Nach dem Ersetzen neu anmelden.
#
# Freiwillig über Umgebungsvariablen; ohne Angabe gilt, was der bisherige Container hatte:
#   EDUKSX_PORT=8097                                         anderer Port (Vorgabe 8096)
#   DIENST_MICROSOFT_CLIENT_ID, DIENST_MICROSOFT_MANDANT     Anmeldung mit Microsoft-Konto (docs/OEFFENTLICHER-SERVICE.md)
set -euo pipefail

PROJEKT=eduksx-connectors
CONTAINER=eduksx-connectors
DIENST=dienst
# Git Bash soll Pfade in Docker-Befehlen nicht in Windows-Pfade umschreiben
export MSYS_NO_PATHCONV=1

fehler() {
    printf '\n[Fehler] %s\n' "$*" >&2
    exit 1
}

# Angabe zum bisherigen Container, auch wenn er angehalten ist; leer ohne Container
bisher() { # <Format für docker inspect>
    docker container inspect -f "$1" "$CONTAINER" 2> /dev/null || true
}

bisherige_variable() { # <Name>
    bisher '{{range .Config.Env}}{{println .}}{{end}}' | sed -n "s/^$1=//p"
}

main() {
    local nur_bauen=nein stand="ohne Git" besitzer adresse
    case "${1:-}" in
        --ohne-pull | "") ;;
        --nur-bauen) nur_bauen=ja ;;
        *) fehler "Unbekannte Angabe: $1 (erlaubt: --ohne-pull, --nur-bauen)" ;;
    esac

    cd "$(dirname "${BASH_SOURCE[0]}")/.."
    command -v docker > /dev/null || fehler "Docker fehlt: https://www.docker.com/products/docker-desktop/"
    docker info > /dev/null 2>&1 || fehler "Docker läuft nicht. Bitte Docker Desktop starten."

    # Ohne .git (ZIP aus einem Release) gibt es keinen Commit; «.git» ist in einem Worktree eine Datei
    if [ -e .git ] && command -v git > /dev/null; then
        stand="$(git rev-parse --short HEAD)"
    fi

    besitzer="$(bisher '{{index .Config.Labels "com.docker.compose.project"}}/{{index .Config.Labels "com.docker.compose.service"}}')"
    case "$besitzer" in
        "") ;;
        "$PROJEKT/$DIENST")
            export EDUKSX_PORT="${EDUKSX_PORT:-$(bisher '{{range index .HostConfig.PortBindings "8080/tcp"}}{{.HostPort}}{{end}}')}"
            export DIENST_MICROSOFT_CLIENT_ID="${DIENST_MICROSOFT_CLIENT_ID:-$(bisherige_variable DIENST_MICROSOFT_CLIENT_ID)}"
            export DIENST_MICROSOFT_MANDANT="${DIENST_MICROSOFT_MANDANT:-$(bisherige_variable DIENST_MICROSOFT_MANDANT)}"
            ;;
        *)
            [ "$nur_bauen" = ja ] || fehler "Es gibt schon einen Container «$CONTAINER», den dieses Skript nicht angelegt hat. Zuerst umbenennen und anhalten: docker rename $CONTAINER $CONTAINER-alt, dann docker stop $CONTAINER-alt"
            ;;
    esac
    local compose=(docker compose -p "$PROJEKT" -f server/compose.lokal.yaml)

    echo "Image bauen (Stand $stand, beim ersten Mal einige Minuten) …"
    "${compose[@]}" build "$DIENST" || fehler "Bauen fehlgeschlagen. Ein bisheriger Container bleibt unverändert."
    if [ "$nur_bauen" = ja ]; then
        echo "Gebaut: Stand $stand"
        return 0
    fi

    echo "Container ersetzen …"
    if ! "${compose[@]}" up -d --no-build --force-recreate --wait --wait-timeout 300 "$DIENST"; then
        "${compose[@]}" logs --tail=60 "$DIENST" >&2 || true
        fehler "Der Container startet nicht oder ist nicht gesund, Meldungen oben. Ist der Port ${EDUKSX_PORT:-8096} belegt, EDUKSX_PORT=8097 setzen und erneut starten."
    fi

    # Vom Neubau abgelöste Images dieser Anwendung entfernen, andere bleiben
    docker image prune -f --filter "label=ch.eduksx.lokal=connectors" > /dev/null 2>&1 || true

    adresse="$("${compose[@]}" port "$DIENST" 8080)"
    echo "Bereit: http://localhost:${adresse##*:} (Stand $stand)"
}

# In einer Zeile mit exit: Die Datei darf sich ändern, während sie läuft
main "$@"; exit
