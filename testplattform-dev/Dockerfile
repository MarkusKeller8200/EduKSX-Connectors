# EduKSX-Connectors – Testplattform DEV (#209). Nur für DEV, nie Produktion (APP_ENV=production bricht ab).
# Build-Kontext ist das ganze Repository (braucht apis/ und shared/ für die Beschreibungen der APIs):
#   docker build -f testplattform-dev/Dockerfile -t eduksx-testplattform-dev .

# ---------- Beschreibungen der APIs (plugin.json) als Rückfall ----------
FROM python:3.13-slim AS manifeste
WORKDIR /repo
COPY apis ./apis
COPY shared ./shared
RUN set -e; mkdir -p /out; for d in apis/*/; do n=$(basename "$d"); case "$n" in _*) continue;; esac; \
        if [ -f "$d/requirements.txt" ]; then pip install --no-cache-dir -q -r "$d/requirements.txt"; fi; \
        python shared/plugin_export.py "$d" > "/out/$n.json"; \
    done

# ---------- PHP- und Frontend-Build ----------
FROM php:8.5-cli AS build
RUN apt-get update \
    && apt-get install -y --no-install-recommends git unzip \
    && rm -rf /var/lib/apt/lists/*
COPY --from=composer:2 /usr/bin/composer /usr/bin/composer
COPY --from=node:26-trixie-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:26-trixie-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm
WORKDIR /app
COPY testplattform-dev/composer.json testplattform-dev/composer.lock ./
RUN composer install --no-dev --no-interaction --no-scripts --no-autoloader --prefer-dist --ignore-platform-req=ext-zip
COPY testplattform-dev/package.json testplattform-dev/package-lock.json testplattform-dev/.npmrc ./
RUN npm ci --no-audit --no-fund
COPY testplattform-dev/ .
RUN composer dump-autoload --no-dev --optimize --classmap-authoritative \
    && php artisan package:discover --ansi \
    && npm run build \
    && rm -rf node_modules tests

# ---------- Laufzeit ----------
FROM php:8.5-apache AS app
RUN apt-get update \
    && apt-get install -y --no-install-recommends libzip-dev \
    && rm -rf /var/lib/apt/lists/* \
    && docker-php-ext-install zip \
    && a2enmod rewrite headers \
    && sed -ri 's!/var/www/html!/var/www/html/public!g' /etc/apache2/sites-available/000-default.conf \
    # kein Zugriffsprotokoll des Webservers: es trüge Pfad samt Abfrageteil und Absenderadresse (#288)
    && sed -ri '/^\s*CustomLog\s/d' /etc/apache2/sites-available/000-default.conf \
    && (a2disconf -q other-vhosts-access-log || true) \
    # Fehlerprotokoll des Webservers (#290): nur schwere Störungen des Servers selbst, ohne Absenderadresse; Zeilen
    # zu einzelnen Anfragen (sie trügen den Pfad samt Werten) fallen weg. Meldungen der Prozessverwaltung (Start,
    # Überlast «MaxRequestWorkers») bleiben sichtbar – sie nennen keine Anfrage.
    && printf '%s\n' 'ServerName localhost' 'ServerTokens Prod' 'ServerSignature Off' \
        'LogLevel crit mpm_prefork:notice' 'ErrorLogFormat "[%{cu}t] [%-m:%l] [pid %P] %M"' \
        '<Directory /var/www/html/public>' '    AllowOverride All' '</Directory>' \
        > /etc/apache2/conf-enabled/zz-testplattform.conf \
    && cp "$PHP_INI_DIR/php.ini-production" "$PHP_INI_DIR/php.ini" \
    # PHP schreibt selbst nichts ins Protokoll (#290): der Text eines Abbruchs kann Werte enthalten. Abbrüche meldet
    # die Anwendung über ihren Kanal (Art und Stelle, App\Logging\LogRule).
    && printf '%s\n' 'expose_php=Off' 'log_errors=Off' 'display_errors=Off' 'upload_max_filesize=50M' 'post_max_size=55M' 'memory_limit=256M' \
        > "$PHP_INI_DIR/conf.d/testplattform.ini"

WORKDIR /var/www/html
COPY --from=build --chown=www-data:www-data /app /var/www/html
# nur api.json je API (Liste, Ports, Sitzung) und die gebauten Beschreibungen
COPY apis/ /tmp/apis/
RUN mkdir -p /opt/apis && for f in /tmp/apis/*/api.json; do d=/opt/apis/$(basename "$(dirname "$f")"); mkdir -p "$d"; cp "$f" "$d/"; done && rm -rf /tmp/apis
COPY --from=manifeste /out /opt/manifeste
COPY testplattform-dev/docker/entrypoint.sh /usr/local/bin/testplattform-entrypoint
RUN chmod +x /usr/local/bin/testplattform-entrypoint

# MAIL_MAILER: Vorgabe «array» (verwirft), nie «log» – der schriebe ganze Mails samt Adresse ins Protokoll (#290);
# der Server setzt smtp (server/testplattform.env.example).
ARG TESTPLATTFORM_BUILD=""
ENV TESTPLATTFORM_BUILD=$TESTPLATTFORM_BUILD \
    APP_ENV=staging \
    APP_DEBUG=false \
    LOG_CHANNEL=stderr \
    MAIL_MAILER=array \
    SESSION_DRIVER=database \
    SESSION_SECURE_COOKIE=true \
    CACHE_STORE=database \
    QUEUE_CONNECTION=sync \
    DB_CONNECTION=sqlite \
    DB_DATABASE=/var/www/html/storage/app/database/testplattform.sqlite \
    TESTPLATTFORM_APIS_PATH=/opt/apis

EXPOSE 80
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD php -r 'exit(@file_get_contents("http://127.0.0.1/up") === false ? 1 : 0);'
ENTRYPOINT ["testplattform-entrypoint"]
CMD ["apache2-foreground"]
