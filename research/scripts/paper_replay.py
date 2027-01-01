"""초소형 모의투자(20종목 매주 + 15% 익절/볼린저) 엔진을 그대로 과거에 돌려 봄."""
import sys, types, time
sys.path.insert(0, "../..")
import numpy as np, pandas as pd
src = open("../../backtest/ntfy_microcap_paper.py", encoding="utf-8").read()
P = types.ModuleType("Pm"); exec(compile(src, "Pm", "exec"), P.__dict__)
from backtest import smallcap as S
t0 = time.time()
market, finance = P.load_market()
dates = market["dates"]; weeks = set(S.reb_days(dates, "W"))
adjusted = market["cumidx"].where(market["alive"])
print(f"준비 {time.time()-t0:.0f}초 · 마지막 {dates[-1]}", flush=True)
def run(start, end=None):
    i0 = next(i for i in range(len(dates)) if dates[i] >= start and i in weeks)
    i1 = len(dates) - 1 if end is None else max(i for i in range(len(dates)) if dates[i] <= end)
    st = {"start": dates[i0], "last": "", "cash": P.INITIAL, "positions": {}, "pending": {}, "fills": [], "last_alert": "", "latest": None}
    eq = [(dates[i], P.process_session(st, market, finance, i, i in weeks, adjusted)["equity_krw"]) for i in range(i0, i1 + 1)]
    return pd.Series([v for _, v in eq], index=pd.to_datetime([d for d, _ in eq])), st
e, st = run("20261123")
print(f"11/23 시작 → {dates[-1]}: {(e.iloc[-1]/P.INITIAL-1)*100:+.2f}% (모의투자 알림 +15.82%)", flush=True)
t = time.time()
E, st = run("20160401")
y = (E.index[-1] - E.index[0]).days / 365.25
def sub(s, a):
    s = s[s.index >= a]; yy = (s.index[-1] - s.index[0]).days / 365.25
    return ((s.iloc[-1] / s.iloc[0]) ** (1 / yy) - 1) * 100, (s / s.cummax() - 1).min() * 100
print(f"2016-04~: 연 {((E.iloc[-1]/E.iloc[0])**(1/y)-1)*100:+.1f}% / 낙폭 {(E/E.cummax()-1).min()*100:.0f}% | 2021~ {sub(E,'2021-01-01')[0]:+.1f}% | 2023~ {sub(E,'2023-01-01')[0]:+.1f}% ({time.time()-t:.0f}초)")
yr = E.resample("YE").last(); print("연도별", {k.year: round(v, 1) for k, v in ((yr / yr.shift(1).fillna(E.iloc[0]) - 1) * 100).items()})
m = E.resample("ME").last().pct_change().dropna() * 100
print(f"월평균 {m.mean():+.1f}% · +16% 넘는 달 {int((m>=16).sum())}/{len(m)} · 마이너스 달 {(m<0).mean()*100:.0f}%")
pend = st.get("pending") or {}
print("끝까지 못 판 종목(정지·상폐로 묶임):", len(pend), list(pend.items())[:5])
E.to_pickle("paper_eq.pkl")
