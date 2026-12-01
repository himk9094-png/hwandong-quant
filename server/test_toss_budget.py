import datetime as dt
import io
import unittest
from contextlib import ExitStack, redirect_stdout
from unittest.mock import patch

from server import toss


class TossBudgetTest(unittest.TestCase):
    def setUp(self):
        with patch("builtins.open", side_effect=FileNotFoundError):
            self.config = toss.cfg()
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stub("cfg", return_value=self.config)
        self.stub("account", return_value="test-account")
        self.stub("save", side_effect=AssertionError("unexpected ledger write"))

    def stub(self, name, **kwargs):
        return self.stack.enter_context(patch.object(toss, name, **kwargs))

    def run_plan(self, cash, *, preview=True):
        self.config.update(n=2, targets=["TEST"], reb=toss.now_kst().strftime("%Y-%m"))
        self.stub("calendar", return_value=(True, "2026-11-30"))
        self.stub("holdings", return_value=[])
        self.stub("orders", return_value=[])
        self.stub("micro_list", return_value=(["TEST"], {}, "2026-11-30", set()))
        self.stub("notify")
        self.stub("log", side_effect=print)
        responses = {"/api/v1/stocks": [{"symbol": "TEST", "status": "ACTIVE", "koreanMarketDetail": {"krxTradingSuspended": False}}],
                     "/api/v1/buying-power": {"currency": "KRW", "cashBuyingPower": cash},
                     "/api/v1/prices": [{"symbol": "TEST", "lastPrice": "1000"}]}

        def read_only(method, path, **kwargs):
            self.assertEqual(method, "GET")
            return 200, {"result": responses[path]}

        self.stub("call", side_effect=read_only)
        with redirect_stdout(io.StringIO()) as out:
            toss.cmd_buy(show=preview)
        return out.getvalue()

    def test_paper_preview_counts_cash_once(self):
        self.config["wait"] = 30000
        result = self.run_plan(100000)
        self.assertIn("available to buy 100,000 (PAPER", result)
        self.assertIn("quant group 100,000 | slot 50,000", result)
        self.assertIn("would BUY TEST", result)

    def test_paper_timer_with_cash_and_zero_sale_budget(self):
        result = self.run_plan(100000, preview=False)
        self.assertIn("would BUY TEST", result)
        self.assertIn("paper cash after proposed buys 50,560 KRW", result)
        self.assertEqual(self.config["budget"], 0)

    def test_paper_without_cash(self):
        self.config["budget"] = 100000
        result = self.run_plan(0)
        self.assertIn("available to buy 0 (PAPER", result)
        self.assertNotIn("would BUY", result)

    def test_live_preview_explains_zero_sale_budget(self):
        self.config["mode"] = "live"
        result = self.run_plan(100000)
        self.assertIn("the live sale budget is zero", result)
        self.assertNotIn("would BUY", result)

    def test_default_take_profit_proceeds_go_to_the_correct_balance(self):
        c = self.config
        c.update(symbols=["OWN", "BOT"], sq=["BOT"], snap={"OWN": 1, "BOT": 1},
                 snap_at="2026-12-01T08:35:00+09:00")
        amounts = {"OWN": 40000, "BOT": 70000}

        def history(_config, status, symbol, since):
            if status != "CLOSED":
                return []
            return [{"orderId": symbol, "side": "SELL",
                     "execution": {"filledAt": "2026-12-01T09:00:00+09:00",
                                   "filledQuantity": 1, "filledAmount": amounts[symbol]}}]

        self.stub("orders", side_effect=history)
        toss.collect(c, {})
        self.assertEqual(c["budget"], 40000)
        self.assertEqual(c["wait"], 70000)

    def test_partial_swap_sale_is_counted_once(self):
        c = self.config
        c.update(symbols=["TEST"], sq=["TEST"], exit=["TEST"], snap={"TEST": 10},
                 snap_at="2026-12-01T08:35:00+09:00", psell={"order": {"sym": "TEST"}})
        self.stub("now_kst", return_value=dt.datetime(2026, 12, 1, 15, 45, tzinfo=toss.KST))
        partial = {"orderId": "order", "side": "SELL", "status": "PARTIAL_FILLED",
                   "execution": {"filledAt": "2026-12-01T09:00:00+09:00",
                                 "filledQuantity": 4, "filledAmount": 4000}}
        closed = {"status": "CANCELLED", "execution": {"filledQuantity": 7, "filledAmount": 7000,
                                                       "commission": 2, "tax": 1}}
        self.stub("call", side_effect=[(200, {"result": partial}), (200, {"result": closed})])
        self.stub("orders", side_effect=[[], [partial]])
        self.stub("record_fill", return_value="")
        toss.settle_sells(c)
        toss.collect(c, {"TEST": {"quantity": 6}})
        self.assertEqual(c["budget"], 4000)
        toss.settle_sells(c)
        toss.collect(c, {"TEST": {"quantity": 3}})
        toss.settle_sells(c)
        self.assertEqual(c["budget"], 6997)
        self.assertEqual(c["snap"], {"TEST": 3})
        self.assertEqual(c["sq"], ["TEST"])
        self.assertEqual(c["psell"], {})
