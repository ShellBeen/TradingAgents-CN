#!/usr/bin/env bash

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cd "$ROOT_DIR" || exit 1

if [ ! -x "$ROOT_DIR/stop_all.sh" ]; then
    echo "[stop_all.command] stop_all.sh not found or not executable."
    echo "Press Enter to close."
    read -r
    exit 1
fi

bash "$ROOT_DIR/stop_all.sh"
EXIT_CODE=$?

echo
echo "[stop_all.command] stop_all.sh exited with code $EXIT_CODE."
echo "Press Enter to close."
read -r

exit "$EXIT_CODE"
