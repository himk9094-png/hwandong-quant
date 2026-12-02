"""전체 기간 연복리와 완료된 11월~10월 시즌별 승패를 계산한다."""
import argparse
import json
import math
import subprocess
import sys
from dataclasses import dataclass

import numpy as np
import pandas as pd

from backtest import smallcap as S

VERSION = 2


@dataclass
class Period:
    first: int
    years: list
    starts: np.ndarray
    ends: np.ndarray
    marks: list
    labels: list


def period(dates, first):
    # On a November opening the preceding close is the base for that whole season.
    months = {}
    for i in range(first, len(dates)):
        months.setdefault(dates[i][:6], i)
    years, starts, ends = [], [], []
    for month, i in months.items():
        if month[4:] != "11" or (i > 0 and dates[i-1][:6] == month):
            continue
        year = int(month[:4])
        next_nov = months.get(f"{year+1}11")
        if next_nov is None:
            continue
        if any(f"{year+(m < 11)}{m:02}" not in months for m in range(1, 13)):
            raise ValueError(f"{year}년 시즌의 월별 시세가 불완전합니다.")
        years.append(year)
        starts.append(i-first-1)
        ends.append(next_nov-first-1)
    marks = sorted({i for i in starts+ends+[len(dates)-first-1] if i >= 0})
    return Period(first, years, np.array(starts, dtype=int), np.array(ends, dtype=int), marks,
                  [dates[first]] + [dates[first+i] for i in marks])


def winter_schedule(dates, regular):
    first = regular[0]
    entries = {i for i in regular if not "05" <= dates[i][4:6] <= "10"}
    entries.update(i for i in range(first+1, len(dates)) if dates[i][4:6] == "11" and dates[i-1][:6] != dates[i][:6])
    # Keep a common valuation origin, even if the first session falls in a cash month.
    return sorted(entries | {first})


def sample(curve, periods):
    nav = curve.to_numpy()
    previous = np.where(periods.starts < 0, 1., nav[periods.starts])
    returns = nav[periods.ends] / previous - 1
    return {"returns": np.round(100 * returns, 5).tolist(),
            "c": [1.] + np.round(nav[periods.marks], 5).tolist()}


def compare(annual, winter, periods):
    a, w = sample(annual, periods), sample(winter, periods)
    elapsed = (winter.index[-1] - winter.index[0]).days / 365.25
    w["cagr"] = round(float(winter.iloc[-1] ** (1 / elapsed) - 1) * 100, 1)
    w["dd"] = round(float((winter / winter.cummax() - 1).min()) * 100, 0)
    diff = np.asarray(w["returns"]) - a["returns"]
    wins, n = int((diff > 0).sum()), int(np.count_nonzero(diff))
    p = min(1., 2 * sum(math.comb(n, k) for k in range(min(wins, n-wins)+1)) / 2**n) if n else None
    return {"all": a, "winter": w, "wins": wins, "ties": len(diff)-n,
            "p": round(p, 5) if p is not None else None}


def save_band(folder, band, periods, rows):
    folder.mkdir(exist_ok=True)
    labels = [pd.Timestamp(d).date().isoformat() for d in periods.labels]
    data = {"version": VERSION, "band": band, "start": labels[0], "end": labels[-1],
            "marks": labels, "years": periods.years, "rows": rows}
    path = folder / f"{band}.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
    tmp.replace(path)


def main():
    # Retain the standalone command; both tabs must always publish the same data vintage.
    from backtest.smallcap_app import BANDS, OUT
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    latest = max(pd.read_parquet(max(S.STORE.glob("krx/[0-9]*.parquet")), columns=["date"]).date.astype(str))
    if not args.force and OUT.exists():
        grid = json.loads(OUT.read_text())
        end = grid.get("grid_asof", grid["asof"])
        if end == pd.Timestamp(latest).date().isoformat():
            for band, *_ in BANDS:
                path = OUT.parent / "seasonality" / f"{band}.json"
                data = json.loads(path.read_text()) if path.exists() else {}
                if data.get("version") != VERSION or data.get("end") != end:
                    break
            else:
                return
    subprocess.run([sys.executable, "-m", "backtest.smallcap_app", "--no-alert"], check=True)


if __name__ == "__main__":
    main()
