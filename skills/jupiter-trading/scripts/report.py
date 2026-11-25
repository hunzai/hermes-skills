#!/usr/bin/env python3
"""Render the standard account snapshot from three `jup -f json` outputs.

  report.py --portfolio port.json --positions pos.json --history hist.json

Numbers from the CLI are printed as given; only sums, distances and the
derived collateral are computed. Fields the CLI did not return print as `?`
and are listed on stderr, so a missing field is visible, never guessed.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_order import read_json  # noqa: E402

MISSING: set[str] = set()


def pick(d: dict, *keys):
    for k in keys:
        if d.get(k) is not None:
            return d[k]
    MISSING.add("/".join(keys))
    return None


def short(key) -> str:
    return f"{key[:8]}…{key[-4:]}" if key and len(key) > 12 else str(key or "?")


def usd(x) -> str:
    return "?" if x is None else (f"−${abs(x):.2f}" if x < 0 else f"${x:.2f}")


def pct(x, signed=True) -> str:
    return "?" if x is None else (f"{x:+.1f}%".replace("-", "−") if signed else f"{x:.1f}%")


def dist(trigger, mark) -> str:
    return "?" if trigger is None or not mark else pct((float(trigger) - mark) / mark * 100)


def when(iso) -> str:
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%Y-%m-%d %H:%M") if iso else "?"


def table(header: str, rows: list[str]) -> list[str]:
    cols = header.count("|") - 1
    return [header, "|" + "---|" * cols] + (rows or ["| _no entries_ " + "| " * (cols - 1) + "|"])


def wallet(port) -> list[str]:
    rows = [f"| {t['symbol']} | {t['amount']} | {usd(t.get('value'))} | {pct(t.get('priceChange'))} |"
            for t in port.get("tokens", [])]
    rows.append(f"| **Total** | | **{usd(port.get('totalValue'))}** | |")
    return ["### Wallet"] + table("| Asset | Amount | USD Value | 24h |", rows)


def positions(pos) -> tuple[list[str], float]:
    rows, unreal, marks = [], 0.0, {}
    for p in pos.get("positions", []):
        coll = p["sizeUsd"] / p["leverage"] if p.get("leverage") else None
        marks[p["positionPubkey"]] = p.get("markPriceUsd")
        if coll is not None and p.get("pnlPct") is not None:
            unreal += p["pnlPct"] / 100 * coll  # pnlPct is relative to collateral, not size
        rows.append(f"| {p['side']} | {p['asset']} | ${p['sizeUsd']} | {usd(coll)} | ${p['entryPriceUsd']} | "
                    f"${p['markPriceUsd']} | {p['leverage']}x | {pct(p.get('pnlPct'))} | ${p['liquidationPriceUsd']} |")
    out = [f"### Open Positions ({len(rows)})"] + table(
        "| Side | Asset | Size | Collateral | Entry | Mark | Lev | PnL% | Liq |", rows)
    orders = [f"| {short(pick(o, 'orderPubkey', 'pubkey'))} | {o.get('side', '?')} | {o.get('asset', '?')} | "
              f"{usd(pick(o, 'sizeUsd'))} | {usd(pick(o, 'triggerPriceUsd', 'limitPriceUsd', 'priceUsd'))} | "
              f"{dist(pick(o, 'triggerPriceUsd', 'limitPriceUsd', 'priceUsd'), mark_for(pos, o))} |"
              for o in pos.get("limitOrders", []) or []]
    out += ["", f"### Pending Limit Orders ({len(orders)})"] + table(
        "| Order | Side | Asset | Size | Trigger | Distance to mark |", orders)
    tpsl = [f"| {short(p['positionPubkey'])} | {pick(t, 'type', 'kind')} | "
            f"{usd(pick(t, 'triggerPriceUsd', 'priceUsd'))} | {dist(pick(t, 'triggerPriceUsd', 'priceUsd'), marks[p['positionPubkey']])} |"
            for p in pos.get("positions", []) for t in p.get("tpsl", []) or []]
    out += ["", f"### Active TP/SL ({len(tpsl)})"] + table("| Position | Type | Trigger | Distance |", tpsl)
    return out, unreal


def mark_for(pos, order) -> float | None:
    return next((p["markPriceUsd"] for p in pos.get("positions", []) if p["asset"] == order.get("asset")), None)


def history(hist, unreal) -> list[str]:
    trades = hist.get("trades", [])
    rows = [f"| {when(t.get('time'))} | {t['asset']} | {t['side']} | {t['action']} | ${t['sizeUsd']} | "
            f"${t['priceUsd']} | {'—' if t.get('pnlUsd') is None else usd(t['pnlUsd'])} | ${t['feeUsd']} |" for t in trades]
    closes = [t for t in trades if t.get("pnlUsd") is not None]
    wins = [t for t in closes if t["pnlUsd"] > 0 and not str(t["action"]).startswith("Liquid")]
    realized = sum(t["pnlUsd"] for t in closes)
    fees = sum(t.get("feeUsd") or 0 for t in trades)
    rate = f"{len(wins)}/{len(closes)} = {len(wins) / len(closes) * 100:.0f}%" if closes else "0/0 = n/a"
    return ([f"### Recent Closed Trades (last {len(trades)})"] + table(
        "| Time (UTC) | Asset | Side | Action | Size | Price | Realized PnL | Fee |", rows) + [
        "", f"### Aggregate (last {len(trades)} trades)",
        f"- **Realized PnL**: {usd(realized)}", f"- **Fees paid**: {usd(fees)}",
        f"- **Net realized**: {usd(realized - fees)}",
        f"- **Unrealized PnL on open positions**: {usd(unreal)}",
        f"- **Combined PnL**: {usd(realized - fees + unreal)}", f"- **Win rate**: {rate}"])


def render(port, pos, hist, now: datetime) -> str:
    pos_lines, unreal = positions(pos)
    lines = [f"## Account Snapshot — {now:%Y-%m-%d %H:%M} UTC", ""] + wallet(port) + [""] + pos_lines
    return "\n".join(lines + [""] + history(hist, unreal)) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("--portfolio", "--positions", "--history"):
        ap.add_argument(f, required=True)
    ap.add_argument("--now", help="ISO time for the header (default: now, UTC)")
    a = ap.parse_args(argv)
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
    sys.stdout.write(render(read_json(a.portfolio), read_json(a.positions), read_json(a.history), now))
    if MISSING:
        print(f"warning: jup did not return {sorted(MISSING)}; shown as ?", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
