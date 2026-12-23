#!/usr/bin/env bash
# Neusten Stand von main auschecken, Image neu bauen und den Container «eduksx-connectors» ersetzen
# (#331; macOS: Doppelklick im Finder, Linux: ./docker-aktualisieren.command).
# Liegt die Datei ausserhalb des Projektordners, nimmt sie den Unterordner EduKSX-Connectors und lädt ihn beim ersten
# Mal herunter. Nicht versionierte Dateien wie apis/escola/.env bleiben unverändert; eigene Änderungen am Code werden
# nie verworfen, das Skript hält dann an.
set -euo pipefail

# Als Funktion ganz eingelesen, bevor sie läuft: Das Auschecken kann diese Datei ersetzen.
haupt() {
  cd "$(dirname "$0")"
  command -v git >/dev/null 2>&1 || { echo "Git fehlt. Bitte installieren: https://git-scm.com/downloads" >&2; exit 1; }
  if [ ! -e .git ]; then
    if [ ! -e EduKSX-Connectors/.git ]; then
      echo "Projekt wird heruntergeladen nach $PWD/EduKSX-Connectors ..."
      git clone https://github.com/MarkusKeller8200/EduKSX-Connectors.git EduKSX-Connectors
    fi
    cd EduKSX-Connectors
  fi

  echo "Neuster Stand wird geholt ..."
  git fetch origin main || { echo "Herunterladen fehlgeschlagen. Internetverbindung prüfen und erneut versuchen." >&2; exit 1; }
  if ! git diff --quiet --ignore-cr-at-eol HEAD --; then
    echo "Im Projektordner gibt es eigene Änderungen, darum wurde nichts aktualisiert:" >&2
    git status --short --untracked-files=no >&2
    echo "Änderungen zuerst einchecken oder mit «git stash» beiseitelegen, dann erneut starten." >&2
    echo "Den jetzigen Stand mit den Änderungen startet ./start-docker.command." >&2
    exit 1
  fi
  # Hier unterscheiden sich höchstens noch Zeilenenden; sie würden das Auschecken blockieren.
  git reset -q --hard HEAD
  git checkout -q main
  if ! git -c advice.diverging=false merge -q --ff-only origin/main; then
    echo "Der lokale Branch main hat eigene Commits oder eine Datei ist im Weg, siehe Meldung oben. Nichts wurde verworfen." >&2
    exit 1
  fi
  echo "Ausgecheckt:"
  git --no-pager log -1 --format='  %h  %cs  %s'
  exec ./start-docker.command
}
haupt; exit
