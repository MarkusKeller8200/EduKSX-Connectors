#!/usr/bin/env bash
# Aufbewahrung der Server-Protokolle: 30 Tage (#295, Entscheid 17.12.2026, docs/DATENSCHUTZ.md). Als root ausführen:
#   bash /opt/eduksx-connectors/server/protokolle.sh
# Die Dienste in compose.yaml schreiben ins Systemjournal (Treiber journald). Docker allein begrenzt Protokolle nur
# nach Grösse; das Journal löscht nach Alter. Die Grenze gilt für das ganze Journal des Servers, also auch für die
# Meldungen des Systems (Anmeldungen per SSH, Firewall). Über 1 GB löscht das Journal schon früher. Mehrfaches
# Ausführen schadet nicht.
set -euo pipefail

TAGE=30
DATEI=/etc/systemd/journald.conf.d/30-eduksx-protokolle.conf

[ "$(id -u)" -eq 0 ] || { echo "Bitte als root ausführen." >&2; exit 1; }

install -d -m 755 "$(dirname "$DATEI")"
# MaxFileSec: Das Journal löscht ganze Dateien. Ohne tägliche Datei bliebe eine Zeile bis zu einem Monat länger.
cat > "$DATEI" <<CONF
# EduKSX-Connectors: Protokolle höchstens ${TAGE} Tage (server/protokolle.sh, #295)
[Journal]
Storage=persistent
MaxRetentionSec=${TAGE}day
MaxFileSec=1day
SystemMaxUse=1G
CONF
chmod 644 "$DATEI"
systemctl restart systemd-journald
# Bestehendes sofort auf die Frist kürzen
journalctl --rotate >/dev/null
journalctl --vacuum-time="${TAGE}d" >/dev/null

echo "Journal: höchstens ${TAGE} Tage ($DATEI)."
# Kontrolle: Das Journal löscht ganze Tagesdateien, darum ein Tag Spielraum
ALT=$(journalctl --no-pager -q --until "-$((TAGE + 1))d" -n 5 | wc -l)
echo "Zeilen älter als $((TAGE + 1)) Tage: ${ALT} (erwartet 0)."
if systemctl is-active --quiet rsyslog 2>/dev/null; then
    echo "Hinweis: rsyslog läuft. Dateien unter /var/log (auth.log, syslog) folgen logrotate, nicht dieser Grenze"
    echo "         (docs/DATENSCHUTZ.md, offener Punkt)."
fi
echo "Nächster Schritt: Deploy auslösen (Actions › deploy-dev). Dabei entstehen die Container neu, ihre bisherigen"
echo "Protokolldateien von Docker fallen mit den alten Containern weg."
