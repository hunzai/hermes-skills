# Standard account snapshot

`scripts/report.py` renders it; do not hand-write the tables. It is shown after
every write (G11) and whenever the user asks for status.

Sections, always all present (an empty one shows `(0)` and `_no entries_`):

1. `## Account Snapshot — YYYY-MM-DD HH:MM UTC`
2. Wallet — asset, amount, USD value, 24h change, total.
3. Open Positions — side, asset, size, collateral (size / leverage), entry, mark, leverage, PnL %, liquidation.
4. Pending Limit Orders — pubkey (first 8…last 4), side, asset, size, trigger, distance to mark.
5. Active TP/SL — position, type, trigger, distance to mark.
6. Recent Closed Trades — time (UTC, no seconds), asset, side, action, size, price, realized PnL (— on Increase rows), fee.
7. Aggregate — realized PnL (sum of non-null `pnlUsd`), fees (sum of `feeUsd`), net realized
   (realized − fees), unrealized (Σ pnlPct/100 × size/leverage), combined, win rate
   (closes with `pnlUsd` > 0 / all closes; a liquidation is never a win).

Rules:

- Distance = (trigger − mark) / mark × 100, one decimal, signed.
- Negative money is written `−$1.21`, zero `$0.00`.
- Values the CLI returned are printed as returned. If a field is missing the cell shows `?`
  and the script names the field on stderr: mention it to the user, do not fill it in.
- Add one line of commentary only when something is material: a liquidation price within 5 % of
  mark, or a trigger on the wrong side of entry.
