"""check_order.py and report.py on synthetic `jup -f json` outputs (shapes from jup 0.10.0)."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "jupiter-trading" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_order  # noqa: E402
import report  # noqa: E402

PK = "Pos1111111111111111111111111111111111111111"
MARKETS = [{"asset": "SOL", "priceUsd": 100.0}, {"asset": "BTC", "priceUsd": 60000.0}, {"asset": "ETH", "priceUsd": 2000.0}]
POSITIONS = {"positions": [{"positionPubkey": PK, "asset": "SOL", "side": "long", "leverage": 5.0, "sizeUsd": 100.0,
                            "entryPriceUsd": 100.0, "markPriceUsd": 102.0, "pnlPct": 10.0,
                            "liquidationPriceUsd": 81.0, "tpsl": []}], "limitOrders": []}
HISTORY = {"count": 3, "trades": [
    {"time": "2026-11-25T13:31:53.000Z", "asset": "SOL", "side": "long", "action": "Increase", "sizeUsd": 100.0,
     "priceUsd": 100.0, "pnlUsd": None, "pnlPct": None, "feeUsd": 0.07, "signature": "a"},
    {"time": "2026-11-23T14:25:57.000Z", "asset": "SOL", "side": "short", "action": "Decrease", "sizeUsd": 50.0,
     "priceUsd": 78.0, "pnlUsd": -5.0, "pnlPct": -50.0, "feeUsd": 0.05, "signature": "b"},
    {"time": "2026-11-22T10:00:00.000Z", "asset": "SOL", "side": "long", "action": "Decrease", "sizeUsd": 50.0,
     "priceUsd": 80.0, "pnlUsd": 2.0, "pnlPct": 20.0, "feeUsd": 0.03, "signature": "c"}]}
PORTFOLIO = {"totalValue": 10.0, "tokens": [{"symbol": "SOL", "amount": 0.1, "value": 10.0, "priceChange": -1.5}]}


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def put(self, name, data, warning=True):
        p = self.dir / name
        prefix = "(node:1) ExperimentalWarning: something\n" if warning else ""
        p.write_text(prefix + json.dumps(data))
        return str(p)

    def run_check(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = check_order.main(list(argv))
        return code, json.loads(buf.getvalue())


class Open(Base):
    def base(self, *extra, dry=None):
        return self.run_check("open", "--markets", self.put("m.json", MARKETS), "--dry-run",
                              self.put("d.json", dry or {}), "--asset", "SOL", "--side", "long", *extra)

    def test_clean_order_passes(self):
        code, out = self.base("--amount", "20", "--input", "USDC", "--leverage", "3", "--tp", "120", "--sl", "90")
        self.assertEqual((code, out["verdict"]), (0, "PASS"))

    def test_collateral_below_minimum_blocks(self):
        code, out = self.base("--amount", "0.05", "--leverage", "2")  # 0.05 SOL = $5
        self.assertEqual(code, 2)
        self.assertIn("G6", [c["gate"] for c in out["checks"] if c["status"] == "block"])

    def test_high_leverage_needs_ack_then_passes(self):
        self.assertEqual(self.base("--amount", "20", "--input", "USDC", "--leverage", "15")[0], 3)
        self.assertEqual(self.base("--amount", "20", "--input", "USDC", "--leverage", "15", "--ack-high-leverage")[0], 0)

    def test_effective_leverage_from_size(self):
        code, out = self.base("--amount", "20", "--input", "USDC", "--size", "400")  # 20x implied
        self.assertEqual(code, 3)

    def test_dry_run_leverage_wins(self):
        code, _ = self.base("--amount", "20", "--input", "USDC", "--leverage", "3", dry={"leverage": 12.5})
        self.assertEqual(code, 3)

    def test_wrong_side_tp_blocks(self):
        code, _ = self.base("--amount", "20", "--input", "USDC", "--leverage", "3", "--tp", "90")
        self.assertEqual(code, 2)

    def test_short_triggers(self):
        args = ["open", "--markets", self.put("m.json", MARKETS), "--dry-run", self.put("d.json", {}),
                "--asset", "SOL", "--side", "short", "--amount", "20", "--input", "USDC", "--leverage", "2"]
        self.assertEqual(self.run_check(*args, "--tp", "90", "--sl", "110")[0], 0)
        self.assertEqual(self.run_check(*args, "--tp", "110")[0], 2)

    def test_tp_with_limit_blocks(self):
        code, _ = self.base("--amount", "20", "--input", "USDC", "--leverage", "2", "--limit", "95", "--tp", "120")
        self.assertEqual(code, 2)

    def test_leverage_and_size_blocks(self):
        self.assertEqual(self.base("--amount", "20", "--input", "USDC", "--leverage", "2", "--size", "40")[0], 2)

    def test_dry_run_error_blocks(self):
        code, out = self.base("--amount", "20", "--input", "USDC", "--leverage", "2", dry={"error": "Insufficient funds"})
        self.assertEqual(code, 2)
        self.assertTrue(any("Insufficient funds" in c["message"] for c in out["checks"]))

    def test_stop_past_liquidation_needs_ack(self):
        code, _ = self.base("--amount", "20", "--input", "USDC", "--leverage", "3", "--sl", "70",
                            dry={"leverage": 3, "liquidationPriceUsd": 75})
        self.assertEqual(code, 3)


class SetClose(Base):
    def test_known_position_passes(self):
        p = self.put("p.json", POSITIONS)
        self.assertEqual(self.run_check("set", "--positions", p, "--position", PK, "--tp", "120", "--sl", "90")[0], 0)

    def test_invented_pubkey_blocks(self):
        p = self.put("p.json", POSITIONS)
        self.assertEqual(self.run_check("close", "--positions", p, "--position", "Made1Up")[0], 2)

    def test_stale_positions_block(self):
        p = self.put("p.json", POSITIONS)
        old = datetime.now().timestamp() - 3600
        os.utime(p, (old, old))
        self.assertEqual(self.run_check("close", "--positions", p, "--position", PK)[0], 2)

    def test_unreadable_input_blocks(self):
        self.assertEqual(self.run_check("close", "--positions", str(self.dir / "missing.json"), "--position", PK)[0], 2)


class Swap(Base):
    def test_negative_impact_is_compared_by_size(self):
        self.assertEqual(self.run_check("swap", "--quote", self.put("q.json", {"priceImpact": -0.09}))[0], 0)
        self.assertEqual(self.run_check("swap", "--quote", self.put("q.json", {"priceImpact": -1.4}))[0], 3)
        self.assertEqual(self.run_check("swap", "--quote", self.put("q.json", {"priceImpact": -1.4}), "--ack-impact")[0], 0)


class Report(Base):
    def test_snapshot(self):
        report.MISSING.clear()
        text = report.render(PORTFOLIO, POSITIONS, HISTORY, datetime(2026, 11, 25, 17, 4))
        self.assertIn("## Account Snapshot — 2026-11-25 17:04 UTC", text)
        self.assertIn("| long | SOL | $100.0 | $20.00 |", text)          # collateral = size / leverage
        self.assertIn("Unrealized PnL on open positions**: $2.00", text)  # 10 % of $20 collateral, not of $100
        self.assertIn("Realized PnL**: −$3.00", text)
        self.assertIn("Fees paid**: $0.15", text)
        self.assertIn("Win rate**: 1/2 = 50%", text)
        self.assertIn("Pending Limit Orders (0)", text)
        self.assertIn("_no entries_", text)
        self.assertIn("| 2026-11-25 13:31 | SOL | long | Increase | $100.0 | $100.0 | — |", text)


if __name__ == "__main__":
    unittest.main()
