#!/usr/bin/env bash
# f1api.dev was disabled (HTTP 402) 2026-11-04. Source is now Jolpica (Ergast successor);
# f1_convert.py reshapes it into the JSON the Glance widgets read. Old files kept on failure.
set -u
out="$(dirname "$0")/../assets/f1"
mkdir -p "$out"
exec python3 "$(dirname "$0")/f1_convert.py" "$out"
