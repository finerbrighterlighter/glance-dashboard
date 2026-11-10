#!/usr/bin/env bash
# Store the read-only HostHatch API key for the HostHatch widget (scripts/hosthatch_cache.py).
# Create the key at https://console.hosthatch.com/users/profile/ (API Keys, tick "Read-only").
# Prompts without echo, then checks the key against the HostHatch API:
#   1. GET /projects/ answers 200 (key is valid).
#   2. DELETE of a snapshot id that does not exist answers 403 read_only_key (key is read-only).
#      A full-access key answers 404 there and changes nothing; the script then refuses it.
#   3. The project lists the server "oslo".
# Writes HOSTHATCH_API_KEY into ~/containers/glance/.env on oslo (replaces an old value), locally when run
# on oslo, else over ssh. The Glance container reads .env too; that is fine for a read-only key (same as CF_API_TOKEN).
set -euo pipefail

base="https://console.hosthatch.com/api/v1"

read -rsp "HostHatch read-only API key: " key
echo
[ -n "$key" ] || { echo "empty key, nothing written" >&2; exit 1; }

api() { # api METHOD PATH -> body on stdout, HTTP code on the last line
  curl -s -X "$1" -w '\n%{http_code}' -H "Authorization: Bearer $key" "$base$2"
}

resp=$(api GET /projects/)
code=${resp##*$'\n'}
if [ "$code" != 200 ]; then
  echo "key rejected (HTTP $code on /projects/), nothing written" >&2
  exit 1
fi
slug=$(printf '%s' "${resp%$'\n'*}" | python3 -c 'import json,sys; print(json.load(sys.stdin)["results"][0]["slug"])')

resp=$(api DELETE "/projects/$slug/snapshots/0/")
code=${resp##*$'\n'}
if [ "$code" != 403 ] || ! grep -q read_only_key <<<"${resp%$'\n'*}"; then
  echo "key is NOT read-only (HTTP $code on a test DELETE), nothing written." >&2
  echo "Create a key with \"Read-only\" ticked, and revoke this one if you made it for Glance." >&2
  exit 1
fi

resp=$(api GET "/projects/$slug/servers/")
if ! printf '%s' "${resp%$'\n'*}" | python3 -c 'import json,sys; sys.exit(not any(s["hostname"]=="oslo" for s in json.load(sys.stdin)["results"]))'; then
  echo "key works but does not see the server \"oslo\", nothing written" >&2
  exit 1
fi

# Python on oslo reads the key from stdin and rewrites .env, so the key never appears in argv or output.
save='cd ~/containers/glance && python3 -c "
import sys; from pathlib import Path
key = sys.stdin.read().strip(); e = Path(\".env\")
lines = [l for l in e.read_text().splitlines() if not l.startswith(\"HOSTHATCH_API_KEY=\")]
e.write_text(\"\\n\".join(lines + [\"HOSTHATCH_API_KEY=\" + key]) + \"\\n\")"'
if [ "$(uname -n)" = oslo ]; then
  printf '%s\n' "$key" | bash -c "$save"
else
  printf '%s\n' "$key" | ssh oslo "$save"
fi
echo "saved HOSTHATCH_API_KEY to oslo:~/containers/glance/.env (valid, read-only, sees oslo)"
