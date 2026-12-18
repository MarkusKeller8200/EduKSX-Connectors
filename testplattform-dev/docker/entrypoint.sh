#!/bin/sh
# Start der Testplattform DEV (#209): Ordner, Schlüssel, Beschreibungen, Migrationen, Caches.
set -e
cd /var/www/html

if [ "${APP_ENV:-}" = "production" ]; then
    echo "[testplattform] APP_ENV=production ist nicht erlaubt – nur DEV." >&2
    exit 1
fi

mkdir -p storage/app/database storage/app/manifeste storage/framework/cache/data storage/framework/sessions \
    storage/framework/views storage/logs

# APP_KEY aus der Umgebung oder einmalig im Volume erzeugen
if [ -z "${APP_KEY:-}" ]; then
    if [ ! -s storage/app/.app_key ]; then
        php -r 'echo "base64:".base64_encode(random_bytes(32));' > storage/app/.app_key
        chmod 600 storage/app/.app_key
    fi
    APP_KEY="$(cat storage/app/.app_key)"
    export APP_KEY
fi

# gebaute Beschreibungen nur übernehmen, wo noch keine von der laufenden API geladen wurde
for f in /opt/manifeste/*.json; do
    [ -s "$f" ] && [ ! -s "storage/app/manifeste/$(basename "$f")" ] && cp "$f" storage/app/manifeste/
done

[ -f "$DB_DATABASE" ] || touch "$DB_DATABASE"
chown -R www-data:www-data storage

# PHP schreibt im Betrieb selbst nichts ins Protokoll (Dockerfile, #290). Beim Start gibt es noch keine Anfrage und
# keine Werte: Fehler dieser Schritte gehen nach stderr, sonst bliebe ein Abbruch des Starts ohne Hinweis.
start() { php -d display_errors=stderr artisan "$@"; }
start migrate --force
start config:cache
start route:cache
start view:cache

# Zeitplan (#290): Aufräumen von Prüfspur, Sicherheits- und Mailprotokoll nach Ablauf der Fristen. Ohne diesen
# Prozess liefe keiner der täglichen Läufe. Ausgabe verworfen (nur Namen der Läufe); Fehler meldet die Anwendung.
# Endet der Prozess, startet ihn die Schleife nach kurzer Pause neu.
if [ "${TESTPLATTFORM_ZEITPLAN:-1}" != "0" ]; then
    ( while :; do runuser -u www-data -- php artisan schedule:work >/dev/null 2>&1 || true; sleep 10; done ) &
fi

exec "$@"
