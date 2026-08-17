# syntax=docker/dockerfile:1

# ---- Etapa 1: build del frontend (React + Vite + TS) ----
FROM node:20-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# ---- Etapa 2: runtime Python (FastAPI + dist estático) ----
FROM python:3.12-slim AS runtime
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

# uv para instalar dependencias de forma determinista.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

WORKDIR /app
# Instalar SOLO las dependencias (no el proyecto como wheel): así el código corre
# desde /app y config.BASE_DIR == /app, donde vive conversion_tables.yaml.
COPY pyproject.toml README.md ./
RUN uv sync --no-dev --no-install-project

# Código fuente + tabla de conversiones + build del frontend.
COPY app/ ./app/
COPY conversion_tables.yaml ./
COPY --from=frontend /app/frontend/dist ./frontend/dist

# El venv creado por uv (/app/.venv) en el PATH.
ENV PATH="/app/.venv/bin:$PATH"

# Usuario no-root.
RUN useradd -m appuser && chown -R appuser /app
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
