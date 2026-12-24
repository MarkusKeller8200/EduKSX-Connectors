# EduKSX-Connectors – Connector-Server (#52): alle APIs aus apis/ in einem Python-Container, ein Worker.
# Build-Kontext ist das ganze Repository:
#   docker build -f server/Dockerfile -t eduksx-connectors .
# Basis per Digest festgelegt (#305); Dependabot schlägt neue Stände vor (.github/dependabot.yml)

# ---------- Oberfläche des öffentlichen Dienstes (#339): statische Dateien, Node kommt nicht ins fertige Image ----------
FROM node:26-trixie-slim@sha256:a74d637856659a6f5bb7e8e815a0c9c0be1901711ae0d0279c1e8a53e8d0c27e AS oberflaeche
WORKDIR /bau/oberflaeche
COPY server/oberflaeche/package.json server/oberflaeche/package-lock.json server/oberflaeche/.npmrc ./
RUN npm ci --no-audit --no-fund
COPY server/oberflaeche/ .
RUN npm run build

# ---------- Laufzeit ----------
FROM python:3.13-slim@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 CONNECTORS_REPO=/app
WORKDIR /app
COPY apis/ ./apis/
RUN set -e; for r in apis/*/requirements.txt; do case "$r" in apis/_*) continue;; esac; \
        pip install --no-cache-dir -q -r "$r"; done \
    && rm -rf apis/_vorlage apis/*/tests apis/*/.env apis/*/.env.* \
    && useradd --system --uid 10001 --home-dir /app connectors
COPY shared/ ./shared/
COPY server/connectors_server.py ./server/
COPY server/dienst/ ./server/dienst/
COPY --from=oberflaeche /bau/dienst/seite/ ./server/dienst/seite/
USER connectors
WORKDIR /app/server
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=4).status == 200 else 1)"
# Zugangsdaten und Schalter nur über Umgebungsvariablen (env_file), nie ins Image
CMD ["uvicorn", "connectors_server:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1", "--proxy-headers", "--no-server-header", "--no-access-log"]
