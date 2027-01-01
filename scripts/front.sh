#!/bin/sh
# Start or stop the site in Docker.
set -eu
cd "$(dirname "$0")/.."

case "${1:-}" in
  up)
    # Remove the old container with its unnamed volumes, so node_modules always matches package-lock.json
    # and no old copies stay on the disk.
    docker compose rm --stop --force -v front
    docker compose up --build --detach --wait front
    echo "Site: http://localhost:3000"
    ;;
  down) docker compose rm --stop --force -v front ;;
  logs) docker compose logs --follow --tail 100 front ;;
  *)
    echo "Usage: $0 up|down|logs" >&2
    exit 2
    ;;
esac
