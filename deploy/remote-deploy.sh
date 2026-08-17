#!/usr/bin/env bash
# Script que se ejecuta EN la EC2 (vía SSM AWS-RunShellScript) para desplegar órdenes.
# El workflow sustituye __IMAGE__ y __COMPOSE_B64__ antes de enviarlo; no se ejecuta
# tal cual desde el repo. Requiere en el host: docker + docker compose + aws cli, y
# que el instance profile permita pull del ECR ordenes-api.
set -euo pipefail

IMAGE="__IMAGE__"
DIR=/opt/ordenes

mkdir -p "$DIR"
echo "__COMPOSE_B64__" | base64 -d > "$DIR/docker-compose.yml"
echo "ORDENES_IMAGE=${IMAGE}" > "$DIR/.env"

aws ecr get-login-password --region us-east-1 \
  | docker login --username AWS --password-stdin 588301175237.dkr.ecr.us-east-1.amazonaws.com

docker compose -f "$DIR/docker-compose.yml" --env-file "$DIR/.env" up -d --pull always

# Healthcheck: hasta 60 s a que /api/health responda en el puerto local 8090.
ok=0
for _ in $(seq 1 12); do
  sleep 5
  if curl -fsS http://127.0.0.1:8090/api/health >/dev/null 2>&1; then
    ok=1
    break
  fi
done
if [ "$ok" != "1" ]; then
  echo "healthcheck FALLO: la app no respondió en 127.0.0.1:8090/api/health"
  docker logs --tail 50 ordenes-api || true
  exit 1
fi
echo "healthcheck OK: desplegado ${IMAGE}"

# Limpieza de imágenes viejas sin usar (ahorro de disco).
docker image prune -f >/dev/null || true
