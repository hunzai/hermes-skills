# `jup perps` — flags and output

Pinned CLI: `@jup-ag/cli` 0.10.0 (see `scripts/setup.sh`). Add `-f json` to every call.

## Read-only

```bash
jup perps positions -f json                 # positions + limitOrders[] + each position's tpsl[]
jup perps history --limit 10 -f json
jup perps history --asset SOL --side long --after 2026-01-01 -f json
jup perps history --action Decrease -f json # closes / reductions only
jup perps markets -f json                   # price, 24h change, high/low, volume per asset
```

`positions[]` fields: `positionPubkey`, `asset`, `side`, `leverage`, `sizeUsd`, `entryPriceUsd`,
`markPriceUsd`, `pnlPct` (on collateral), `liquidationPriceUsd`, `tpsl[]`. Top level: `limitOrders[]`.

`history.trades[]` fields: `time` (ISO), `asset`, `side`, `action` (`Increase`, `Decrease`, liquidation),
`sizeUsd`, `priceUsd`, `pnlUsd` (null on Increase), `pnlPct`, `feeUsd`, `signature`.

`markets[]` fields: `asset`, `priceUsd`, `changePct24h`, `highUsd24h`, `lowUsd24h`, `volumeUsd24h`.

## Open

```bash
jup perps open --asset SOL --side long --amount 10 --input USDC --leverage 2          # market, leverage-sized
jup perps open --asset SOL --side long --amount 10 --input USDC --size 50             # market, USD size (leverage derived)
jup perps open --asset SOL --side long --amount 0.15 --leverage 5                     # SOL collateral (default input)
jup perps open --asset ETH --side long --amount 10 --input USDC --leverage 3 --tp 4000 --sl 3000
jup perps open --asset SOL --side long --amount 10 --input USDC --leverage 2 --limit 80   # fires when SOL trades AT 80
```

- `--asset` SOL | BTC | ETH. `--side` long | short | buy | sell. `--input` SOL (default) | BTC | ETH | USDC.
- `--leverage` and `--size` are mutually exclusive. `--tp`/`--sl` cannot be combined with `--limit`.
- `--slippage` in basis points, default 200 (2 %). Minimum collateral $10.
- A limit below the mark is a buy-the-dip, above the mark a breakout; both directions work.

## Change triggers

```bash
jup perps set --position <positionPubkey> --tp 100 --sl 70   # two transactions: updates[] has tp and sl
jup perps set --position <positionPubkey> --tp 100           # TP only, SL unchanged
jup perps set --order <orderPubkey> --limit 64000            # move a pending limit
```

Response: `{ "action": "set-tpsl", "updates": [{"type": "tp", "signature": ...}, {"type": "sl", "signature": ...}] }`.

## Close and cancel

```bash
jup perps close --position <positionPubkey>                  # full close, collateral token back
jup perps close --position <positionPubkey> --receive USDC   # receive USDC (or the market's asset)
jup perps close --position <positionPubkey> --size 5         # partial close, USD
jup perps close --position all                               # every position
jup perps close --order <orderPubkey>                        # cancel a limit order
jup perps close --tpsl <tpslPubkey>                          # cancel a TP/SL trigger
```

Every write accepts `--dry-run`: it simulates (entry, fees, liquidation price, effective leverage) and never signs.
