# jupiter-trading — migration parity

Sources (Claude Code plugin `jupiter` 2.0.0): skills `perp`, `swap`, agent `jupiter-trader`,
`scripts/setup.sh`, `hooks/hooks.json`.

## Gates

`hskill lint` fails if any gate in `SKILL.md` has no row here.

| Gate | Source rule | Where it lives now | Enforced by |
|---|---|---|---|
| G0 | (new) | `check_order.py` refuses unreadable input | script |
| G1 | perp/swap "Pre-flight", agent "stop and ask the user to run setup.sh" | `scripts/preflight.sh` | script |
| G2 | "Never invent pubkeys… never copy from earlier turns" | `check_order.py set/close`: pubkey must be in a positions JSON < 5 min old | script |
| G3 | "Dry-run first when unfamiliar"; agent "run --dry-run first and check leverage" | Procedure 4–5; dry-run is now always required for `open` | instruction + script (`open --dry-run` is a required arg) |
| G4 | Confirmation block, only yes/y | Procedure 6 | instruction |
| G5 | Leverage > 10 needs second confirmation (effective leverage from dry-run) | `gates.leverage_cap` → NEEDS_ACK | script |
| G6 | $10 minimum collateral, never bump silently | `gates.min_collateral` | script |
| G7 | priceImpact > 1 % → second warning | `gates.price_impact` (now uses the absolute value) | script |
| G8 | TP/SL side check vs entry | `gates.trigger_placement` (+ new: SL beyond liquidation) | script |
| G9 | Surface errors verbatim, never silently retry | Gates + `gates.dry_run_error` | instruction + script |
| G10 | Swap: portfolio first, quote first | Procedure 2, 4 | instruction |
| G11 | Standard portfolio report after every trade | `scripts/report.py` | script |
| G12 | `set --tp --sl` returns two signatures, show both | Procedure 8 | instruction |
| G13 | `--leverage` xor `--size`; no `--tp/--sl` with `--limit` | `gates.flag_exclusivity` | script |

## Behaviour changes (all fixes, found while migrating)

- **Unrealized PnL was overstated by the leverage factor.** The old report said
  Σ pnlPct/100 × sizeUsd. Live data shows `pnlPct` is relative to collateral (history row:
  pnlUsd −5.44 on size 49.82 = −54.6 % only against ~$10 collateral). Now pnlPct/100 × size/leverage.
- **Price-impact gate never fired on real quotes.** `priceImpact` comes back negative (−0.089), so
  `> 1.0` was always false. Now `abs(priceImpact) > 1.0`.
- **Old `.env.example` listed `RPC_URL` as required.** `jup` needs no RPC; dropped.
- Positions JSON now has a freshness limit (5 min) instead of "fresh" being a judgement call.

## Not carried over

- `hooks.json` ran `setup.sh` when the `jupiter-trader` sub-agent started. Hermes has no
  sub-agent-start hook for skills; Procedure step 1 runs `preflight.sh` and, if needed, `setup.sh`.
- Agent frontmatter (`model: sonnet`, `color`) has no Hermes equivalent; the skill is the agent.
