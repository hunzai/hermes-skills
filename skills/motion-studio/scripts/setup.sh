#!/usr/bin/env bash
# motion-studio — idempotent setup: tool check, the Remotion engine (pinned in engine/remotion/package.json) with
# its own headless Chrome, and — only with --with-voice — a private venv with the ElevenLabs SDK for narrated films.
# Silent films need no Python packages and no key. Everything installs under ${HERMES_HOME:-~/.hermes}, never
# inside the skill folder.
# usage: setup.sh [--with-voice]
set -euo pipefail
with_voice=0
for arg in "$@"; do
  case "$arg" in
    --with-voice) with_voice=1 ;;
    *) echo "unknown option: $arg (usage: setup.sh [--with-voice])"; exit 2 ;;
  esac
done
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/.." && pwd)"
home="${HERMES_HOME:-$HOME/.hermes}"
venv="$home/venvs/motion-studio"
app="$home/motion-studio/remotion"
ok=1
for t in python3 node npm ffmpeg ffprobe; do
  if command -v "$t" >/dev/null 2>&1; then echo "$t: ok"; else echo "$t: MISSING"; ok=0; fi
done
for f in anton-latin-400-normal archivo-latin-400-normal archivo-latin-700-normal; do
  if [ -f "$root/engine/assets/fonts/$f.woff2" ]; then echo "font $f: ok"; else echo "font $f: MISSING"; ok=0; fi
done
[ "$ok" = 1 ] || { echo "setup incomplete: install the missing tools, then re-run"; exit 1; }
if [ "$with_voice" = 1 ]; then
  [ -x "$venv/bin/python" ] || python3 -m venv "$venv"
  "$venv/bin/pip" install --quiet --upgrade -r "$here/requirements.txt"
  echo "voice (ElevenLabs SDK): ok ($venv)"
else
  echo "voice: not installed (silent films only; add it with: setup.sh --with-voice)"
fi
mkdir -p "$app"
if ! cmp -s "$root/engine/remotion/package.json" "$app/package.json" || [ ! -x "$app/node_modules/.bin/remotion" ]; then
  echo "installing the Remotion engine into $app (first run: a few minutes) ..."
  cp "$root/engine/remotion/package.json" "$app/package.json"
  (cd "$app" && npm install --no-audit --no-fund >"$app/install.log" 2>&1) || { echo "remotion install failed: see $app/install.log"; exit 1; }
fi
echo "remotion: ok ($(cd "$app" && node -e "console.log(require('./node_modules/remotion/package.json').version)"))"
(cd "$app" && ./node_modules/.bin/remotion browser ensure >"$app/browser.log" 2>&1) || { echo "headless browser download failed: see $app/browser.log"; exit 1; }
echo "browser: ok"
echo "motion-studio ready: $here/motion"
