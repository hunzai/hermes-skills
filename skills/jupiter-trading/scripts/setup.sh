#!/usr/bin/env bash
# Idempotent setup for the jupiter-trading skill.
#
# This skill wraps Jupiter's official CLI (`jup`) — we don't ship our own
# vendor binary anymore. setup.sh ensures three things are true:
#   1. The pinned version of `@jup-ag/cli` is installed globally
#   2. The user's WALLET_PATH is registered as the active key in `jup`'s keystore
#   3. `jup` is configured to emit JSON (so skill examples can be parsed)
#
# Re-running this script is safe and fast — every step short-circuits when
# already done.

set -euo pipefail

JUP_VERSION="0.10.0"
KEY_NAME="default"

log() { echo "[jupiter-trading] $*"; }
err() { echo "[jupiter-trading][error] $*" >&2; }

# --- 1. Ensure `jup` CLI is installed at the pinned version ----------------

ensure_jup_installed() {
  if command -v jup >/dev/null 2>&1; then
    local installed
    installed="$(jup --version 2>/dev/null | head -n1 | tr -d '[:space:]' || true)"
    if [[ "$installed" == *"$JUP_VERSION"* ]]; then
      log "jup CLI v$JUP_VERSION already installed."
      return 0
    fi
    log "jup CLI present (got '$installed') but skill pins to v$JUP_VERSION; reinstalling..."
  else
    log "Installing @jup-ag/cli@$JUP_VERSION via npm..."
  fi

  if ! command -v npm >/dev/null 2>&1; then
    err "npm not found. Install Node.js + npm first, then re-run setup."
    exit 1
  fi

  npm i -g "@jup-ag/cli@${JUP_VERSION}" >/dev/null
  ensure_jup_on_path
  log "jup CLI v$JUP_VERSION installed."
}

# Some Node distributions (notably pnpm-managed Node) install global binaries
# to a directory that's not on the user's PATH. Symlink jup into ~/.local/bin
# (a conventional location that's on PATH for most setups) so subsequent steps
# in this script and any user shell can invoke `jup` directly.
ensure_jup_on_path() {
  if command -v jup >/dev/null 2>&1; then
    return 0
  fi

  local npm_prefix npm_bin
  npm_prefix="$(npm config get prefix 2>/dev/null || true)"
  npm_bin="${npm_prefix}/bin/jup"
  if [[ ! -x "$npm_bin" ]]; then
    err "jup binary not found at expected location: $npm_bin"
    exit 1
  fi

  local link_target="${HOME}/.local/bin/jup"
  mkdir -p "$(dirname "$link_target")"
  ln -sf "$npm_bin" "$link_target"
  log "Linked $npm_bin -> $link_target"

  # Validate by absolute path; the rest of the script can use \`jup\` because
  # ~/.local/bin is conventional. If still not on PATH, surface clearly.
  if ! command -v jup >/dev/null 2>&1; then
    if [[ ":$PATH:" != *":${HOME}/.local/bin:"* ]]; then
      err "Symlinked jup to $link_target but ~/.local/bin is not on \$PATH."
      err "Add this to your shell rc: export PATH=\"\$HOME/.local/bin:\$PATH\""
      exit 1
    fi
  fi
}

# --- 2. Register WALLET_PATH as the active key (if not already) -------------

ensure_key_registered() {
  # Use `jup keys list --output json` (we set JSON output earlier in this run,
  # but it may not be set on a fresh install — ask explicitly).
  if jup config set --output json >/dev/null 2>&1 && \
     jup keys list 2>/dev/null | grep -q "\"$KEY_NAME\""; then
    log "Key '$KEY_NAME' already registered in jup keystore."
    return 0
  fi

  if [[ -z "${WALLET_PATH:-}" ]]; then
    log "WALLET_PATH not set — skipping key registration."
    log "Once WALLET_PATH is set, re-run setup.sh (or: jup keys add $KEY_NAME --file <path>)."
    return 0
  fi
  if [[ ! -f "$WALLET_PATH" ]]; then
    err "WALLET_PATH=$WALLET_PATH does not exist."
    exit 1
  fi

  # jup keys add --file expects the standard solana-keygen format (a raw
  # 64-byte JSON array). Some wallets are stored in the object form
  # { publicKey, secretKey: [...] }; normalize to the raw array via a temp
  # file before handing off to jup.
  local tmp
  tmp="$(mktemp 2>/dev/null || mktemp -t jup-key)"
  # shellcheck disable=SC2064
  trap "rm -f '$tmp'" EXIT

  node -e '
    const fs = require("fs");
    const raw = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
    const arr = Array.isArray(raw) ? raw
              : Array.isArray(raw.secretKey) ? raw.secretKey
              : null;
    if (!arr || arr.length !== 64) {
      console.error("Wallet must be a raw 64-byte array or { secretKey: [...64 bytes] }");
      process.exit(1);
    }
    fs.writeFileSync(process.argv[2], JSON.stringify(arr));
  ' "$WALLET_PATH" "$tmp"

  log "Registering key '$KEY_NAME' from WALLET_PATH..."
  jup keys add "$KEY_NAME" --file "$tmp" >/dev/null
  jup keys use "$KEY_NAME" >/dev/null
  log "Key '$KEY_NAME' is active."
}

# --- 3. Default to JSON output so SKILL examples can rely on it -------------

ensure_json_output() {
  jup config set --output json >/dev/null 2>&1 || true
}

ensure_jup_installed
ensure_key_registered
ensure_json_output

log "Setup complete."
