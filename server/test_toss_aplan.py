import copy
import datetime as dt
import io
import unittest
from contextlib import ExitStack, redirect_stdout
from unittest.mock import patch

from server import toss


NOW = dt.datetime(2027, 2, 3, 8, 35, tzinfo=toss.KST)


def sell(oid, sym, shares, gross, *, day=2, fee=10, tax=50, status="FILLED", currency="KRW"):
    return {"orderId": oid, "symbol": sym, "side": "SELL", "currency": currency, "status": status,
            "execution": {"filledAt": NOW.replace(day=day).isoformat(), "filledQuantity": str(shares),
                          "filledAmount": str(gross), "commission": str(fee), "tax": str(tax)}}


def transaction(side, day, shares, amount):
    return {"symbol": "LEGACY", "transactionType": side, "marketCountry": "KR", "currency": "KRW",
            "assetClass": "STOCK", "isCancellation": False, "settlementDate": day,
            "transactionTime": day + "T09:00:00+09:00", "quantity": str(shares), "netAmount": str(amount)}


class APlanTest(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        with patch("builtins.open", side_effect=FileNotFoundError):
            self.c = toss.cfg()
        self.c.update(mode="live", n=2, targets=["MICRO"], reb=NOW.strftime("%Y-%m"))
        self.stack.enter_context(patch.object(toss, "A_CODES", frozenset({"LEGACY", "LOSS"})))
        self.stub("cfg", return_value=self.c)
        self.stub("account", return_value="test")
        self.clock = self.stub("now_kst", return_value=NOW)
        self.save = self.stub("save")
        self.stub("calendar", return_value=(True, "2027-02-02"))
        self.stub("micro_list", return_value=(["MICRO"], {}, "2027-02-02", set()))
        self.stub("notify")
        self.stub("log")
        self.stack.enter_context(patch.object(toss.time, "sleep"))
        self.holdings = self.stub("holdings", return_value=[])
        self.closed, self.open, self.transactions, self.sent = [], [], [], []
        self.cash = 250000
        self.call = self.stub("call", side_effect=self.broker)
        self.stack.enter_context(redirect_stdout(io.StringIO()))

    def stub(self, name, **kwargs):
        return self.stack.enter_context(patch.object(toss, name, **kwargs))

    def broker(self, method, path, *, params=None, acct=None, body=None):
        if method == "GET" and path == "/api/v1/orders":
            rows = self.closed if params["status"] == "CLOSED" else self.open
            if params.get("symbol"):
                rows = [o for o in rows if o.get("symbol") == params["symbol"]]
            return 200, {"result": {"orders": rows, "hasNext": False}}
        if method == "GET" and path == "/api/v1/transactions":
            return 200, {"result": {"transactions": self.transactions, "hasNext": False}}
        if method == "GET" and path == "/api/v1/buying-power":
            self.assertEqual(params, {"currency": "KRW"})
            return 200, {"result": {"currency": "KRW", "cashBuyingPower": str(self.cash)}}
        if method == "GET" and path == "/api/v1/prices":
            return 200, {"result": [{"symbol": s, "lastPrice": "1000"} for s in params["symbols"].split(",")]}
        if method == "GET" and path == "/api/v1/candles":
            return 200, {"result": {"candles": [{"timestamp": "2027-02-02T00:00:00+09:00", "closePrice": "900"}]}}
        if method == "POST" and path == "/api/v1/orders":
            self.sent.append(body)
            return 201, {"result": {"orderId": "new-buy"}}
        if method == "GET" and path == "/api/v1/orders/new-buy":
            return 200, {"result": {"status": "PENDING"}}
        raise AssertionError((method, path, params))

    def enroll(self):
        self.holdings.return_value = [
            {"symbol": s, "quantity": 10, "averagePurchasePrice": 4000, "lastPrice": 4000} for s in ("LEGACY", "LOSS")
        ]
        with patch("builtins.input", side_effect=AssertionError("unexpected prompt")):
            toss.cmd_aplan()

    def test_historical_fully_sold_position_with_unspent_profit_matches_once_without_input(self):
        self.closed = [sell("sold", "LEGACY", 10, 100000), sell("foreign", "LEGACY", 10, 90000, currency="USD"),
                       sell("different", "OTHER", 10, 130000)]
        self.transactions = [transaction("BUY", "2027-01-15", 10, 60000), transaction("SELL", "2027-02-04", 10, 99940)]
        with patch("builtins.input", side_effect=AssertionError("unexpected prompt")):
            toss.cmd_aplan()
            toss.cmd_aplan()
        self.assertEqual(self.c["budget"], 99940)
        self.assertEqual(set(self.c["aplan"]["done"]), {"sold"})
        self.assertEqual(self.sent, [])

    def test_history_manual_allocation_deducts_already_booked_fills_and_is_idempotent(self):
        self.closed = [sell("a", "LEGACY", 10, 100000)]
        self.c["cnt"] = {"a": [3, 30000]}
        self.c["budget"] = 30000
        with patch("builtins.input", return_value="1=50000"):
            toss.cmd_aplan()
        with patch("builtins.input", side_effect=AssertionError("already imported")):
            toss.cmd_aplan()
        self.assertEqual(self.c["budget"], 80000)

    def test_withdrawal_then_later_deposit_does_not_revive_spent_history(self):
        self.closed = [sell("a", "LEGACY", 10, 100000)]
        self.transactions = [transaction("BUY", "2027-01-15", 10, 60000), transaction("SELL", "2027-02-04", 10, 99940),
                             transaction("WITHDRAWAL", "2027-02-05", 0, 99940), transaction("DEPOSIT", "2027-02-06", 0, 100000)]
        with patch("builtins.input", return_value="") as ask:
            toss.cmd_aplan()
        ask.assert_called_once()
        self.assertEqual(self.c["budget"], 0)

    def test_live_preview_and_timer_use_same_earned_money_with_zero_initial_budget(self):
        self.enroll()
        self.clock.return_value = NOW.replace(day=5)
        self.holdings.return_value = []
        self.closed = [sell("gain", "LEGACY", 10, 100000, day=4), sell("loss", "LOSS", 10, 30000, day=4),
                       sell("ignored", "OTHER", 10, 90000, day=4)]
        before = copy.deepcopy(self.c)
        self.save.reset_mock()
        with redirect_stdout(io.StringIO()) as out:
            toss.cmd_buy(show=True)
        self.assertIn("available to buy 99,940 (LIVE", out.getvalue())
        self.assertIn("would BUY MICRO", out.getvalue())
        self.assertEqual(self.c, before)
        self.save.assert_not_called()
        self.assertEqual(self.sent, [])
        toss.cmd_buy()
        self.assertEqual(len(self.sent), 1)
        order = self.sent[0]
        self.assertEqual((order["symbol"], order["side"], order["orderType"], order["timeInForce"]),
                         ("MICRO", "BUY", "LIMIT", "OPG"))
        committed = int(order["quantity"]) * int(order["price"])
        self.assertEqual(self.c["budget"], 99940 - committed)
        toss.cmd_buy()
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.c["budget"], 99940 - committed)

    def test_partial_open_before_enrollment_only_later_fill_is_credited_at_its_actual_price(self):
        self.open = [sell("partial", "LEGACY", 2, 9000, fee=5, tax=5, status="PARTIAL_FILLED")]
        self.enroll()
        self.clock.return_value = NOW.replace(day=5)
        self.open = []
        self.closed = [sell("partial", "LEGACY", 6, 41000, day=4, fee=15, tax=15, status="CANCELED")]
        toss.sync_aplan(self.c)
        toss.sync_aplan(self.c)
        self.assertEqual(self.c["budget"], 40970 - 8990)
        self.assertEqual(self.c["aplan"]["positions"]["LEGACY"]["left"], 6)

    def test_no_sale_no_trade_and_manual_a_holdings_get_no_new_sell_orders(self):
        self.enroll()
        self.stub("open_conds", return_value=[])
        toss.cmd_tp()
        toss.cmd_buy()
        self.assertEqual(self.sent, [])
        self.assertEqual(self.c["budget"], 0)

    def test_unreleased_bot_proceeds_and_red_flags_stay_out_of_new_buys(self):
        self.enroll()
        self.c.update(budget=200000, wait=195000)
        self.cash = 200000
        toss.cmd_buy()
        self.assertEqual(self.sent, [])
        self.c["wait"] = 0
        self.stub("micro_list", return_value=(["MICRO"], {}, "2027-02-02", {"MICRO"}))
        toss.cmd_buy()
        self.assertEqual(self.sent, [])

    def test_today_submits_current_month_day_limit_after_review_and_is_repeatable(self):
        self.enroll()
        self.c.update(reb=None, budget=90000, wait=10000)
        with patch("builtins.input", return_value="BUY"):
            toss.cmd_buy(intraday=True)
            toss.cmd_buy(intraday=True)
        self.assertEqual(len(self.sent), 1)
        order = self.sent[0]
        self.assertEqual((order["symbol"], order["timeInForce"], order["price"]), ("MICRO", "DAY", "927"))
        self.assertEqual(order["side"], "BUY")
        self.assertTrue(order["clientOrderId"].startswith("hqbd"))
        self.assertEqual(self.c["reb_sig"], "2027-02-02")
        self.assertEqual(self.c["budget"], 100000 - 927 * int(order["quantity"]))

    def test_today_decline_stale_list_and_closed_session_submit_no_order(self):
        self.enroll()
        self.c["budget"] = 100000
        with patch("builtins.input", return_value="") as cancel:
            toss.cmd_buy(intraday=True)
        cancel.assert_called_once()
        self.stub("micro_list", return_value=(["MICRO"], {}, "2027-02-01", set()))
        with patch("builtins.input", side_effect=AssertionError("stale plan should not request confirmation")):
            toss.cmd_buy(intraday=True)
        self.stub("calendar", return_value=(False, "2027-02-02"))
        toss.cmd_buy(intraday=True)
        self.assertEqual(self.sent, [])

    def test_today_rechecks_cash_after_review(self):
        self.enroll()
        self.c["budget"] = 100000

        def withdraw(_prompt):
            self.cash = 0
            return "BUY"

        with patch("builtins.input", side_effect=withdraw):
            toss.cmd_buy(intraday=True)
        self.assertEqual(self.sent, [])
