import unittest

import numpy as np
import pandas as pd

from backtest import seasonality as G
from backtest import smallcap as S


class FactorSeasonalityTest(unittest.TestCase):
    def test_only_finished_november_to_october_cycles(self):
        dates = pd.bdate_range("2016-03-01", "2018-12-03").strftime("%Y%m%d").tolist()
        start, ends, years = G.complete_window(dates)
        self.assertEqual((dates[start], [dates[i] for i in ends], years),
                         ("20161101", ["20171031", "20181031"], [2016, 2017]))
        annual, seasonal = G.schedules(dates, "Q", start, ends[-1]+1)
        self.assertIn(start, annual)
        self.assertIn(start, seasonal)
        self.assertIn(dates.index("20171101"), seasonal)
        self.assertNotIn(dates.index("20171101"), annual)
        self.assertFalse(any("05" <= dates[i][4:6] <= "10" for i in seasonal))

    def test_first_tradable_may_open_pays_costs_and_preserves_the_overnight_gap(self):
        dates = ["20161031", "20161101", "20170428", "20170502", "20170503", "20171031"]
        def frame(values):
            return pd.DataFrame({"A": values}, index=dates)
        m = dict(dates=dates, codes=["A"], alive=frame([True]*6), ret=frame([0.]*6),
                 gap=frame([0., 0., 0., np.nan, .1, 0.]), intra=frame([0., 0., .21, np.nan, .8, 0.]),
                 tradable=np.array([[True], [True], [True], [False], [True], [True]]),
                 listing_state=np.zeros((6, 1), dtype=bool), hro=None)
        for tp in (0, .2):  # the April close take-profit and May liquidation can refer to the same shares
            sim = S.simulate(m, {}, 0, "M", 1, red=True, winter=True, rebalance_days=[1],
                             close_tp=tp, targets={1:["A"]})
            cost = S.COMM + S.SLIP
            before = 1.21 / (1+cost)
            after = before * 1.1 * (1-cost-S.sell_tax("20170503"))
            self.assertAlmostEqual(sim["curve"].iloc[2], before)
            self.assertAlmostEqual(sim["curve"].iloc[3], after)
            self.assertAlmostEqual(sim["curve"].iloc[-1], after)

    def test_initial_loss_counts_in_drawdown_and_ties_do_not_vote(self):
        a = np.array([.8, 1., 1.2, 1.2])
        w = np.array([.9, 1., 1.3, 1.3])
        p = G.compare(a, w, np.array([1, 3]))
        self.assertEqual((p["wins"], p["ties"], p["p"]), (1, 1, 1.))
        self.assertEqual((p["all"]["dd"], p["winter"]["dd"]), (-20., -10.))
        self.assertIsNone(G.compare(a, a, np.array([1, 3]))["p"])


if __name__ == "__main__":
    unittest.main()
