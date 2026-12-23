#!/bin/sh
# Installer skill website-cloner (macOS/Linux). Meneruskan semua argumen
# ke pasang.py. Contoh: ./pasang.sh --semua
set -e
cd "$(dirname "$0")"
if command -v python3 >/dev/null 2>&1; then
  exec python3 pasang.py "$@"
elif command -v python >/dev/null 2>&1; then
  exec python pasang.py "$@"
else
  echo "Python tidak ditemukan. Pasang Python 3.9+ dari https://www.python.org/ lalu ulangi." >&2
  exit 1
fi
