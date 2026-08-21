#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

ensure_env_file() {
  if [[ ! -f ".env" ]]; then
    cp ".env.example" ".env"
    echo "Arquivo .env criado a partir de .env.example."
  fi
}

stop_running_containers() {
  if [[ -n "$(docker compose ps -q --status running)" ]]; then
    echo "Containers do TalkDoc em execucao encontrados. Derrubando antes de subir novamente..."
    docker compose down
  fi
}

case "${1:-up}" in
  up)
    ensure_env_file
    stop_running_containers
    docker compose up --build
    ;;
  start)
    ensure_env_file
    stop_running_containers
    docker compose up -d --build
    ;;
  stop)
    docker compose down
    ;;
  restart)
    ensure_env_file
    docker compose down
    docker compose up --build
    ;;
  test-backend)
    ensure_env_file
    docker compose run --build --rm backend pytest
    ;;
  logs)
    docker compose logs -f
    ;;
  ps)
    docker compose ps
    ;;
  *)
    echo "Uso: ./run.sh [up|start|stop|restart|test-backend|logs|ps]"
    exit 1
    ;;
esac
