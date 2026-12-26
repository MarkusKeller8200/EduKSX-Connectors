#!/usr/bin/env bash
# Anwendung im lokalen Docker bauen und starten (#328; macOS: Doppelklick im Finder, Linux: ./start-docker.command)
#   ./start-docker.command             Image bauen, starten, Browser öffnen (auch nach Änderungen am Code)
#   ./start-docker.command stop        beenden
#   ./start-docker.command protokoll   Meldungen der Anwendung zeigen
# Der Ablauf steht in docker/lokal.sh (#346). Neusten Stand holen und Container ersetzen: ./docker-aktualisieren.command
# Anderer Port: EDUKSX_PORT=8097 ./start-docker.command
set -euo pipefail
cd "$(dirname "$0")"
compose() { docker compose -f server/compose.lokal.yaml "$@"; }

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker fehlt. Bitte Docker Desktop installieren: https://www.docker.com/products/docker-desktop/" >&2
  exit 1
fi
if ! docker info >/dev/null 2>&1; then
  echo "Docker läuft nicht. Bitte Docker Desktop starten, warten bis es bereit ist, dann erneut versuchen." >&2
  exit 1
fi

case "${1:-}" in
  "") ;;
  stop) compose down; exit ;;
  protokoll) compose logs -f; exit ;;
  *) echo "Unbekannt: $1 – möglich sind «stop» und «protokoll»." >&2; exit 1 ;;
esac

if ! bash docker/lokal.sh --ohne-pull; then
  echo "Meldungen der Anwendung zeigt: ./start-docker.command protokoll" >&2
  exit 1
fi
echo "Beenden: ./start-docker.command stop"
adresse="$(docker port eduksx-connectors 8080 | head -n 1)"
adresse="http://localhost:${adresse##*:}"
if command -v open >/dev/null 2>&1; then open "$adresse"; elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$adresse" >/dev/null 2>&1 || true; fi
