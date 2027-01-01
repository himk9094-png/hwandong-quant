"""조합 봇: 가짜 증권사로 주문·체결·장부가 맞는지 본다. 실제 주문이나 알림은 나가지 않는다."""
import datetime as dt
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from server import combo as C

T = C.T

KEP, S1, S2 = "015760", "000001", "000002"


class Broker:
    """시가·종가 단일가만 있는 증권사. now를 옮기면 체결된다."""

    def __init__(self):
        self.now = dt.datetime(2027, 1, 4, 8, 36, tzinfo=T.KST)
        self.cash, self.hold, self.orders, self.sent = 10_000_000.0, {}, {}, []
        self.open, self.close = {C.K: 50000, C.B: 80000, S1: 5000, S2: 2000}, {C.K: 50500, C.B: 81000, S1: 5000, S2: 2000}
        self.reply, self.fill, self.closed = None, True, False

    def day(self, h, m, s=0):
        return self.now.replace(hour=h, minute=m, second=s)

    def match(self):
        for o in self.orders.values():
            at = self.day(9, 0) if o["tif"] == "OPG" else self.day(15, 30)
            if o["status"] != "PENDING" or self.now < at or T.when(o["orderedAt"]).date() != self.now.date():
                continue
            px = (self.open if o["tif"] == "OPG" else self.close)[o["symbol"]]
            buy, q = o["side"] == "BUY", int(o["quantity"])
            if not self.fill or (o["price"] and (px > o["price"] if buy else px < o["price"])):
                if o["tif"] == "OPG":
                    o["status"] = "CANCELED"
                continue
            fee = round(px * q * .00015)
            self.cash += (-1 if buy else 1) * px * q - fee
            self.hold[o["symbol"]] = self.hold.get(o["symbol"], 0) + (q if buy else -q)
            o.update(status="FILLED", execution={"filledQuantity": str(q), "filledAmount": str(px * q), "averageFilledPrice": str(px),
                                                  "commission": str(fee), "tax": "0"})

    def sleep(self, sec):
        self.now += dt.timedelta(seconds=sec)

    def call(self, method, path, params=None, body=None, acct=None, **_):
        if T.sells_protected(method, body):
            return 403, {}
        self.match()
        if "market-calendar" in path:
            h = {"startTime": self.day(9, 0).isoformat(), "singlePriceAuctionStartTime": self.day(15, 20).isoformat(), "endTime": self.day(15, 30).isoformat()}
            return 200, {"result": {"today": {"date": f"{self.now:%Y-%m-%d}", "integrated": None if self.closed else {"regularMarket": h}},
                                    "previousBusinessDay": {"date": "prev"}}}
        if path.endswith("/prices"):
            px = self.open if self.now.hour < 12 else self.close
            return 200, {"result": [{"symbol": s, "lastPrice": str(px[s])} for s in params["symbols"].split(",") if s in px]}
        if path.endswith("/buying-power"):
            return 200, {"result": {"currency": "KRW", "cashBuyingPower": str(self.cash)}}
        if path.endswith("/cancel"):
            self.orders[path.split("/")[-2]]["status"] = "CANCELED"
            return 200, {"result": {"orderId": "new"}}
        if method == "POST" and path.endswith("/orders"):
            old = [i for i, o in self.orders.items() if o["cid"] == body["clientOrderId"]]
            if old and self.reply == "dup":
                return 409, {"error": "duplicate"}
            if old:                                                               # 같은 주문표는 처음 결과를 돌려준다
                return (500, {}) if self.reply == "lost" else (200, {"result": {"orderId": old[0]}})
            self.sent.append(body)
            if self.reply == "opposite":
                return 409, {"error": "opposite-pending-order-exists"}
            if self.reply == "reject":
                return 422, {"error": "order-hours-closed"}
            oid = f"o{len(self.orders)}"
            self.orders[oid] = {"orderId": oid, "cid": body["clientOrderId"], "symbol": body["symbol"], "side": body["side"], "quantity": body["quantity"], "tif": body["timeInForce"],
                                "price": float(body.get("price", 0)), "status": "PENDING", "orderedAt": self.now.isoformat()}
            if self.reply == "once":
                self.reply = None
                return 500, {}
            return (500, {}) if self.reply in ("lost", "dup") else (200, {"result": {"orderId": oid}})
        if "/orders/" in path:
            return 200, {"result": self.orders[path.split("/")[-1]]}
        raise AssertionError(path)


class ComboTest(unittest.TestCase):
    def setUp(self):
        self.b, self.tmp = Broker(), tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.sig = {"v": 1, "k": True, "go": False, "list": [S1, S2], "names": {}, "red": []}
        b = self.b
        for o, name, v in ((C, "STATE", os.path.join(self.tmp.name, "combo.json")), (T, "D", self.tmp.name), (T, "now_kst", lambda: b.now), (T, "call", b.call),
                           (T, "cfg", lambda: {"buy": False}), (T, "account", lambda c: 1), (T, "notify", lambda *a: None), (T, "log", lambda *a: None),
                           (T, "holdings", lambda c: [{"symbol": s, "quantity": str(q)} for s, q in b.hold.items() if q]),
                           (T, "orders", lambda c, st, sym=None, since=None: [o for o in b.orders.values() if o["symbol"] == sym and (o["status"] == "PENDING") == (st == "OPEN")]),
                           (T, "frozen_stocks", lambda s: set()), (T, "day_price", lambda sym, day, f: (b.open if f == "openPrice" else b.close).get(sym)),
                           (C.time, "sleep", b.sleep), (C, "read_signal", lambda: self.sig and {**self.sig, "sig": "prev", "made": f"{b.now:%Y-%m-%d} 08:12"})):
            p = patch.object(o, name, v)
            p.start()
            self.addCleanup(p.stop)
        C.save(C.fresh("live", 10_000_000))

    def run_at(self, h, m, fn, day=0):
        self.b.now = self.b.day(h, m) + dt.timedelta(days=day)
        self.b.sent.clear()
        with redirect_stdout(io.StringIO()):
            fn(True)
        return [(x["side"], x["symbol"], x["timeInForce"], x["orderType"]) for x in self.b.sent]

    def match_account(self):
        """장부가 증권사와 같은가."""
        c, mine = C.load(), {}
        for s in C.W:
            for sym, x in c["pos"][s].items():
                mine[sym] = mine.get(sym, 0) + x["q"]
        self.assertEqual(mine, {s: q for s, q in self.b.hold.items() if q and s != KEP})
        self.assertAlmostEqual(sum(c["cash"].values()), self.b.cash, delta=1)
        self.assertGreaterEqual(self.b.cash, 0)

    def test_day_and_night(self):
        o = self.run_at(8, 36, C.cmd_open)
        self.assertEqual({x[1] for x in o}, {C.K, S1, S2})                       # 반도체는 낮에 안 든다
        self.assertEqual({x[2:] for x in o}, {("OPG", "LIMIT")})
        self.assertEqual(self.run_at(15, 20, C.cmd_close), [("BUY", C.B, "DAY", "LIMIT")])
        self.match_account()
        self.assertEqual(self.run_at(8, 36, C.cmd_open, 1), [("SELL", C.B, "OPG", "MARKET")])
        self.b.now = self.b.day(9, 5)
        self.sig["go"] = True                                                     # 미국이 내린 다음 날은 낮에도
        self.run_at(15, 20, C.cmd_close)
        self.match_account()
        self.assertEqual(self.run_at(8, 36, C.cmd_open, 1), [])                   # 이어지면 팔았다 사지 않는다
        self.run_at(15, 20, C.cmd_close)
        self.run_at(8, 36, C.cmd_open, 1)
        self.run_at(15, 20, C.cmd_close)
        self.run_at(8, 36, C.cmd_open, 1)
        self.assertEqual(self.b.now.weekday(), 4)
        self.assertEqual(self.run_at(15, 20, C.cmd_close), [("SELL", C.B, "DAY", "LIMIT")])
        self.match_account()

    def test_running_twice_sends_once(self):
        self.run_at(8, 36, C.cmd_open)
        self.assertEqual(self.run_at(8, 40, C.cmd_open), [])
        self.run_at(15, 20, C.cmd_close)
        self.assertEqual(self.run_at(15, 22, C.cmd_close), [])

    def test_lost_reply_is_found_not_resent(self):
        self.b.reply = "lost"
        self.run_at(8, 36, C.cmd_open)
        self.assertEqual(self.run_at(8, 40, C.cmd_open), [])
        self.b.reply = None
        self.run_at(15, 20, C.cmd_close)
        self.match_account()

    def test_one_lost_reply_is_recovered_at_once(self):
        self.b.reply = "once"
        self.run_at(8, 36, C.cmd_open)
        self.assertTrue(all(p.get("oid") for p in C.load()["pending"].values()))
        self.b.reply = "opposite"
        self.run_at(15, 20, C.cmd_close)
        self.assertEqual(C.load()["pending"], {})                                 # 반대 주문 때문에 거절된 것은 바로 지운다
        self.match_account()

    def test_duplicate_answer_after_lost_reply_is_not_a_rejection(self):
        self.b.reply = "dup"
        self.run_at(8, 36, C.cmd_open)
        self.assertEqual(len(C.load()["pending"]), 3)
        self.b.reply = None
        self.run_at(15, 20, C.cmd_close)
        self.match_account()

    def test_split_over_weekend_and_hidden_shares(self):
        self.run_at(8, 36, C.cmd_open)
        self.run_at(15, 20, C.cmd_close)
        q = C.load()["pos"]["Q"][S1]["q"]
        self.b.open[S1] = self.b.close[S1] = 10000
        self.b.hold[S1] = 0                                                       # 새 주식이 들어오기 전
        for d in (4, 1, 1):                                                       # 금요일을 건너뛴 사흘
            self.run_at(8, 36, C.cmd_open, d)
            self.run_at(15, 20, C.cmd_close)
        x = C.load()["pos"]["Q"][S1]
        self.assertEqual((x["q"], x["stop"]), (q, True))

    def test_owner_sold_bot_shares(self):
        self.run_at(8, 36, C.cmd_open)
        self.run_at(15, 20, C.cmd_close)
        self.b.hold[S2] = 0
        self.run_at(8, 36, C.cmd_open, 1)
        self.assertIn(S2, C.load()["pos"]["Q"])                                   # 하루는 기다린다
        self.run_at(8, 36, C.cmd_open, 1)
        self.assertNotIn(S2, C.load()["pos"]["Q"])

    def test_split_is_left_for_owner(self):
        self.run_at(8, 36, C.cmd_open)
        self.run_at(15, 20, C.cmd_close)
        q = self.b.hold[S1]
        self.b.open[S1] = self.b.close[S1] = 10000                                # 2주가 1주로
        self.b.hold[S1] = q // 2 + 50                                             # 50주는 주인 것
        self.sig["red"] = [S1]
        self.assertNotIn(S1, {x[1] for x in self.run_at(8, 36, C.cmd_open, 1)})
        with redirect_stdout(io.StringIO()):
            C.cmd_fix(S1, str(q // 2))
        self.run_at(15, 20, C.cmd_close)
        self.assertIn(S1, {x[1] for x in self.run_at(8, 36, C.cmd_open, 1)})
        self.b.now = self.b.day(9, 5)
        self.b.match()
        self.assertEqual(self.b.hold[S1], 50)

    def test_order_without_an_end_stops_the_bot(self):
        self.run_at(8, 36, C.cmd_open)
        for o in self.b.orders.values():
            o["status"] = "SOMETHING_NEW"
        self.run_at(8, 36, C.cmd_open, 1)
        self.assertFalse(C.load()["paused"])
        self.run_at(8, 37, C.cmd_open, 3)
        self.assertTrue(C.load()["paused"])

    def test_slippage_stops_day_night(self):
        c, notes = C.load(), []
        p = {"s": "B", "sym": C.B, "side": "BUY", "phase": "c", "day": "2027-01-04"}
        for _ in range(20):
            C.slipped(c, p, 81000 * 1.0004, notes)
        self.assertFalse(c.get("b_off"))
        for _ in range(20):
            C.slipped(c, p, 81000 * 1.001, notes)
        self.assertTrue(c["b_off"])
        C.save(c)
        self.assertEqual(self.run_at(15, 20, C.cmd_close), [])

    def test_month_waits_when_trading_status_is_unknown(self):
        with patch.object(T, "frozen_stocks", lambda s: None):
            self.run_at(8, 36, C.cmd_open)
        self.assertIsNone(C.load()["month"])

    def test_rejected_and_unfilled_orders_leave_no_trace(self):
        self.b.reply = "reject"
        self.run_at(8, 36, C.cmd_open)
        c = C.load()
        self.assertEqual((c["pending"], any(c["pos"].values())), ({}, False))
        self.b.reply, self.b.fill = None, False
        self.assertTrue(self.run_at(15, 20, C.cmd_close))
        self.assertEqual({o["status"] for o in self.b.orders.values()}, {"CANCELED"})   # 시간외로 넘어가지 않게 취소
        self.assertEqual(C.load()["pending"], {})
        self.match_account()

    def test_never_touches_owner_shares(self):
        self.b.hold = {KEP: 100}
        self.sig["list"] = [KEP, S1]
        self.run_at(8, 36, C.cmd_open)
        self.b.hold[C.K] = self.b.hold.get(C.K, 0)
        self.run_at(15, 20, C.cmd_close)
        self.b.hold[C.K] += 7                                                     # 주인이 따로 산 KODEX200
        self.sig.update(k=False, red=[KEP])
        self.run_at(8, 36, C.cmd_open, 1)
        self.run_at(15, 20, C.cmd_close)
        self.assertEqual((self.b.hold[KEP], self.b.hold[C.K]), (100, 7))

    def test_old_bot_leaves_combo_stocks_alone(self):
        self.run_at(8, 36, C.cmd_open)
        self.assertEqual(T.combo_symbols(), {C.K, S1, S2})
        self.assertTrue(T.combo_live())
        C.save(C.fresh("paper", 10_000_000))
        self.assertEqual((T.combo_symbols(), T.combo_live()), (set(), False))

    def test_take_profit_and_warning_and_summer(self):
        self.run_at(8, 36, C.cmd_open)
        self.run_at(15, 20, C.cmd_close)
        self.b.close[S1], self.sig["red"] = 6000, [S2]
        o = self.run_at(8, 36, C.cmd_open, 1)
        self.assertEqual({x[1] for x in o if x[0] == "SELL"}, {C.B, S1, S2})
        self.run_at(15, 20, C.cmd_close)
        self.assertFalse({S1, S2} & {x[1] for x in self.run_at(8, 36, C.cmd_open, 1)})   # 이번 달엔 다시 안 산다
        self.sig["red"] = []
        self.b.now = dt.datetime(2027, 5, 3, 8, 36, tzinfo=T.KST)
        self.assertFalse({S1, S2} & {x[1] for x in self.run_at(8, 36, C.cmd_open)})
        self.match_account()

    def test_late_signal_only_ends_the_night(self):
        self.run_at(8, 36, C.cmd_open)
        self.run_at(15, 20, C.cmd_close)
        self.sig = None
        self.assertEqual(self.run_at(8, 36, C.cmd_open, 1), [("SELL", C.B, "OPG", "MARKET")])

    def test_holiday_pause_and_exit(self):
        self.b.closed = True
        self.assertEqual(self.run_at(8, 36, C.cmd_open), [])
        self.b.closed = False
        self.run_at(8, 36, C.cmd_open)
        self.run_at(15, 20, C.cmd_close)
        c = C.load()
        C.save({**c, "paused": True})
        self.assertEqual(self.run_at(8, 36, C.cmd_open, 1), [])
        C.save({**c, "exit": True})
        self.run_at(8, 36, C.cmd_open)
        self.assertEqual(self.run_at(15, 20, C.cmd_close), [])
        self.run_at(8, 36, C.cmd_open, 1)
        self.assertTrue(C.load()["paused"])
        self.assertFalse(any(self.b.hold.values()))

    def test_paper_sends_nothing(self):
        C.save(C.fresh("paper", 10_000_000))
        self.assertEqual(self.run_at(8, 36, C.cmd_open) + self.run_at(15, 20, C.cmd_close), [])
        c = C.load()
        self.assertEqual(c["pos"]["K"][C.K]["avg"], 50000)
        self.assertEqual(c["pos"]["B"][C.B]["avg"], 81000)


if __name__ == "__main__":
    unittest.main()
