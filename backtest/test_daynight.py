import datetime as dt
import unittest

from backtest import daynight as N

D = dt.date
C = N.cost


def bar(d, o, c):
    return {"d": d, "o": float(o), "c": float(c)}


class DayNight(unittest.TestCase):
    def test_us_move_uses_only_closes_known_before_open(self):
        us = [(D(2027, 1, 4), 100.), (D(2027, 1, 5), 99.), (D(2027, 1, 6), 98.01), (D(2027, 1, 7), 200.)]
        mv = N.us_moves([D(2027, 1, 5), D(2027, 1, 6), D(2027, 1, 7)], us)
        self.assertIsNone(mv[0])
        self.assertAlmostEqual(mv[1], -.01)                    # 1/6 아침에는 미국 1/5 종가까지만 안다
        self.assertAlmostEqual(mv[2], -.01)                    # 1/7 당일 미국 종가(200)는 보지 않는다

    def test_us_sessions_over_korean_holiday_are_summed_and_us_holiday_is_zero(self):
        us = [(D(2027, 1, 4), 100.), (D(2027, 1, 5), 99.), (D(2027, 1, 6), 98.)]
        mv = N.us_moves([D(2027, 1, 5), D(2027, 1, 7), D(2027, 1, 8)], us)
        self.assertAlmostEqual(mv[1], -.02)
        self.assertEqual(mv[2], 0)

    def test_night_and_day_chain_without_extra_trades(self):
        b = [bar(D(2027, 1, 5), 100000, 100000), bar(D(2027, 1, 6), 101000, 102010)]
        r = N.run(b, [0., -.01], D(2027, 1, 1), True)
        # 1/5 종가 매수 → 1/6 시가에 팔지 않고 낮까지 보유 → 밤에도 보유
        self.assertEqual(r["trades"], 1)
        self.assertAlmostEqual(r["v"], (1 - C(100000)) * 1.01 * 1.01)
        self.assertTrue(r["held"])

    def test_night_sold_at_open_when_us_did_not_fall(self):
        b = [bar(D(2027, 1, 5), 100000, 100000), bar(D(2027, 1, 6), 101000, 50000)]
        r = N.run(b, [0., 0.], D(2027, 1, 1), True)
        self.assertEqual(r["trades"], 3)
        self.assertAlmostEqual(r["v"], (1 - C(100000)) * 1.01 * (1 - C(101000)) * (1 - C(50000)))
        self.assertIsNone(r["log"][1]["day"])

    def test_friday_night_is_cash(self):
        b = [bar(D(2027, 1, 8), 100000, 100000), bar(D(2027, 1, 11), 200000, 200000)]
        r = N.run(b[:1], [0.], D(2027, 1, 1), True)
        self.assertFalse(r["held"])
        self.assertIsNone(N.run(b, [0., 0.], D(2027, 1, 1), True)["log"][1]["night"])

    def test_day_only_buys_open_sells_close(self):
        b = [bar(D(2027, 1, 5), 100000, 102000), bar(D(2027, 1, 6), 100000, 90000)]
        r = N.run(b, [-.0051, -.005], D(2027, 1, 1), False)    # 정확히 -0.5%는 매매 안 함
        self.assertEqual(r["trades"], 2)
        self.assertAlmostEqual(r["v"], (1 - C(100000)) * 1.02 * (1 - C(102000)))
        self.assertEqual(r["wins"]["day"], [1, 1])

    def test_start_date_and_message(self):
        us = [(D(2026, 12, 29), 100.), (D(2026, 12, 31), 98.), (D(2027, 1, 4), 98.)]
        b = [bar(D(2026, 12, 30), 90000, 90000)]
        J = N.build(b, us, D(2027, 1, 1), None)
        self.assertIsNone(J["start"])
        self.assertIsNone(N.message(J, None))
        b += [bar(D(2027, 1, 4), 100000, 101000), bar(D(2027, 1, 5), 101000, 101000)]
        J = N.build(b, us, D(2027, 1, 1), None)
        self.assertEqual(J["start"], "2027-01-04")
        self.assertIsNone(J["acc"][0]["log"][0]["night"])      # 시작 전날 밤은 들고 있지 않음
        self.assertAlmostEqual(J["acc"][0]["log"][0]["day"], .01)
        self.assertAlmostEqual(J["hold"]["v"], 1.01)
        t, m = N.message(J, "2027-01-04")
        self.assertIn("1/5(화)", t)
        self.assertIn("낮은 쉼", m)
        self.assertIsNone(N.message(J, "2027-01-05"))


if __name__ == "__main__":
    unittest.main()
