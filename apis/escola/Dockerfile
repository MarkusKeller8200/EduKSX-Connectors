# Escola-API als einzelnes Image. Build-Kontext ist das ganze Repository (braucht shared/: Schlüsselprüfung, Vertrag,
# Schutz der ausgehenden Aufrufe):
#   docker build -f apis/escola/Dockerfile -t escola-api .
# Basis per Digest festgelegt (#305); Dependabot schlägt neue Stände vor (.github/dependabot.yml)
FROM python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14
WORKDIR /app/apis/escola
COPY apis/escola/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY apis/escola/api.json .
COPY apis/escola/escola_api ./escola_api
COPY shared /app/shared
EXPOSE 8080
# Zugangsdaten und Schalter nur über Umgebungsvariablen (--env-file), nie ins Image
CMD ["uvicorn", "escola_api.app:app", "--host", "0.0.0.0", "--port", "8080", "--no-access-log"]
