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


def transfer(at, amount, side="DEPOSIT", **updates):
    return {**transaction(side, at.date().isoformat(), 0, amount), "symbol": None, "isinCode": None,
            "assetClass": None, "settled": True, "transactionTime": at.isoformat(), **updates}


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
        if method == "GET" and path == "/api/v1/stocks":
            return 200, {"result": [{"symbol": s, "status": "ACTIVE", "koreanMarketDetail": {"krxTradingSuspended": False}}
                                    for s in params["symbols"].split(",")]}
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

    def test_split_deposits_skipped_month_and_partial_month(self):
        self.enroll()
        self.stub("open_conds", return_value=[])
        self.transactions = [transfer(NOW - dt.timedelta(seconds=1), 500000),
                             transfer(NOW.replace(hour=9), 100000), transfer(NOW.replace(hour=10), 260000)]
        self.clock.return_value = NOW.replace(day=4)
        toss.cmd_tp()
        self.assertEqual(self.c["budget"], 300000)
        self.c["budget"] -= 120000  # funds already reserved for orders
        toss.cmd_tp()
        self.clock.return_value = NOW.replace(month=3)
        toss.cmd_tp()
        self.assertEqual((self.c["budget"], self.c["contributions"]["month_deposits"]), (180000, 0))
        self.clock.return_value = NOW.replace(month=4)
        self.transactions.append(transfer(self.clock.return_value, 70000))
        toss.cmd_tp()
        self.assertEqual((self.c["budget"], self.c["contributions"]["month_deposits"]), (250000, 70000))

    def test_transfer_reversals_withdrawals_and_other_cash_sources(self):
        self.enroll()
        at = NOW + dt.timedelta(minutes=1)
        self.clock.return_value = NOW.replace(day=4)
        credited = transfer(at, 200000)
        withdrawn = transfer(at + dt.timedelta(minutes=1), 50000, "WITHDRAWAL")
        self.transactions = [credited, withdrawn, transfer(at, 90000, assetClass="BOND", isinCode="bond"),
                             transfer(at, 90000, currency="USD", marketCountry="US"),
                             transfer(at, 90000, "DIVIDEND"), transfer(at, 90000, "EXCHANGE_IN"),
                             transfer(at, 90000, settled=False)]
        self.assertTrue(toss.sync_contributions(self.c, []))
        self.assertEqual(self.c["budget"], 150000)
        self.transactions[1] = {**withdrawn, "isCancellation": True}
        toss.sync_contributions(self.c, [])
        self.assertEqual(self.c["budget"], 200000)
        self.c["budget"] -= 80000
        self.transactions[0] = {**credited, "isCancellation": True}
        toss.sync_contributions(self.c, [])
        toss.sync_contributions(self.c, [])
        self.assertEqual(self.c["budget"], -80000)
        toss.cmd_buy()
        self.assertEqual(self.sent, [])

    def test_scheduled_buy_waits_for_complete_deposit_pages_and_spends_once(self):
        self.enroll()
        self.holdings.return_value = []
        self.c["n"] = 10
        self.clock.return_value = NOW.replace(day=4)
        self.cash = 500000
        row = transfer(NOW.replace(hour=10), 100000)
        def paged(method, path, **kw):
            if path != "/api/v1/transactions":
                return self.broker(method, path, **kw)
            if kw["params"].get("cursor") == "next":
                return 503, {}
            return 200, {"result": {"transactions": [row], "hasNext": True, "nextCursor": "next"}}
        self.call.side_effect = paged
        toss.cmd_buy()
        self.assertEqual((self.sent, self.c["budget"]), ([], 0))
        self.call.side_effect = self.broker
        self.transactions = [row, transfer(NOW.replace(hour=11), 200000)]
        toss.cmd_buy()
        toss.cmd_buy()
        self.assertEqual(len(self.sent), 1)
        order = self.sent[0]
        cost = int(order["quantity"]) * int(order["price"])
        self.assertEqual((order["symbol"], order["timeInForce"], cost), ("MICRO", "OPG", 29 * 1030))
        self.assertEqual(self.c["budget"], 300000 - cost)

    def test_intraday_withdrawal_while_confirming_with_other_cash_available(self):
        self.enroll()
        self.clock.return_value = NOW.replace(hour=12)
        self.transactions = [transfer(NOW.replace(hour=10), 100000)]
        def withdraw(_prompt):
            self.transactions.append(transfer(NOW.replace(hour=11), 100000, "WITHDRAWAL"))
            return "BUY"
        with patch("builtins.input", side_effect=withdraw) as ask:
            toss.cmd_buy(intraday=True)
        ask.assert_called_once()
        self.assertEqual((self.sent, self.c["budget"]), ([], 0))

    def test_skipped_history_automatically_credited_when_broker_data_arrives(self):
        self.closed = [sell("old", "LEGACY", 10, 100000)]
        with patch("builtins.input", return_value="") as ask:
            toss.cmd_aplan()
        ask.assert_called_once()
        self.stub("open_conds", return_value=[])
        at = NOW.replace(day=4)
        self.clock.return_value = at.replace(day=6)
        bot = {"orderId": "bot", "side": "BUY", "currency": "KRW", "symbol": "MICRO",
               "clientOrderId": "hqbdMICRO270204", "orderedAt": at.isoformat(),
               "execution": {"filledAt": at.isoformat(), "settlementDate": "2027-02-06",
                             "filledQuantity": "10", "averageFilledPrice": "1000", "filledAmount": "10000", "commission": "1"}}
        self.closed.append(bot)
        self.c["fills"] = [{"side": "BUY", "d": "2027-02-04", "sym": "MICRO", "q": 10, "px": 1000}]
        self.transactions = [transaction("BUY", "2027-01-15", 10, 60000), transaction("SELL", "2027-02-04", 10, 99940),
                             {**transaction("BUY", "2027-02-06", 10, 10001), "symbol": "MICRO"},
                             {**transaction("FEE", "2027-02-05", 0, 1000), "symbol": None},
                             transfer(at, 70000)]
        with patch("builtins.input", side_effect=AssertionError("timer prompted")):
            toss.cmd_tp()
            toss.cmd_tp()
        self.assertEqual(self.c["budget"], 98940 + 70000)
        self.assertEqual(self.c["aplan"]["done"]["old"], 98940)
        self.transactions[2]["netAmount"] = "10002"
        proven = toss.verified_past_sales(self.c, {}, [("old", NOW.replace(day=2), "LEGACY", 10, 99940, 99940)],
                                          self.closed, toss.aplan_sales(self.c, self.closed))
        self.assertEqual(proven, {"old": 98940 - 10002})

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
        self.cash = 195000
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

    def test_full_ten_stock_portfolio_tops_up_an_underweight_position(self):
        stocks = [f"M{i:02}" for i in range(10)]
        weak = stocks[-1]
        self.c.update(aplan={}, n=10, targets=stocks, sq=stocks.copy(), budget=440000)
        self.cash = 1000000
        self.holdings.return_value = [
            {"symbol": s, "quantity": 60 if s == weak else 500, "lastPrice": 1000, "averagePurchasePrice": 1000}
            for s in stocks
        ]
        with redirect_stdout(io.StringIO()) as out:
            toss.cmd_buy(show=True)
        self.assertIn("slot 500,000 | bot stocks 10/10 | free slots 0", out.getvalue())
        self.assertIn(f"would BUY {weak}", out.getvalue())
        self.assertIn("[top-up]", out.getvalue())
        self.assertEqual(self.sent, [])
        toss.cmd_buy()
        self.assertEqual(len(self.sent), 1)
        order = self.sent[0]
        self.assertEqual((order["symbol"], order["side"], order["quantity"], order["price"]), (weak, "BUY", "427", "1030"))
        self.assertTrue(order["clientOrderId"].startswith("hqbt"))
        self.assertEqual(self.c["budget"], 440000 - 427 * 1030)
        toss.cmd_buy()
        self.assertEqual(len(self.sent), 1)
        self.call.side_effect = lambda method, path, **kw: (
            (200, {"result": {"status": "CANCELED"}}) if path == "/api/v1/orders/new-buy"
            else self.broker(method, path, **kw)
        )
        toss.cmd_buy()
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.c["budget"], 440000)
        self.clock.return_value = NOW + dt.timedelta(days=1)
        toss.cmd_buy()
        self.assertEqual(len(self.sent), 2)
        self.assertNotEqual(self.sent[0]["clientOrderId"], self.sent[1]["clientOrderId"])

    def test_new_positions_come_first_and_unrelated_holdings_are_left_out(self):
        stocks = ["WEAK", "HELD", "NEW", "SELLING", "LEGACY"]
        self.c.update(aplan={"positions": {"LEGACY": {"left": 5}}}, n=5, targets=stocks,
                      sq=["WEAK", "SELLING"], symbols=stocks, budget=800000)
        self.open = [{"symbol": "SELLING", "side": "SELL"}]
        holdings = {s: {"quantity": 40 if s == "WEAK" else 5, "lastPrice": 1000, "averagePurchasePrice": 1000}
                    for s in stocks if s != "NEW"}
        buys, *_ = toss.plan(self.c, holdings, 800000, 240000, stocks, {})
        self.assertEqual([s for s, *_ in buys], ["NEW", "WEAK"])
        self.assertLessEqual(sum(b[-1] for b in buys), 240000)

    def test_today_topup_aborts_if_holding_changes_after_review(self):
        holding = {"symbol": "MICRO", "quantity": 60, "lastPrice": 1000, "averagePurchasePrice": 1000}
        self.holdings.side_effect = [[holding], [{**holding, "quantity": 100}]]
        self.c.update(aplan={}, n=1, sq=["MICRO"], budget=100000)
        with patch("builtins.input", return_value="BUY") as approve:
            toss.cmd_buy(intraday=True)
        approve.assert_called_once()
        self.assertEqual(self.sent, [])

    def test_partial_topup_does_not_hide_a_sale_in_the_holdings_snapshot(self):
        self.c.update(aplan={}, sq=["MICRO"], symbols=["MICRO"], snap={"MICRO": 10},
                      snap_at=NOW.isoformat(), pending={"top-up": {"sym": "MICRO", "topup": True, "reserved": 20000}})
        toss.collect(self.c, {"MICRO": {"quantity": 12}})
        self.assertEqual(self.c["snap"], {"MICRO": 10})
        self.clock.return_value = NOW.replace(day=4)
        self.closed = [sell("sale", "MICRO", 5, 10000, day=3)]
        finished = {"status": "FILLED", "execution": {"filledQuantity": 20, "filledAmount": 20000}}
        self.call.side_effect = lambda method, path, **kw: (
            (200, {"result": finished}) if path == "/api/v1/orders/top-up" else self.broker(method, path, **kw)
        )
        toss.settle_buys(self.c)
        toss.collect(self.c, {"MICRO": {"quantity": 25}})
        self.assertEqual(self.c["wait"], 9940)
        self.assertEqual(self.c["budget"], 0)
        self.assertEqual(self.c["snap"], {"MICRO": 25})

    def test_close_threshold_ignores_intraday_spike_then_sells_at_next_open(self):
        self.c.update(sq=["MICRO"], symbols=["MICRO"], aplan={}, targets=["MICRO"])
        self.holdings.return_value = [{"symbol": "MICRO", "quantity": 8, "lastPrice": 1550,
                                       "averagePurchasePrice": 1000}]
        self.stub("open_conds", return_value=[])
        candle = self.stub("day_price", return_value=1199)
        toss.cmd_buy()
        self.assertEqual(self.sent, [])
        candle.return_value = 1200
        toss.cmd_buy()
        self.assertEqual(len(self.sent), 1)
        order = self.sent[0]
        self.assertEqual((order["side"], order["quantity"], order["orderType"], order["timeInForce"]),
                         ("SELL", "8", "MARKET", "OPG"))
        self.assertEqual(self.c["psell"]["new-buy"]["reason"], "take-profit")
        self.clock.return_value = NOW.replace(day=4)
        finished = {"status": "FILLED", "execution": {"filledAt": NOW.isoformat(), "filledQuantity": 8,
                                                      "filledAmount": 9200, "commission": 1, "tax": 9}}
        self.stub("call", return_value=(200, {"result": finished}))
        toss.settle_sells(self.c)
        self.assertEqual((self.c["budget"], self.c["wait"]), (0, 9190))
        toss.settle_sells(self.c)
        self.assertEqual(self.c["wait"], 9190)
        self.assertEqual(self.c["sold"]["MICRO"], "2027-02-03")
        self.assertEqual(self.c["sq"], [])
        self.clock.return_value = NOW.replace(month=3, day=2)
        toss.rebalance(self.c, {}, "2027-02-26", [], (["MICRO"], {}, "2027-02-26", set()))
        self.assertEqual((self.c["budget"], self.c["wait"]), (9190, 0))

    def test_red_blocks_buy_and_exit_survives_suspension(self):
        self.c.update(sq=["MICRO"], aplan={}, targets=["MICRO"], budget=100000)
        self.holdings.return_value = [{"symbol": "MICRO", "quantity": 12, "averagePurchasePrice": 1000, "lastPrice": 500}]
        self.stub("micro_list", return_value=(["MICRO"], {}, "2027-02-02", {"MICRO"}))
        self.stub("open_conds", return_value=[])
        trading = self.stub("frozen_stocks", return_value={"MICRO"})
        toss.cmd_buy()
        self.assertEqual(self.sent, [])
        self.assertEqual(self.c["close_exits"], {"MICRO": "red"})
        trading.return_value = set()
        toss.cmd_buy()
        self.assertEqual([(o["side"], o["quantity"]) for o in self.sent], [("SELL", "12")])

    def test_monthly_equal_weight_trims_overweight_and_excludes_frozen_and_manual_capital(self):
        targets = [f"S{i}" for i in range(10)]
        self.c.update(sq=["S0", "HALTED"], symbols=["S0", "HALTED", "LEGACY"], n=10, reb=None, aplan={},
                      budget=300000, wait=0)
        hs = {s: {"symbol": s, "quantity": q, "lastPrice": 1000, "averagePurchasePrice": 1000}
              for s, q in [("S0", 200), ("HALTED", 900), ("LEGACY", 1900)]}
        toss.rebalance(self.c, hs, "2027-02-02", [], (targets, {}, "2027-02-02", set()), {"HALTED"})
        self.assertEqual(self.c["trim"], {"S0": 150})
        self.stub("open_conds", return_value=[])
        toss.send_exits(self.c, hs, "test", True, [], {"HALTED"})
        self.assertEqual([(o["symbol"], o["quantity"]) for o in self.sent], [("S0", "150")])
        self.assertEqual(self.c["psell"]["new-buy"]["reason"], "trim")

    def test_migration_keeps_funded_positions_and_first_ten_including_yellow(self):
        import json
        import tempfile
        from pathlib import Path
        # cfg is normally stubbed in this fixture. Run the actual loader against an old ledger.
        self.stack.close()
        with tempfile.TemporaryDirectory() as home, patch.object(toss, "D", home), patch.object(toss, "CFG", home + "/cfg"):
            symbols = ["YELLOW"] + [f"S{i}" for i in range(19)]
            legacy = {"plan_v": 2, "mode": "live", "n": 20, "list": "S/0/2", "refill": True,
                      "targets": symbols, "reb": "2026-12", "reb_sig": "2026-11-30", "wait": 90000, "budget": 60000,
                      "pending": {"original": {"sym": "YELLOW", "reserved": 3000}}}
            Path(toss.CFG).write_text(json.dumps(legacy))
            c = toss.cfg()
            self.assertEqual((c["n"], c["list"], c["tp"], c["refill"]), (10, "S/0/2", .2, False))
            self.assertEqual(c["targets"], symbols[:10])
            self.assertEqual((c["pending"], c["wait"], c["budget"]), (legacy["pending"], 90000, 60000))
            self.assertEqual(toss.cfg(), c)

    def test_old_bot_trigger_removed_manual_orders_survive(self):
        self.c.update(aplan={}, sq=["MICRO"], symbols=["MICRO", "LEGACY"])
        self.stub("open_conds", return_value=[
            {"symbol": s, "type": "SINGLE", "first": {"orderSide": "SELL"}, "clientOrderId": client,
             "conditionalOrderId": oid}
            for s, client, oid in [("MICRO", "hqtpold", "old"), ("MICRO", "manual", "own"), ("LEGACY", "hqtpA", "a")]
        ])
        writes = []
        def broker(method, path, **kw):
            if method == "DELETE":
                writes.append(path)
                return 204, {}
            return self.broker(method, path, **kw)
        self.call.side_effect = broker
        toss.cmd_tp()
        self.assertEqual(writes, ["/api/v1/conditional-orders/old"])
        self.assertEqual(self.sent, [])

    def test_evening_latches_completed_close_and_morning_keeps_exit_through_price_drop(self):
        self.clock.return_value = NOW.replace(hour=20, minute=15)
        self.c.update(aplan={}, sq=["MICRO"], symbols=["MICRO"])
        self.holdings.return_value = [{"symbol": "MICRO", "quantity": 8, "lastPrice": 800, "averagePurchasePrice": 1000}]
        self.stub("open_conds", return_value=[])
        candle = self.stub("day_price", return_value=1200)
        toss.cmd_tp()
        candle.assert_called_once_with("MICRO", "2027-02-03", "closePrice")
        self.assertEqual(self.c["close_exits"], {"MICRO": "take-profit"})
        self.assertEqual(self.sent, [])
        candle.return_value = 800
        self.clock.return_value = NOW.replace(day=4)
        self.stub("calendar", return_value=(True, "2027-02-03"))
        toss.cmd_buy()
        self.assertEqual((self.sent[0]["side"], self.sent[0]["timeInForce"]), ("SELL", "OPG"))

    def test_top_ten_yellow_included_red_rejected_and_no_eleventh_replacement(self):
        targets = ["YELLOW", "RED"] + [f"S{i}" for i in range(12)]
        self.c.update(aplan={}, reb=None, n=10, budget=1000000)
        self.cash = 1000000
        self.stub("micro_list", return_value=(targets, {}, "2027-02-02", {"RED"}))
        toss.cmd_buy()
        self.assertEqual(self.c["targets"], targets[:10])
        self.assertEqual([o["symbol"] for o in self.sent], [s for s in targets[:10] if s != "RED"])
        self.assertTrue(all(int(o["quantity"]) * int(o["price"]) <= 100000 for o in self.sent))
