#!/usr/bin/env bash
# Idempotent: a private venv for the illustrator skill, outside the skill folder so the
# installed skill stays byte-identical to the published one.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
venv="${HERMES_HOME:-$HOME/.hermes}/venvs/illustrator"
[[ -x "$venv/bin/python" ]] || python3 -m venv "$venv"
"$venv/bin/pip" install --quiet --upgrade -r "$here/requirements.txt"
echo "[illustrator] ready: $venv/bin/python"
command -v pdftotext >/dev/null || echo "[illustrator] note: pdftotext (poppler-utils) missing: PDF documents will fail until installed" >&2
