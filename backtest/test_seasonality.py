import unittest

import numpy as np
import pandas as pd

from backtest import seasonality as G
from backtest import smallcap as S


class FactorSeasonalityTest(unittest.TestCase):
    def test_only_finished_november_to_october_cycles(self):
        dates = pd.bdate_range("2016-03-01", "2018-12-03").strftime("%Y%m%d").tolist()
        first = dates.index("20160401")
        periods = G.period(dates, first)
        self.assertEqual((periods.labels[0], periods.labels[-1], periods.years),
                         ("20160401", "20181203", [2016, 2017]))
        self.assertEqual([dates[first+i] for i in periods.starts], ["20161031", "20171031"])
        self.assertEqual([dates[first+i] for i in periods.ends], ["20171031", "20181031"])
        annual = S.reb_days(dates, "Q")
        winter = G.winter_schedule(dates, annual)
        self.assertIn(first, winter)
        self.assertIn(dates.index("20171101"), winter)
        self.assertNotIn(dates.index("20171101"), annual)
        self.assertFalse(any("05" <= dates[i][4:6] <= "10" for i in winter))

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

    def test_close_stop_sells_at_next_tradable_open_and_waits_in_cash(self):
        dates = ["20200103", "20200106", "20200107", "20200108", "20200109"]
        def frame(values):
            return pd.DataFrame({"A": values}, index=dates)
        m = dict(dates=dates, codes=["A"], alive=frame([True]*5), ret=frame([0.]*5),
                 gap=frame([0., 0., np.nan, -.05, 0.]), intra=frame([-.09, -.02, np.nan, .5, .5]),
                 tradable=np.array([[True], [True], [False], [True], [True]]),
                 listing_state=np.zeros((5, 1), dtype=bool), hro=None)
        run = lambda sl: S.simulate(m, {}, 0, "M", 1, red=True, rebalance_days=[0], close_sl=sl, targets={0:["A"]})["curve"]
        cost = S.COMM + S.SLIP
        held = .91 * .98 / (1+cost)                       # 첫날 -9%는 그대로, 둘째 날 종가에 -10% 아래 → 정지 → 재개 시가 매도
        sold = held * .95 * (1-cost-S.sell_tax("20200108"))
        self.assertAlmostEqual(run(.1).iloc[1], held)
        self.assertAlmostEqual(run(.1).iloc[3], sold)
        self.assertAlmostEqual(run(.1).iloc[-1], sold)
        self.assertGreater(run(.3).iloc[-1], sold)        # -30%에는 안 걸려 계속 보유

    def test_partial_seasons_affect_full_cagr_but_do_not_vote(self):
        dates = pd.bdate_range("2016-04-01", "2018-12-03")
        periods = G.period(dates.strftime("%Y%m%d").tolist(), 0)
        a = pd.Series(2., index=dates)
        a.iloc[0] = 1.
        w = a.copy()
        w.loc["2017-10-30":] = 3.
        w.iloc[-1] = 4.
        p = G.compare(a, w, periods)
        years = (dates[-1]-dates[0]).days / 365.25
        self.assertEqual(p["winter"]["cagr"], round(100 * (4. ** (1 / years)-1), 1))
        self.assertEqual(p["winter"]["returns"], [50., 0.])
        self.assertEqual(p["all"]["returns"], [0., 0.])
        self.assertEqual((p["wins"], p["ties"], p["p"]), (1, 1, 1.))
        self.assertEqual(p["winter"]["c"], [1., 2., 3., 3., 4.])
        self.assertIsNone(G.compare(a, a, periods)["p"])

    def test_shared_start_even_when_history_starts_in_cash_month(self):
        dates = ["20160502", "20161101", "20161201", "20171031", "20171101"]
        def frame(values):
            return pd.DataFrame({"A": values}, index=dates)
        m = dict(dates=dates, codes=["A"], alive=frame([True]*5), ret=frame([0.]*5),
                 gap=frame([0.]*5), intra=frame([.9, .1, 0., 0., 0.]),
                 tradable=np.ones((5, 1), dtype=bool), hro=None)
        rd = G.winter_schedule(dates, [0, 2])
        sim = S.simulate(m, {}, 0, "Q", 1, cost=False, rebalance_days=rd, winter=True,
                         targets={i:["A"] for i in rd})
        self.assertEqual(sim["curve"].iloc[0], 1.)
        self.assertAlmostEqual(sim["curve"].iloc[1], 1.1)


if __name__ == "__main__":
    unittest.main()
