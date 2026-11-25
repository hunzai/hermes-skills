#!/usr/bin/env python3
"""Gate check for a Jupiter order BEFORE it is shown to the user for confirmation.

Prints one JSON verdict and exits 0 = PASS, 2 = BLOCK, 3 = NEEDS_ACK.
Inputs are files written from `jup ... -f json` in this session (never typed in).

  open  --markets M.json --dry-run D.json --asset SOL --side long --amount 20 --input USDC
        (--leverage N | --size USD) [--tp P] [--sl P] [--limit P] [--ack-high-leverage]
  set   --positions P.json --position <pubkey> [--tp P] [--sl P] [--ack-sl-past-liq]
  close --positions P.json (--position <pubkey|all> | --order <pubkey> | --tpsl <pubkey>)
  swap  --quote Q.json [--dry-run D.json] [--ack-impact]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gates as G  # noqa: E402


def read_json(path: str | None) -> dict | None:
    if not path:
        return None
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    # tolerate node warning lines printed before the JSON document
    start = next(i for i, line in enumerate(lines) if line.lstrip()[:1] in ("{", "["))
    return json.loads("\n".join(lines[start:]))


def age_s(path: str) -> float:
    return time.time() - os.path.getmtime(path)


def check_open(a) -> list[G.Check]:
    markets = {m["asset"]: float(m["priceUsd"]) for m in read_json(a.markets)}
    dry = read_json(a.dry_run)
    out = G.dry_run_error(dry) + G.flag_exclusivity(a.leverage, a.size, a.tp, a.sl, a.limit)
    coll = G.collateral(a.amount, a.input, markets)
    out.append(G.min_collateral(coll))
    effective = (dry or {}).get("leverage")
    if effective is None:
        if a.leverage is None and a.size is None:
            return out + [G.block("G5", "cannot work out effective leverage")]
        effective = a.leverage if a.leverage is not None else a.size / coll
    out.append(G.leverage_cap(float(effective), a.ack_high_leverage))
    ref = a.limit if a.limit is not None else markets[a.asset.upper()]
    liq = (dry or {}).get("liquidationPriceUsd")
    out += G.trigger_placement(a.side, ref, a.tp, a.sl, liq, a.ack_sl_past_liq)
    return out


def check_set(a) -> list[G.Check]:
    out = [G.fresh(age_s(a.positions))]
    pos = G.find_target(read_json(a.positions), "position", a.position)
    if pos is None:
        return out + [G.block("G2", f"position {a.position} is not in the fresh positions JSON; never invent a pubkey")]
    return out + G.trigger_placement(pos["side"], float(pos["entryPriceUsd"]), a.tp, a.sl,
                                     pos.get("liquidationPriceUsd"), a.ack_sl_past_liq)


def check_close(a) -> list[G.Check]:
    out = [G.fresh(age_s(a.positions))]
    kind, key = next((k, v) for k, v in (("position", a.position), ("order", a.order), ("tpsl", a.tpsl)) if v)
    if kind == "position" and key == "all":
        return out + [G.ok("G2", "close all")]
    if G.find_target(read_json(a.positions), kind, key) is None:
        out.append(G.block("G2", f"{kind} {key} is not in the fresh positions JSON; never invent a pubkey"))
    return out


def check_swap(a) -> list[G.Check]:
    return G.dry_run_error(read_json(a.dry_run)) + [G.price_impact(read_json(a.quote), a.ack_impact)]


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="action", required=True)
    o = sub.add_parser("open")
    o.add_argument("--markets", required=True)
    o.add_argument("--dry-run", required=True)
    o.add_argument("--asset", required=True, choices=["SOL", "BTC", "ETH"], type=str.upper)
    o.add_argument("--side", required=True, choices=["long", "short", "buy", "sell"])
    o.add_argument("--amount", required=True, type=float)
    o.add_argument("--input", default="SOL")
    for f in ("--leverage", "--size", "--tp", "--sl", "--limit"):
        o.add_argument(f, type=float)
    o.add_argument("--ack-high-leverage", action="store_true")
    o.add_argument("--ack-sl-past-liq", action="store_true")
    s = sub.add_parser("set")
    s.add_argument("--positions", required=True)
    s.add_argument("--position", required=True)
    s.add_argument("--tp", type=float)
    s.add_argument("--sl", type=float)
    s.add_argument("--ack-sl-past-liq", action="store_true")
    c = sub.add_parser("close")
    c.add_argument("--positions", required=True)
    g = c.add_mutually_exclusive_group(required=True)
    for f in ("--position", "--order", "--tpsl"):
        g.add_argument(f)
    w = sub.add_parser("swap")
    w.add_argument("--quote", required=True)
    w.add_argument("--dry-run")
    w.add_argument("--ack-impact", action="store_true")
    return ap


def main(argv=None) -> int:
    a = parser().parse_args(argv)
    try:
        checks = {"open": check_open, "set": check_set, "close": check_close, "swap": check_swap}[a.action](a)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        checks = [G.block("G0", f"could not read the inputs: {exc!r}")]
    v = G.verdict(checks)
    print(json.dumps({"verdict": v, "checks": [c.__dict__ for c in checks]}, indent=2))
    return {"PASS": 0, "BLOCK": 2, "NEEDS_ACK": 3}[v]


if __name__ == "__main__":
    sys.exit(main())
