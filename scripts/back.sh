#!/bin/sh
# Start or stop the API and its database in Docker.
set -eu
cd "$(dirname "$0")/.."

case "${1:-}" in
  up)
    if [ ! -f backend/.env ]; then
      echo "Copy backend/.env.example to backend/.env and set APP_PASSWORD first." >&2
      exit 1
    fi
    docker compose up --build --detach --wait back
    echo "API: http://localhost:8000/api/"
    ;;
  down)
    # Keeps the data: -v only removes unnamed volumes, and the database's has a name.
    docker compose rm --stop --force -v back db
    ;;
  logs) docker compose logs --follow --tail 100 back db ;;
  *)
    echo "Usage: $0 up|down|logs" >&2
    exit 2
    ;;
esac
