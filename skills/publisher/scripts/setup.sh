#!/usr/bin/env bash
# Idempotent: a private venv for the publisher skill, outside the skill folder so the
# installed skill stays byte-identical to the published one.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
venv="${HERMES_HOME:-$HOME/.hermes}/venvs/publisher"
[[ -x "$venv/bin/python" ]] || python3 -m venv "$venv"
"$venv/bin/pip" install --quiet --upgrade -r "$here/requirements.txt"
command -v pandoc >/dev/null || { echo "[publisher] pandoc is not on PATH: install it first" >&2; exit 1; }
command -v tectonic >/dev/null || { echo "[publisher] tectonic is not on PATH: install it first (https://tectonic-typesetting.github.io)" >&2; exit 1; }
echo "[publisher] ready: $venv/bin/python"
