#!/usr/bin/env bash
# G1 pre-flight: `jup` is installed and a signing key is active. Exit 1 with the
# fix on stderr otherwise. Read-only; safe to run before every command.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"

if ! command -v jup >/dev/null 2>&1; then
  echo "G1 STOP: jup is not installed. Run: bash $here/setup.sh" >&2
  exit 1
fi
if ! jup keys list -f json 2>/dev/null | grep -q '"active": true'; then
  echo "G1 STOP: no active key in the jup keystore. Set WALLET_PATH, then run: bash $here/setup.sh" >&2
  exit 1
fi
echo "G1 ok: $(jup --version 2>/dev/null | head -n1), active key present"
