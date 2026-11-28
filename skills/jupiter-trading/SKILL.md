---
name: jupiter-trading
description: >
  Trade on Solana through Jupiter's official CLI (`jup`): leveraged perpetuals
  on SOL/BTC/ETH (open, close, partial close, take-profit / stop-loss, limit
  orders, PnL history) and spot swaps (portfolio, quote, swap, rent reclaim).
  Every state change passes a scripted gate check, a dry-run and an explicit
  user "yes"; every trade ends with a standard account snapshot. Use when asked
  to go long or short, open or close a position, set TP/SL, place a limit
  order, swap or buy/sell a token, check positions, PnL or the wallet.
version: 1.0.0
author: hunzai
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [Trading, Solana, Jupiter, Perpetuals, DeFi]
    related_skills: []
    requires_toolsets: [terminal]
  house:
    risk: funds
    gates: [G0, G1, G2, G3, G4, G5, G6, G7, G8, G9, G10, G11, G12, G13]
    migrated_from: [jupiter/perp, jupiter/swap, jupiter/jupiter-trader]
required_environment_variables:
  - name: WALLET_PATH
    prompt: "Absolute path to your Solana keypair JSON"
    help: "Create one with `solana-keygen new -o wallet.json`. Only read once by setup.sh, which registers it with jup."
    required_for: "signing trades (first run of setup.sh)"
  - name: JUPITER_API_KEY
    prompt: "Jupiter API key (optional, press enter to skip)"
    help: "Optional, for higher rate limits: https://portal.jup.ag. Apply with `jup config set --api-key $JUPITER_API_KEY`."
    required_for: "higher rate limits (optional)"
---

# Jupiter trading (perps + spot)

A disciplined trading procedure around Jupiter's CLI `jup` (`@jup-ag/cli`, pinned
by `setup.sh`). The wallet signs locally; Jupiter's hosted API builds, co-signs
triggers and broadcasts. No Solana RPC is needed. The user's capital comes first:
reads are free, every write goes through the gates below.

## When to Use

- Perps: "open a 2x long with $50", "short BTC 5x, TP 55k, SL 62k", "limit-buy SOL at 80",
  "move my stop to 70", "close half", "close everything", "how's my position", "PnL of my last 10 trades".
- Spot: "swap 1 SOL to USDC", "buy SOL with 100 USDC", "what's in my wallet", "reclaim rent".
- Not for market research or entry ideas: this skill executes what the user decided.

## Quick Reference

```bash
J=${HERMES_SKILL_DIR}/scripts
bash $J/preflight.sh                                   # G1
jup perps markets -f json > /tmp/jt-markets.json       # prices
jup perps positions -f json > /tmp/jt-positions.json   # positions, limit orders, TP/SL, pubkeys
jup perps history --limit 10 -f json > /tmp/jt-history.json
jup spot portfolio -f json > /tmp/jt-portfolio.json
python3 $J/check_order.py --help                       # gate check: open | set | close | swap
python3 $J/report.py --portfolio /tmp/jt-portfolio.json --positions /tmp/jt-positions.json --history /tmp/jt-history.json
```

Full flag lists: `references/perps.md` and `references/spot.md`. Report layout: `references/report.md`.
Always add `-f json` and `2>/dev/null` (jup prints a Node warning on stderr).

## Procedure

1. **Pre-flight** — `bash ${HERMES_SKILL_DIR}/scripts/preflight.sh`. If it fails and
   `WALLET_PATH` is set, run `bash ${HERMES_SKILL_DIR}/scripts/setup.sh` once, then retry.
2. **Read state** — save markets, positions (and for spot: portfolio) to files as in Quick Reference.
   Read-only commands, `--dry-run` runs and quotes need no confirmation.
3. **Build the command** from the user's words and the flag rules in the references.
4. **Preview** — perps `open|set|close`: run the exact command with `--dry-run -f json` and save it.
   Spot `swap`: run `jup spot quote` (and the swap with `--dry-run`) and save both.
5. **Gate check** — run `check_order.py` with those files:
   ```bash
   python3 $J/check_order.py open --markets /tmp/jt-markets.json --dry-run /tmp/jt-dry.json \
     --asset SOL --side long --amount 20 --input USDC --leverage 3 --tp 80 --sl 60
   python3 $J/check_order.py set   --positions /tmp/jt-positions.json --position <pubkey> --tp 80 --sl 60
   python3 $J/check_order.py close --positions /tmp/jt-positions.json --position <pubkey|all>
   python3 $J/check_order.py swap  --quote /tmp/jt-quote.json --dry-run /tmp/jt-dry.json
   ```
   Exit 0 = PASS → step 6. Exit 2 = BLOCK → tell the user each `block` message and stop.
   Exit 3 = NEEDS_ACK → show the `ack` message, get a second explicit yes, re-run with the `--ack-*` flag it names.
6. **Confirm** (G4) — show this block and wait:
   ```
   About to execute:
     Action:          open | set | close | swap | reclaim
     Asset / Side:    ...
     Size / Amount:   ...            (swap: <amount> <from> -> ~<out> <to>, impact <x>%)
     TP / SL / Limit: ...
     From dry-run:    entry, fees, liquidation price, effective leverage
   Confirm? (yes/no)
   ```
   Only `yes` or `y` proceeds. Anything else aborts and asks what to change.
7. **Execute once** — the same command without `--dry-run`. On error: G9.
8. **Report** — the transaction signature(s) with one line on what happened, a blank line, then
   the snapshot from `report.py` (re-fetch portfolio, positions, history first). `set` with both
   `--tp` and `--sl` returns two transactions in `updates[]`: show both signatures.

A status question ("show my positions", "how's my account") is steps 1, 2 and the snapshot only.

## Gates

Every gate is a hard stop. Name the gate when you stop at it.

- **G0 readable inputs** — `check_order.py` could not read a file it needs → re-fetch with `-f json`; never type values in by hand.
- **G1 pre-flight** — no `jup` or no active key → stop and give the setup command. Never continue.
- **G2 fresh pubkeys** — every position/order/TP-SL pubkey comes from a positions JSON fetched in the last 5 minutes. Never invent one or reuse one from earlier in the chat.
- **G3 preview first** — every `open`, `set`, `close` and `swap` is dry-run (swap: quoted) and gate-checked before the user is asked.
- **G4 explicit confirmation** — the confirmation block above, then only `yes`/`y` executes.
- **G5 leverage cap** — effective leverage above 10x (explicit `--leverage`, or implied by `--size`, read from the dry-run) needs a second explicit yes about liquidation risk.
- **G6 minimum collateral** — new positions under $10 are refused by Jupiter; ask the user to change the amount, never raise it yourself.
- **G7 price impact** — a swap with |priceImpact| above 1 % (the field is already in percent) needs a warning and a second yes.
- **G8 TP/SL placement** — long: SL < reference < TP; short: TP < reference < SL (reference = entry for existing positions, mark or limit price for new ones). A stop beyond the liquidation price needs a second yes.
- **G9 no silent retry** — a non-zero exit or an `"error"` in the JSON is shown verbatim with a likely fix (fees in SOL, slippage, key, rate limit). Never retry an on-chain action on your own.
- **G10 portfolio and quote before a swap** — the user sees current holdings and the quote (rate, output, impact) before confirming.
- **G11 report after every trade** — the snapshot from `report.py`, numbers exactly as the CLI returned them.
- **G12 all signatures** — every signature a write returns is shown (TP and SL are two).
- **G13 compatible flags** — `--leverage` xor `--size`; `--tp/--sl` never with `--limit` (place the limit, then `set` after it fills).

## Pitfalls

- Use at your own responsibility (MIT, no warranty, not financial advice): this skill signs real transactions. See `DISCLAIMER.md` in the repository.
- `pnlPct` on positions and history is relative to collateral, not position size. Unrealized USD = pnlPct/100 × size/leverage (`report.py` does this).
- `priceImpact` is a signed percent (−0.09 means 0.09 %). Compare its absolute value.
- `--input` defaults to SOL. With SOL as collateral, $10 minimum is checked at the current SOL price.
- Trigger orders (limit, TP, SL) wait at Jupiter's keeper. A signature returned for a trigger means it is placed, not filled.
- A `429` means rate limited: stop and suggest `JUPITER_API_KEY`.
- `close --position all` closes every position: name each one in the confirmation block.

## Verification

- After a write, re-fetch `jup perps positions` (or `jup spot portfolio`) and check the change is there:
  new position with the expected side, size and triggers; closed position gone; swap balances moved.
- Say plainly if the state does not match what was confirmed, and show both.
