#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE_NAME="mcu-countdown"
APP_CONTAINER="mcu-countdown-app"
CLOUDFLARED_CONTAINER="mcu-countdown-tunnel"
NETWORK_NAME="mcu-countdown-network"
APP_PORT="${APP_PORT:-9878}"

cd "$PROJECT_DIR"

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker is required but was not found." >&2
  exit 1
fi

if ! docker info >/dev/null 2>&1; then
  echo "Docker is installed but the daemon is unavailable or this user cannot access it." >&2
  exit 1
fi

TUNNEL_TOKEN="${CLOUDFLARE_TUNNEL_TOKEN:-${1:-}}"
if [[ -z "$TUNNEL_TOKEN" ]]; then
  read -r -s -p "Cloudflare tunnel token: " TUNNEL_TOKEN
  echo
fi
if [[ -z "$TUNNEL_TOKEN" ]]; then
  echo "A Cloudflare tunnel token is required." >&2
  exit 1
fi

ENV_ARGS=()
if [[ -f "$PROJECT_DIR/.env.local" ]]; then
  ENV_ARGS+=(--env-file "$PROJECT_DIR/.env.local")
fi

docker build -t "$IMAGE_NAME" "$PROJECT_DIR"

docker network inspect "$NETWORK_NAME" >/dev/null 2>&1 ||
  docker network create "$NETWORK_NAME" >/dev/null

docker rm -f "$APP_CONTAINER" >/dev/null 2>&1 || true
docker rm -f "$CLOUDFLARED_CONTAINER" >/dev/null 2>&1 || true

docker run -d \
  --name "$APP_CONTAINER" \
  --restart unless-stopped \
  --network "$NETWORK_NAME" \
  --network-alias mcu-app \
  "${ENV_ARGS[@]}" \
  -p "127.0.0.1:${APP_PORT}:${APP_PORT}" \
  "$IMAGE_NAME" >/dev/null

docker run -d \
  --name "$CLOUDFLARED_CONTAINER" \
  --restart unless-stopped \
  --network "$NETWORK_NAME" \
  cloudflare/cloudflared:latest \
  tunnel --no-autoupdate run --token "$TUNNEL_TOKEN" >/dev/null

unset TUNNEL_TOKEN

echo "Waiting for the application..."
for _ in {1..30}; do
  if curl -fsS "http://127.0.0.1:${APP_PORT}/api/movies?debug=1" >/dev/null 2>&1; then
    echo "MCU Countdown is running at http://127.0.0.1:${APP_PORT}"
    docker ps --filter "name=$APP_CONTAINER" --filter "name=$CLOUDFLARED_CONTAINER" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
    exit 0
  fi
  sleep 1
done

echo "The application did not become healthy. Check logs:" >&2
echo "docker logs $APP_CONTAINER" >&2
echo "docker logs $CLOUDFLARED_CONTAINER" >&2
exit 1
