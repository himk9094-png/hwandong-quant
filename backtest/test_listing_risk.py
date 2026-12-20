import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from backtest import listing_risk as L

DATES = ["20261201", "20261202", "20261203", "20261204", "20261207"]
CODES = ["000010", "000020", "000030"]


def store(rows):
    d = Path(tempfile.mkdtemp())
    (d / "disc").mkdir()
    pd.DataFrame(rows, columns=["date", "stock", "name", "report", "rcept_no"]).to_parquet(d / "disc" / "I_202612.parquet")
    return d


class ListingRiskTest(unittest.TestCase):
    def test_short_halt_clears_when_the_stock_trades_again(self):
        s = store([("20261201", "000010", "a", "주권매매거래정지 (무상증자)", "1")])
        traded = np.ones((len(DATES), len(CODES)), dtype=bool)
        traded[1, 0] = False                      # 12/2 하루 정지
        old = L.build(s, DATES, CODES, DATES[-1], warn=False)
        new = L.build(s, DATES, CODES, DATES[-1], traded=traded, warn=False)
        self.assertTrue((old[1:, 0] & 2).all())   # 해제 공시가 없으면 영영 정지로 남던 문제
        self.assertEqual([int(x & 2) for x in new[:, 0]], [0, 0, 2, 0, 0, 0])   # 거래 없던 12/2 다음 날만

    def test_warning_disclosures_flag_one_year_and_skip_cancellations(self):
        s = store([("20261202", "000020", "b", "불성실공시법인지정예고 (공시불이행)", "1"),
                   ("20261202", "000030", "c", "불성실공시법인지정예고취소", "2"),
                   ("20261203", "000010", "a", "횡령ㆍ배임혐의발생", "3")])
        w = L.warnings(s, DATES, CODES, DATES[-1])
        self.assertEqual(w[:, 1].tolist(), [False, False, True, True, True, True])   # 다음 거래일부터
        self.assertFalse(w[:, 2].any())
        self.assertTrue(w[-1, 0])
        self.assertFalse(L.warnings(s, DATES, CODES, DATES[-1], since="20261203")[:, 1].any())
        self.assertTrue((L.build(s, DATES, CODES, DATES[-1])[3:, 1] & 4).all())

    def test_guard_penny_and_kosdaq_cap_floor_by_date(self):
        dates = ["20261229", "20261230"]
        idx = pd.Index(dates)
        m = {"dates": dates,
             "close": pd.DataFrame([[900, 5000, 5000], [900, 5000, 5000]], index=idx, columns=CODES),
             "mcap": pd.DataFrame([[500e8, 250e8, 250e8], [500e8, 250e8, 250e8]], index=idx, columns=CODES),
             "kospi": pd.DataFrame([[False, False, True], [False, False, True]], index=idx, columns=CODES)}
        g = L.guard(m, "20270104")
        self.assertEqual(g[1].tolist(), [1, 0, 0])          # 2026: 코스닥 200억 기준 → 250억은 통과, 900원은 막음
        self.assertEqual(g[2].tolist(), [1, 2, 0])          # 2027.1.1~: 코스닥 300억 → 250억 막음, 코스피는 시총 기준 안 봄
        self.assertEqual(L.cap_floor("20260630"), 150e8)


if __name__ == "__main__":
    unittest.main()
