# `jup spot` — flags and output

## Read-only

```bash
jup spot portfolio -f json                    # totalValue + tokens[] (symbol, amount, value, price, priceChange)
jup spot portfolio --address <pubkey> -f json # any wallet, no key needed
jup spot tokens --search SOL --limit 5 -f json
jup spot quote --from SOL --to USDC --amount 1 -f json
```

Quote fields: `inputToken`, `outputToken`, `inAmount`, `outAmount`, `inUsdValue`, `outUsdValue`,
`priceImpact` (signed percent: −0.09 = 0.09 %). Show rate, output amount and impact before proposing a swap.

## Swap

```bash
jup spot swap --from SOL --to USDC --amount 1 -f json                 # auto slippage (Jupiter RTSE)
jup spot swap --from USDC --to SOL --amount 100 -f json
jup spot swap --from SOL --to USDC --amount 1 --slippage 200 -f json  # 200 bps = 2 %
jup spot swap --from SOL --to USDC --amount 1 --dry-run -f json       # simulate, catches low balance
```

- `--amount` is human-readable (1 = 1 SOL). `--raw-amount` only for on-chain integer units.
- `--from` resolves against tokens in the wallet; `--to` via Jupiter's global token search.
- Leave `--slippage` unset unless the user asks; RTSE picks a value.

## Reclaim rent

```bash
jup spot reclaim -f json                 # every empty token account (~0.00204 SOL each)
jup spot reclaim --token USDC -f json
jup spot reclaim --dry-run -f json
```

`reclaim` is a write: it goes through the confirmation gate (G4) like a swap.
