import datetime as dt
import unittest

import numpy as np
import pandas as pd

from backtest import cycle as C


def fake(n=803):
    ix = pd.date_range("1960-01-01", periods=n, freq="MS")
    t = np.arange(n)
    return pd.DataFrame({k: 100 * np.exp(.6 * np.sin(2 * np.pi * (t + 7 * i) / 84)) for i, k in enumerate(C.ALL)}, index=ix)


class CycleTest(unittest.TestCase):
    def test_turns_alternate_and_find_known_cycle(self):
        t, _ = C.turns(fake()["금"], .5, 1 / 3)
        self.assertTrue(all(a[0] != b[0] for a, b in zip(t, t[1:])))
        low = [z[1] for z in t if z[0] == "저"]
        self.assertTrue(all(C.months(a, b) == 84 for a, b in zip(low[1:], low[2:])))

    def test_ratio_does_not_use_later_prices(self):
        p = fake()
        cut = p.iloc[:500]
        pd.testing.assert_frame_equal(C.ratio(p).iloc[:500], C.ratio(cut))

    def test_forward_buys_the_month_after_the_signal(self):
        p = pd.DataFrame({"x": [1., 2., 4., 8., 16.]})
        self.assertAlmostEqual(C.forward(p, 2)["x"].iloc[0], np.log(8 / 2))
        self.assertTrue(C.forward(p, 2)["x"].iloc[-3:].isna().all())

    def test_zone_edges(self):
        self.assertEqual([int(np.digitize(v, C.EDGE[1:-1])) for v in (.69, .7, .89, .9, 1.2, 1.6)], [0, 1, 1, 2, 3, 4])

    def test_build_survives_missing_etf_and_gives_buy_line(self):
        def boom(code):
            raise OSError("offline")
        p = fake()
        j = C.build(p, fetch=boom)
        x = j["items"][0]
        self.assertEqual(len(j["items"]), len(C.SHOW))
        self.assertIsNone(x["etf"]["gap"])
        self.assertAlmostEqual(x["buy"] / (p["금"].iloc[-120:].mean() * .9), 1, places=2)
        self.assertGreater(j["zones"][0]["y3"]["r"], j["zones"][4]["y3"]["r"])

    def test_etf_gap(self):
        ix = pd.date_range("2020-01-01", periods=61, freq="MS")
        spot = pd.DataFrame({"a": np.linspace(1, 1, 61) * 1.10 ** (np.arange(61) / 12)}, index=ix)
        etf = pd.Series(1.04 ** (np.arange(61) / 12), ix)
        g = C.etf_gap(etf, spot)
        self.assertEqual((g["etf"], g["spot"]), (4.0, 10.0))

    def test_bad_files_are_rejected(self):
        p = fake()
        C.check(p, dt.date(2027, 1, 1))
        with self.assertRaises(ValueError):
            C.check(p, dt.date(2027, 9, 1))
        with self.assertRaises(ValueError):
            C.check(p.iloc[:300], dt.date(1985, 1, 1))
        q = p.copy()
        q.iloc[-1, 0] = np.nan
        with self.assertRaises(ValueError):
            C.check(q, dt.date(2027, 1, 1))


if __name__ == "__main__":
    unittest.main()
