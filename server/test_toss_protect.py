"""한국전력처럼 봇이 절대 팔지 않는 종목: 어떤 경로로도 매도 주문이 나가지 않는지 본다."""
import datetime as dt
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from server import toss

KEP, OTHER = "015760", "000001"
NOW = dt.datetime(2027, 1, 4, 8, 35, tzinfo=toss.KST)


def held(sym, avg=10000, last=15000, qty=10):
    return {"symbol": sym, "name": sym, "quantity": str(qty), "averagePurchasePrice": str(avg), "lastPrice": str(last),
            "profitLoss": {"rate": "0.5"}, "marketCountry": "KR", "currency": "KRW"}


def cond(oid, sym, tag):
    return {"conditionalOrderId": oid, "symbol": sym, "type": "SINGLE", "quantity": "10", "clientOrderId": tag,
            "first": {"orderSide": "SELL", "triggerPrice": "12000", "orderPrice": "12000"}}


class ProtectTest(unittest.TestCase):
    def setUp(self):
        with patch("builtins.open", side_effect=FileNotFoundError):
            self.c = toss.cfg()
        self.c.update(mode="live", buy=False)
        self.hs, self.conds, self.sent = [held(KEP), held(OTHER)], [], []
        for name, value in dict(cfg=self.c, account="test", now_kst=NOW, save=None, notify=None, log=None).items():
            self.stub(name, return_value=value)
        self.stub("holdings", side_effect=lambda c: self.hs)
        self.stub("open_conds", side_effect=lambda c: self.conds)
        self.stub("orders", return_value=[])
        self.stub("day_price", return_value=99999)
        self.stub("call", side_effect=self.broker)
        p = patch.object(toss.time, "sleep")
        p.start()
        self.addCleanup(p.stop)

    def stub(self, name, **kw):
        p = patch.object(toss, name, **kw)
        p.start()
        self.addCleanup(p.stop)

    def broker(self, method, path, params=None, body=None, acct=None, **_):
        self.sent.append((method, path, body))
        return 200, {"result": {"orderId": "x"}}

    def tp(self):
        with redirect_stdout(io.StringIO()):
            toss.cmd_tp(quiet=True)

    def sells(self):
        return [b["symbol"] for m, _, b in self.sent if m == "POST"]

    def test_take_profit_skips_protected_even_when_all_stocks_are_managed(self):
        self.c["all_kr"] = True
        self.tp()
        self.assertEqual(self.sells(), [OTHER])       # 다른 종목 규칙은 그대로

    def test_old_bot_order_is_cancelled_and_own_order_is_kept(self):
        for aplan in (False, True):
            with self.subTest(aplan=aplan):
                self.sent.clear()
                if aplan:
                    self.c["aplan"] = {"start": NOW.isoformat(), "positions": {}, "partial": {}, "done": {}}
                self.conds = [cond("bot", KEP, toss.TAG + KEP), cond("mine", KEP, "")]
                self.tp()
                gone = [p for m, p, _ in self.sent if m == "DELETE"]
                self.assertEqual(gone, ["/api/v1/conditional-orders/bot"])
                self.assertNotIn(KEP, self.sells())

    def test_rotation_risk_and_take_profit_never_sell_protected(self):
        self.c.update(sq=[KEP, OTHER], symbols=[KEP, OTHER], targets=["NEW"], reb="2027-01")
        hs = {h["symbol"]: h for h in self.hs}
        toss.queue_open_exits(self.c, hs, "2026-12-30", {KEP, OTHER}, True, [])
        self.assertEqual(self.c["exit"], [OTHER])
        self.c["exit"], self.c["trim"] = [KEP, OTHER], {KEP: 3}        # 옛 설정에 이미 들어 있더라도
        toss.send_exits(self.c, hs, "test", True, [])
        self.assertEqual(self.sells(), [OTHER])

    def test_monthly_swap_does_not_queue_protected(self):
        self.c.update(sq=[KEP, OTHER], symbols=[KEP, OTHER])
        hs = {h["symbol"]: h for h in self.hs}
        toss.rebalance(self.c, hs, "2026-12-30", [], (["NEW"], {}, "2026-12-30", set()))
        self.assertEqual(self.c["exit"], [OTHER])


class SavedStateTest(unittest.TestCase):
    def test_leftover_sell_marks_are_dropped_on_load(self):
        old = {"plan_v": 3, "exit": [KEP, OTHER], "trim": {KEP: 3, OTHER: 1}, "close_exits": {KEP: "red", OTHER: "red"}}
        with patch("builtins.open", return_value=io.StringIO(json.dumps(old))):
            c = toss.cfg()
        self.assertEqual((c["exit"], c["trim"], c["close_exits"]), ([OTHER], {OTHER: 1}, {OTHER: "red"}))


class LastGateTest(unittest.TestCase):
    def test_http_layer_refuses_any_protected_sell(self):
        bad = [("/api/v1/orders", {"symbol": KEP, "side": "SELL"}), ("/api/v1/conditional-orders", cond("a", KEP, "x")),
               ("/api/v1/conditional-orders", {"symbol": KEP, "type": "OTO", "first": {"orderSide": "BUY"}, "second": {"orderSide": "SELL"}}),
               ("/api/v1/orders", {"symbol": KEP})]
        with patch.object(toss.urllib.request, "urlopen") as net:
            for path, body in bad:
                code, j = toss.call("POST", path, body=body, acct="test")
                self.assertEqual(code, 403)
                self.assertIn("never-sell", json.dumps(j))
            net.assert_not_called()

    def test_other_orders_pass(self):
        for method, body in (("POST", {"symbol": OTHER, "side": "SELL"}), ("POST", {"symbol": KEP, "side": "BUY"}),
                             ("DELETE", None), ("GET", None), ("POST", None)):
            self.assertFalse(toss.sells_protected(method, body))


if __name__ == "__main__":
    unittest.main()
