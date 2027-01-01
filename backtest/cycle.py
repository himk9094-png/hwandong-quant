"""원자재 몇 년 주기 화면 자료(docs/cycle.json). 자동매매와 무관한 참고 화면이다.
가격 = 세계은행 월평균(Pink Sheet, 1960~, CC BY 4.0), ETF가 현물을 못 따라간 정도 = 네이버 월평균.

  python -m backtest.cycle                       # 내려받아 계산
  python -m backtest.cycle --file cmo.xlsx       # 받아 둔 파일로 계산

"몇 년마다"라는 고정 주기는 확인되지 않았다(17개 중 1개만 p<0.05). 통한 것은 가격이 10년 평균보다 싼가 비싼가다.
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent.parent / "docs" / "cycle.json"
PAGE = "https://www.worldbank.org/en/research/commodity-markets"
LINK = re.compile(r"https://thedocs\.worldbank\.org/[\w./-]+/CMO-Historical-Data-Monthly\.xlsx")
UA = {"User-Agent": "Mozilla/5.0"}
# 통계에 쓰는 17개. 값 = (세계은행 이름, 시작). 정부나 생산자가 가격을 정해 1년 내내 거의 그대로이던 때는 뺀다
# (천연가스는 미국 가격 규제가 풀리고 선물이 생긴 1990년부터).
ALL = {"금": ("Gold", "1971-08"), "은": ("Silver", "1968-01"), "백금": ("Platinum", "1973-01"), "구리": ("Copper", ""),
       "원유": ("Crude oil, average", "1973-10"), "천연가스": ("Natural gas, US", "1990-01"), "옥수수": ("Maize", ""),
       "콩": ("Soybeans", ""), "밀": ("Wheat, US HRW", ""), "커피": ("Coffee, Arabica", ""), "설탕": ("Sugar, world", ""),
       "코코아": ("Cocoa", ""), "면화": ("Cotton, A Index", ""), "니켈": ("Nickel", "1979-01"), "알루미늄": ("Aluminum", "1971-01"),
       "아연": ("Zinc", ""), "철광석": ("Iron ore, cfr spot", "2009-01")}
GRAIN = ("옥수수", "콩", "밀")
# 화면에 보이는 것: 단위, 국내 ETF(코드, 이름, 비교할 현물)
SHOW = {"금": ("온스", "411060", "ACE KRX금현물", ("금",)), "은": ("온스", "144600", "KODEX 은선물(H)", ("은",)),
        "구리": ("톤", "160580", "TIGER 구리실물", ("구리",)), "원유": ("배럴", "261220", "KODEX WTI원유선물(H)", ("원유",)),
        "콩": ("톤", "138920", "KODEX 콩선물(H)", ("콩",)), "옥수수": ("톤", "271060", "KODEX 3대농산물선물(H)", GRAIN),
        "밀": ("톤", "271060", "KODEX 3대농산물선물(H)", GRAIN), "백금": ("온스", None, None, ()), "천연가스": ("MMBtu", None, None, ())}
EDGE = [0, .7, .9, 1.2, 1.6, 99]
LABEL = ["많이 쌈", "조금 쌈", "보통", "비쌈", "많이 비쌈"]


def parse(raw) -> pd.DataFrame:
    x = pd.read_excel(raw, sheet_name="Monthly Prices", header=None)
    head = x.index[x[0].astype(str).str.fullmatch(r"\d{4}M\d{2}")]
    if not len(head):
        raise ValueError("세계은행 파일 모양이 바뀜: 날짜 줄이 없음")
    d = x.iloc[head[0]:]
    d = d[d[0].astype(str).str.fullmatch(r"\d{4}M\d{2}")]
    d = d.set_axis(x.iloc[head[0] - 2].astype(str).str.strip(" *"), axis=1)
    d.index = pd.to_datetime(d.iloc[:, 0].str.replace("M", "-"), format="%Y-%m")
    out = {}
    for k, (name, start) in ALL.items():
        if name not in d.columns:
            raise ValueError(f"세계은행 파일에 {name} 칸이 없음")
        p = pd.to_numeric(d[name], errors="coerce")
        out[k] = p.where((p > 0) & (p.index >= (start or "1960")))
    return pd.DataFrame(out)


def ratio(p: pd.DataFrame) -> pd.DataFrame:
    """그달까지의 10년 평균 대비 몇 배인가(7년 이상 쌓인 뒤부터). 그때 알 수 있던 값만 쓴다."""
    return p / p.rolling(120, min_periods=84).mean()


def turns(p: pd.Series, up: float, dn: float) -> tuple[list, int]:
    """저점에서 up, 고점에서 dn 넘게 움직였을 때만 방향이 바뀐 것으로 본다. 지나고 나서야 알 수 있는 값이다."""
    hi = lo = (p.index[0], p.iloc[0])
    d, t = 0, []
    for at, v in p.items():
        if v > hi[1]:
            hi = (at, v)
        if v < lo[1]:
            lo = (at, v)
        if d >= 0 and v <= hi[1] * (1 - dn):
            t.append(("고", *hi))
            d, lo = -1, (at, v)
        elif d <= 0 and v >= lo[1] * (1 + up):
            t.append(("저", *lo))
            d, hi = 1, (at, v)
    return [z for z in t if z[1] != p.index[0]], d      # 자료 첫 달은 진짜 저점·고점인지 알 수 없다


def months(a, b) -> int:
    return (b.year - a.year) * 12 + b.month - a.month


def forward(p: pd.DataFrame, h: int) -> pd.DataFrame:
    """월평균을 확인한 다음 달에 사서 h달 들고 있었을 때의 로그 수익."""
    return np.log(p.shift(-h - 1) / p.shift(-1))


def summary(f) -> dict | None:
    v = (f.stack() if isinstance(f, pd.DataFrame) else f).dropna()
    return None if v.empty else {"r": round(float(np.expm1(v.mean())) * 100), "up": round(float((v > 0).mean()) * 100), "n": len(v)}


def naver(code: str) -> pd.Series:
    import requests
    r = requests.get("https://fchart.stock.naver.com/sise.nhn", headers=UA, timeout=30,
                     params={"symbol": code, "timeframe": "day", "count": 3000, "requestType": 0})
    r.raise_for_status()
    x = [a.split("|") for a in re.findall(r'data="([^"]+)"', r.text)]
    s = pd.Series([float(a[4]) for a in x], pd.to_datetime([a[0] for a in x]))
    return s[s > 0].resample("MS").mean()


def etf_gap(s: pd.Series, spot: pd.DataFrame) -> dict | None:
    """ETF와 현물의 연평균 수익 차이(%p). 월물 교체 비용·보수·환헤지가 모두 들어 있다."""
    base = (spot / spot.bfill().iloc[0]).mean(axis=1)
    q = pd.concat([s.iloc[1:], base], axis=1, join="inner").dropna()
    if len(q) < 37:
        return None
    g = (q.iloc[-1] / q.iloc[0]) ** (12 / (len(q) - 1)) - 1
    return {"from": f"{q.index[0]:%Y-%m}", "etf": round(g.iloc[0] * 100, 1), "spot": round(g.iloc[1] * 100, 1)}


def build(p: pd.DataFrame, fetch=naver) -> dict:
    q = ratio(p)
    f12, f36 = forward(p, 12), forward(p, 36)
    cheap, dear = q < .9, q >= 1.2
    rows = [{"label": n, "lo": a, "hi": b, "y1": summary(f12[(q >= a) & (q < b)]), "y3": summary(f36[(q >= a) & (q < b)])}
            for n, a, b in zip(LABEL, EDGE, EDGE[1:])]
    halves = [{"name": n, "cheap": summary(f36[cheap].loc[a:b]), "dear": summary(f36[dear].loc[a:b])}
              for n, a, b in (("1994년까지", "1960", "1994"), ("1995년부터", "1995", "2100"))]
    each = {k: (summary(f36[k][cheap[k]]), summary(f36[k][dear[k]])) for k in p}
    both = [v for v in each.values() if v[0] and v[1]]
    items, cache = [], {}
    for k, (unit, code, name, spot) in SHOW.items():
        s = p[k].dropna()
        up, dn = (.35, .25) if k == "금" else (.5, 1 / 3)
        t, d = turns(s, up, dn)
        low = [z[1] for z in t if z[0] == "저"]
        span = [months(a, b) / 12 for a, b in zip(low, low[1:])]
        leg = {w: [months(a[1], b[1]) for a, b in zip(t, t[1:]) if a[0] == w] for w in ("저", "고")}
        now, r = float(s.iloc[-1]), float(q[k].dropna().iloc[-1])
        etf = None
        if code:
            try:
                if code not in cache:
                    cache[code] = fetch(code)
                etf = {"c": code, "n": name, "gap": etf_gap(cache[code], p[list(spot)])}
            except Exception as e:                        # ETF 비교는 덤. 못 받아도 화면은 만든다
                print("ETF 시세 실패", code, type(e).__name__)
                etf = {"c": code, "n": name, "gap": None}
        items.append({
            "k": k, "unit": unit, "start": f"{s.index[0]:%Y-%m}", "px": [float(f"{v:.4g}") for v in s], "now": float(f"{now:.4g}"),
            "ratio": round(r, 2), "zone": int(np.digitize(r, EDGE[1:-1])), "buy": float(f"{now / r * .9:.4g}"), "buy_gap": round((.9 / r - 1) * 100),
            "turns": [[a, f"{b:%Y-%m}", float(f"{c:.4g}")] for a, b, c in t], "dir": d, "since": months(t[-1][1], s.index[-1]) if t else None,
            "move": round((now / t[-1][2] - 1) * 100) if t else None,
            "span": [round(min(span), 1), round(max(span), 1), round(sum(span) / len(span), 1), len(span)] if span else None,
            "up": round(float(np.median(leg["저"]))) if leg["저"] else None, "down": round(float(np.median(leg["고"]))) if leg["고"] else None,
            "cheap": each[k][0], "dear": each[k][1], "etf": etf})
    return {"version": 1, "last": f"{p.index[-1]:%Y-%m}", "zones": rows, "base": {"y1": summary(f12[q.notna()]), "y3": summary(f36[q.notna()])},
            "halves": halves, "wins": [sum(a["r"] > b["r"] for a, b in both), len(both)],
            "against": [k for k, (a, b) in each.items() if a and b and a["r"] <= b["r"]], "items": items}


def check(p: pd.DataFrame, today: dt.date):
    """잘못된 파일로 화면을 덮어쓰지 않게 막는다."""
    if len(p) < 780 or not p.index.is_monotonic_increasing or p.index.has_duplicates:
        raise ValueError("월별 자료가 짧거나 순서가 틀림")
    if months(p.index[-1], pd.Timestamp(today)) > 4:
        raise ValueError(f"자료가 오래됨: {p.index[-1]:%Y-%m}")
    bad = [k for k in SHOW if pd.isna(p[k].iloc[-1])]
    if bad:
        raise ValueError("마지막 달 값이 없음: " + ", ".join(bad))


def download() -> io.BytesIO:
    import requests
    page = requests.get(PAGE, headers=UA, timeout=60)
    page.raise_for_status()
    m = LINK.search(page.text)
    if not m:
        raise ValueError("세계은행 페이지에서 월별 파일 주소를 못 찾음")
    r = requests.get(m[0], headers=UA, timeout=120)
    r.raise_for_status()
    return io.BytesIO(r.content)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--file")
    a = a.parse_args()
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    p = parse(a.file or download())
    check(p, now.date())
    j = build(p)
    j["generated"] = f"{now:%Y-%m-%d %H:%M}"
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(j, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    os.replace(tmp, OUT)
    print(j["last"], OUT.stat().st_size, "바이트 |", " ".join(f"{x['k']} {x['ratio']}배 {LABEL[x['zone']]}" for x in j["items"]))


if __name__ == "__main__":
    main()
