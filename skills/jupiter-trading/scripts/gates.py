"""Pure gate checks for Jupiter orders. No I/O, no network: every input is data
the agent already fetched with `jup` (markets, positions, dry-run, quote)."""
from __future__ import annotations

from dataclasses import dataclass

LEVERAGE_CAP = 10.0        # G5: above this needs a second, explicit acknowledgement
MIN_COLLATERAL_USD = 10.0  # G6: Jupiter rejects new positions below this
IMPACT_CAP_PCT = 1.0       # G7: |priceImpact| is already in percent (0.09 = 0.09 %)
STALE_AFTER_S = 300        # G2: positions JSON older than this is not "fresh"


@dataclass
class Check:
    gate: str
    status: str  # "ok" | "block" | "ack"
    message: str


def ok(gate, msg): return Check(gate, "ok", msg)
def block(gate, msg): return Check(gate, "block", msg)
def ack(gate, msg): return Check(gate, "ack", msg)


def dry_run_error(dry: dict | None) -> list[Check]:
    if dry and dry.get("error"):
        return [block("G9", f"dry-run failed, surface verbatim: {dry['error']}")]
    return []


def flag_exclusivity(leverage, size, tp, sl, limit) -> list[Check]:
    out = []
    if (leverage is None) == (size is None):
        out.append(block("G13", "give exactly one of --leverage or --size"))
    if limit is not None and (tp is not None or sl is not None):
        out.append(block("G13", "--tp/--sl cannot be combined with --limit; place the limit, then `jup perps set` after it fills"))
    return out or [ok("G13", "flags are compatible")]


def collateral(amount: float, input_token: str, prices: dict) -> float:
    if input_token.upper() == "USDC":
        return amount
    price = prices.get(input_token.upper())
    if price is None:
        raise ValueError(f"no market price for input token {input_token}; pass the `jup perps markets` JSON")
    return amount * price


def min_collateral(usd: float) -> Check:
    if usd < MIN_COLLATERAL_USD:
        return block("G6", f"collateral ${usd:.2f} is below Jupiter's ${MIN_COLLATERAL_USD:.0f} minimum; ask the user to change it, never bump it silently")
    return ok("G6", f"collateral ${usd:.2f}")


def leverage_cap(effective: float, acknowledged: bool) -> Check:
    if effective > LEVERAGE_CAP and not acknowledged:
        return ack("G5", f"effective leverage {effective:.2f}x > {LEVERAGE_CAP:.0f}x: get a second explicit yes about liquidation risk, then re-run with --ack-high-leverage")
    return ok("G5", f"effective leverage {effective:.2f}x")


def trigger_placement(side: str, ref: float, tp, sl, liq=None, acknowledged=False) -> list[Check]:
    """Long: SL < ref < TP. Short: TP < ref < SL. An SL past liquidation never fires."""
    long_side = side.lower() in ("long", "buy")
    out = []
    if tp is not None and ((tp <= ref) if long_side else (tp >= ref)):
        out.append(block("G8", f"TP {tp} is on the losing side of {ref} for a {side}; it would fire at a loss"))
    if sl is not None and ((sl >= ref) if long_side else (sl <= ref)):
        out.append(block("G8", f"SL {sl} is on the winning side of {ref} for a {side}; it would fire immediately"))
    if sl is not None and liq is not None and ((sl <= liq) if long_side else (sl >= liq)) and not acknowledged:
        out.append(ack("G8", f"SL {sl} is beyond the liquidation price {liq}: the position liquidates first"))
    return out or [ok("G8", "TP/SL are on the correct sides")]


def price_impact(quote: dict, acknowledged: bool) -> Check:
    if "priceImpact" not in quote:
        return block("G7", "quote JSON has no priceImpact; re-run `jup spot quote`")
    impact = abs(float(quote["priceImpact"]))
    if impact > IMPACT_CAP_PCT and not acknowledged:
        return ack("G7", f"price impact {impact:.3f}% > {IMPACT_CAP_PCT}%: warn the user and get a second yes, then re-run with --ack-impact")
    return ok("G7", f"price impact {impact:.3f}%")


def fresh(age_s: float) -> Check:
    if age_s > STALE_AFTER_S:
        return block("G2", f"positions JSON is {age_s:.0f}s old; re-run `jup perps positions` (pubkeys go stale)")
    return ok("G2", f"positions JSON is {age_s:.0f}s old")


def find_target(positions: dict, kind: str, key: str):
    """Return the position/order/tpsl dict whose pubkey is `key`, or None."""
    for p in positions.get("positions", []):
        if kind == "position" and p.get("positionPubkey") == key:
            return p
        for t in p.get("tpsl", []) or []:
            if kind == "tpsl" and key in (t.get("pubkey"), t.get("tpslPubkey")):
                return t
    for o in positions.get("limitOrders", []) or []:
        if kind == "order" and key in (o.get("orderPubkey"), o.get("pubkey")):
            return o
    return None


def verdict(checks: list[Check]) -> str:
    if any(c.status == "block" for c in checks):
        return "BLOCK"
    if any(c.status == "ack" for c in checks):
        return "NEEDS_ACK"
    return "PASS"
