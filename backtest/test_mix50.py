"""python -m unittest backtest.test_mix50"""
import unittest

import numpy as np

from backtest import mix50 as M


def J(**k):
    return {"log": [{"d": "2027-01-04"}, {"d": "2027-01-05"}], "ev": [], "v": {"mix": 1.02, "k200": 0.99}, "pot": [0.52, 0.5], **k}


class T(unittest.TestCase):
    def test_monthly_split(self):
        d = ["20270104", "20270105", "20270201", "20270202"]
        out = M.mix(d, np.array([1.1, 1.2, 1.2, 1.32]), np.array([1.0, 0.8, 0.8, 0.8]))
        self.assertAlmostEqual(out[1][0], 0.6 + 0.4)                       # 첫 달: 0.5×1.2 + 0.5×0.8
        t = 1.0 - 0.1 * M.MOVE                                             # 2월 첫날: 0.1을 옮기고 비용
        self.assertAlmostEqual(out[2][1], t / 2)
        self.assertAlmostEqual(out[3][0], t / 2 * 1.1 + t / 2)

    def test_coin_value_at_3pm(self):
        c = M.cut("20270104")
        eq = [[c - 7200_000 - 1, 1.01], [c - 1, 1.02], [c + 7200_000 - 1, 1.5]]
        self.assertEqual(list(M.at_close(eq, ["20261230", "20270104"])), [1.0, 1.02])
        self.assertEqual(list(M.at_close([], ["20270104"])), [1.0])

    def test_first_day(self):
        self.assertEqual(M.next_day("20270101"), "20270104")
        self.assertEqual(M.next_day("20270104"), "20270104")

    def test_message(self):
        self.assertIsNone(M.message(J(), "2027-01-05"))                    # 새 거래일 없음
        self.assertIsNone(M.message(J(), "2027-01-04"))                    # 화요일, 매매 없음
        fri = J(log=[{"d": "2027-01-08"}])
        self.assertIn("50:50", M.message(fri, "2027-01-07")[0])            # 금요일 요약
        t, b = M.message(J(ev=[{"d": "2027-01-05", "a": "sell", "n": "가", "g": 0.21, "why": "익절"}, {"d": "2027-01-05", "a": "coin", "k": "add", "px": 1700, "n": 2, "g": None},
                               {"d": "2027-01-06", "a": "buy", "n": "나"}]), "2027-01-04")
        self.assertIn("익절: 가 +21.0%", b)
        self.assertIn("이더 2차 매수 · $1,700", b)
        self.assertNotIn("나", b.split("\n")[0])
        self.assertIn("+2.0%", t)

    def test_stat(self):
        s = M.stat(["20260101", "20270101"], [0.8, 1.2])
        self.assertAlmostEqual(s["mdd"], -20)
        self.assertAlmostEqual(s["cagr"], 20, delta=0.1)


if __name__ == "__main__":
    unittest.main()
