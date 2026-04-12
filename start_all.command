#!/usr/bin/env bash

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cd "$ROOT_DIR" || exit 1

if [ ! -x "$ROOT_DIR/start_all.sh" ]; then
    echo "[start_all.command] start_all.sh not found or not executable."
    echo "Press Enter to close."
    read -r
    exit 1
fi

bash "$ROOT_DIR/start_all.sh"
EXIT_CODE=$?

echo
echo "[start_all.command] start_all.sh exited with code $EXIT_CODE."
echo "Press Enter to close."
read -r

exit "$EXIT_CODE"
