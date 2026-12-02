"""팩터 계절성 비교. 11월~다음 해 10월이 끝난 시즌만 포함한다."""
import argparse
import json
import math

import numpy as np
import pandas as pd

from backtest import smallcap as S, smallcap_app as A

OUT = A.OUT.parent / "seasonality"
VERSION = 1


def complete_window(dates):
    months = {}
    for i, date in enumerate(dates):
        months.setdefault(date[:6], i)
    starts = [i for month, i in months.items() if month.endswith("11") and dates[i] >= S.START]
    if len(starts) < 2:
        raise ValueError("완료된 11월~10월 시즌이 없습니다.")
    ends = [i - 1 for i in starts[1:]]
    years = [int(dates[i][:4]) for i in starts[:-1]]
    for year, end in zip(years, ends):
        if dates[end][:6] != f"{year+1}10" or any(
            f"{year + (month < 11)}{month:02}" not in months for month in range(1, 13)
        ):
            raise ValueError(f"{year}년 시즌의 월별 시세가 불완전합니다.")
    return starts[0], ends, years


def schedules(dates, freq, first, stop):
    regular = {i for i in S.reb_days(dates, freq) if first <= i < stop}
    regular.add(first)  # 두 계좌 모두 첫 11월 시가에 같은 원금으로 개시
    winter = {i for i in regular if not "05" <= dates[i][4:6] <= "10"}
    winter.update(i for i in range(first, stop)
                  if dates[i][4:6] == "11" and dates[i-1][:6] != dates[i][:6])
    return sorted(regular), sorted(winter)


def metrics(curve, offsets):
    final = curve[offsets]
    previous = np.r_[1., final[:-1]]
    peak = np.maximum(1., np.maximum.accumulate(curve))
    return {
        "cagr": round(float(final[-1] ** (1 / len(final)) - 1) * 100, 3),
        "dd": round(float(np.min(curve / peak - 1)) * 100, 3),
        "returns": [round(float(r) * 100, 5) for r in final / previous - 1],
    }


def compare(baseline, winter, offsets):
    a, w = metrics(baseline, offsets), metrics(winter, offsets)
    diff = np.asarray(w["returns"]) - a["returns"]
    wins, n = int((diff > 0).sum()), int(np.count_nonzero(diff))
    p = min(1., 2 * sum(math.comb(n, k) for k in range(min(wins, n-wins)+1)) / 2**n) if n else None
    return {"all": a, "winter": w, "wins": wins, "ties": len(diff)-n,
            "p": round(p, 5) if p is not None else None}


def group(m, F, band, red):
    strats, freqs = A.band_cfg(band)
    first, ends, years = complete_window(m["dates"])
    offsets = np.asarray(ends) - first
    stop = ends[-1] + 1
    days = {freq: schedules(m["dates"], freq, first, stop) for freq in freqs}
    rankings = A.rank_days(m, F, strats, {i for pair in days.values() for part in pair for i in part}, red)
    rows = {}
    for freq, (ordinary, seasonal) in days.items():
        for risk in A.RISKS:
            targets = {s: {i: ranks[s] for (i, rk), ranks in rankings.items() if rk == risk} for s in strats}
            for n in A.NS:
                for tp in (0, 10, 20, 30):
                    shared = dict(close_tp=tp/100, red=red, stop=stop)
                    # 7전략 동일비중은 기존 팩터 탭처럼 최초에만 일곱 계좌로 균등 배분.
                    combined = np.zeros((2, stop-first))
                    for s in strats:
                        pair = []
                        for winter, rd in ((False, ordinary), (True, seasonal)):
                            sim = S.simulate(m, F, s, freq, n, targets=targets[s], rebalance_days=rd,
                                             winter=winter, **shared)
                            pair.append(sim["curve"].to_numpy())
                        if s in A.COMBO:
                            combined += pair
                        rows[f"{freq}/{n}/{risk}/{int(red)}/{tp}/{s}"] = compare(*pair, offsets)
                    rows[f"{freq}/{n}/{risk}/{int(red)}/{tp}/99"] = compare(*(combined / len(A.COMBO)), offsets)
    return rows


def load_market():
    S.SLIP = .005
    m = S.load()
    m["cumidx"] = (1 + m["ret"]).cumprod()
    F = S.fundamentals(m)
    m["risk"] = S.risk_matrix(m)
    m["listing_state"] = A.listing_risk.build(S.STORE, m["dates"], m["codes"], m["dates"][-1])
    m["tradable"] = (m["intra"].notna() & m["gap"].notna() & (m["val"] > 0)).to_numpy()
    return m, F


def save_band(m, band, rows):
    first, ends, years = complete_window(m["dates"])
    data = {"version": VERSION, "band": band, "start": A.ymd(m["dates"][first]),
            "end": A.ymd(m["dates"][ends[-1]]), "years": years, "rows": rows}
    OUT.mkdir(exist_ok=True)
    path = OUT / f"{band}.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
    tmp.replace(path)
    print(f"{band}: {len(rows)}개 조합, {data['end']}까지", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="완료된 시즌도 다시 계산")
    args = parser.parse_args()
    last = max(pd.read_parquet(max(S.STORE.glob("krx/[0-9]*.parquet")), columns=["date"]).date.astype(str))
    last_year = int(last[:4]) if last[4:6] >= "11" else int(last[:4]) - 1
    needed = []
    for band, *_ in A.BANDS:
        path = OUT / f"{band}.json"
        old = json.loads(path.read_text()) if path.exists() and not args.force else {}
        if old.get("version") != VERSION or not old.get("end", "").startswith(f"{last_year}-10-"):
            needed.append(band)
    if needed:
        m, F = load_market()
        for band in needed:
            save_band(m, band, group(m, F, band, False) | group(m, F, band, True))


if __name__ == "__main__":
    main()
