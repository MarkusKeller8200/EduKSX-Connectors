#!/usr/bin/env bash
# Einrichtung des eigenen Infomaniak-VPS für EduKSX-Connectors (#52) – einmal als root ausführen (Ubuntu 24.04):
#   curl -fsSL https://raw.githubusercontent.com/MarkusKeller8200/EduKSX-Connectors/main/server/einrichten.sh -o einrichten.sh
#   less einrichten.sh && bash einrichten.sh
# Macht: Updates, automatische Sicherheitsupdates, Firewall (22/80/443), Docker, Benutzer «deploy» für GitHub Actions,
# Repository-Klon in /opt/eduksx-connectors, Konfigurationsdateien mit zufälligen API-Keys (nur root/deploy lesbar).
# Zugangsdaten (Escola, CMI, SL-Planer, Deepsign, Mail) trägt man danach von Hand in die .env-Dateien ein.
set -euo pipefail

ZIEL=/opt/eduksx-connectors
REPO_URL=https://github.com/MarkusKeller8200/EduKSX-Connectors.git
DEPLOY_USER=deploy

[ "$(id -u)" -eq 0 ] || { echo "Bitte als root ausführen." >&2; exit 1; }

echo "== Pakete und automatische Sicherheitsupdates"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get upgrade -y -q
apt-get install -y -q ca-certificates curl git ufw unattended-upgrades fail2ban openssl
dpkg-reconfigure -f noninteractive unattended-upgrades

echo "== Firewall: nur SSH, HTTP, HTTPS"
ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

echo "== Docker (offizielles Paket)"
if ! command -v docker >/dev/null; then
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
    chmod a+r /etc/apt/keyrings/docker.asc
    . /etc/os-release
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" \
        > /etc/apt/sources.list.d/docker.list
    apt-get update -q
    apt-get install -y -q docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
systemctl enable --now docker

echo "== Benutzer «${DEPLOY_USER}» für den Deploy aus GitHub Actions"
if ! id "$DEPLOY_USER" >/dev/null 2>&1; then
    useradd --create-home --shell /bin/bash "$DEPLOY_USER"
fi
usermod -aG docker "$DEPLOY_USER"
install -d -m 700 -o "$DEPLOY_USER" -g "$DEPLOY_USER" "/home/$DEPLOY_USER/.ssh"
touch "/home/$DEPLOY_USER/.ssh/authorized_keys"
chown "$DEPLOY_USER:$DEPLOY_USER" "/home/$DEPLOY_USER/.ssh/authorized_keys"
chmod 600 "/home/$DEPLOY_USER/.ssh/authorized_keys"

echo "== Repository nach ${ZIEL}"
if [ ! -d "$ZIEL/.git" ]; then
    git clone --depth 50 "$REPO_URL" "$ZIEL"
fi
chown -R "$DEPLOY_USER:$DEPLOY_USER" "$ZIEL"

echo "== Protokolle: höchstens 30 Tage im Systemjournal (#295)"
bash "$ZIEL/server/protokolle.sh"

echo "== Konfiguration (nur anlegen, wenn sie fehlt)"
cd "$ZIEL/server"
neu() { # Datei aus Vorlage anlegen, chmod 600
    local ziel=$1 vorlage=$2
    if [ ! -f "$ziel" ]; then
        cp "$vorlage" "$ziel"
        chown "$DEPLOY_USER:$DEPLOY_USER" "$ziel"
        chmod 600 "$ziel"
        echo "   angelegt: $ziel"
    fi
}
setzen() { # NAME=WERT in Datei setzen
    local datei=$1 name=$2 wert=$3
    if grep -q "^${name}=" "$datei"; then sed -i "s|^${name}=.*|${name}=${wert}|" "$datei"; else echo "${name}=${wert}" >> "$datei"; fi
}
neu .env .env.example
neu connectors.env connectors.env.example
neu testplattform.env testplattform.env.example
# Jede API braucht einen Schlüssel: ohne <NAME>_API_KEY bindet der Connector-Server sie nicht ein (#239)
for api in ESCOLA CMI SLPLANER DEEPSIGN CLICKTIME ENTRA JAMF INVENTORY360 EPOST LMVZ IDA GLOSSARY SBB GEOADMIN SCHULFERIEN CONFLUENCE; do
    if ! grep -q "^${api}_API_KEY=." connectors.env; then
        key=$(openssl rand -base64 24 | tr -d '/+=')
        setzen connectors.env "${api}_API_KEY" "$key"
        setzen testplattform.env "${api}_LIVE_API_KEY" "$key"
    fi
done

cat <<TEXT

Fertig. Noch von Hand:
  1. DNS: A-Eintrag connectors-dev.sekbuelach.ch → $(hostname -I | awk '{print $1}') (Cloudflare «Nur DNS»)
  2. ${ZIEL}/server/.env: ACME_EMAIL (und Adresse, falls anders)
  3. ${ZIEL}/server/connectors.env: Zugangsdaten der APIs (Schreiben bleibt aus: <API>_SCHREIBEN=0)
  4. ${ZIEL}/server/testplattform.env: Mail (MAIL_*), TESTPLATTFORM_MAIL_REDIRECT
  5. Öffentlichen Deploy-Schlüssel aus GitHub (Secret DEPLOY_SSH_KEY) in /home/${DEPLOY_USER}/.ssh/authorized_keys
  6. Erster Start:  sudo -u ${DEPLOY_USER} docker compose -f ${ZIEL}/server/compose.yaml up -d --build
  7. Erstes Konto:  sudo -u ${DEPLOY_USER} docker compose -f ${ZIEL}/server/compose.yaml exec testplattform \\
                      php artisan testplattform:konto-anlegen <mail> "<Name>" --rolle=admin
TEXT
