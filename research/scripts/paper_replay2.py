import sys, types, time
sys.path.insert(0, "../..")
import numpy as np, pandas as pd
src = open("../../backtest/ntfy_microcap_paper.py", encoding="utf-8").read()
a = """    for code, reason in list(pending.items()):
        if tradable(code):
            sell(code, positions[code]["units"], reason)
            del pending[code]
"""
assert a in src
src = src.replace(a, a + """        elif DEAD is not None and code in positions and not market["alive"].iloc[i:][code].any():
            p = positions.pop(code); del pending[code]
            state["cash"] += p["units"] * p["mark"] * DEAD
""")
P = types.ModuleType("Pm"); P.__dict__["DEAD"] = None; exec(compile(src, "Pm", "exec"), P.__dict__)
from backtest import smallcap as S
market, finance = P.load_market()
dates = market["dates"]; weeks = set(S.reb_days(dates, "W"))
adjusted = market["cumidx"].where(market["alive"])
def run(start):
    i0 = next(i for i in range(len(dates)) if dates[i] >= start and i in weeks)
    st = {"start": dates[i0], "last": "", "cash": P.INITIAL, "positions": {}, "pending": {}, "fills": [], "last_alert": "", "latest": None}
    eq = [(dates[i], P.process_session(st, market, finance, i, i in weeks, adjusted)["equity_krw"], len(st["pending"])) for i in range(i0, len(dates))]
    return pd.Series([v for _, v, _ in eq], index=pd.to_datetime([d for d, _, _ in eq])), pd.Series([p for _, _, p in eq], index=pd.to_datetime([d for d, _, _ in eq]))
def sub(s, a):
    s = s[s.index >= a]; yy = (s.index[-1] - s.index[0]).days / 365.25
    return ((s.iloc[-1] / s.iloc[0]) ** (1 / yy) - 1) * 100, (s / s.cummax() - 1).min() * 100
E0, pend = run("20160401")
print("원래 엔진: 묶인 종목 수 연말 기준", {k.year: int(v) for k, v in pend.resample("YE").last().items()})
for dead, nm in ((1.0, "상장폐지 = 마지막 가격에 현금화"), (0.0, "상장폐지 = 0원")):
    P.DEAD = dead
    E, pend = run("20160401")
    yr = E.resample("YE").last(); yy = ((yr / yr.shift(1).fillna(E.iloc[0]) - 1) * 100)
    a, b = sub(E, "2016-01-01"); c, _ = sub(E, "2021-01-01"); d, _ = sub(E, "2023-01-01")
    print(f"고친 엔진({nm}): 연 {a:+.1f}% / 낙폭 {b:.0f}% | 2021~ {c:+.1f}% | 2023~ {d:+.1f}% | 2026 {yy.iloc[-1]:+.1f}% | 마지막 묶인 종목 {int(pend.iloc[-1])}", flush=True)
    E.to_pickle(f"paper_eq_{int(dead)}.pkl")
bot = pd.read_pickle("bt10.pkl")["A. 지금 봇 설정: 10종목"]
for nm, s in (("토스 봇 규칙(10종목 매월)", bot), ("모의투자 규칙(20종목 매주)", E)):
    s = s.dropna(); base = s[s.index < "2026-11-23"].iloc[-1]; y0 = s[s.index < "2026-01-01"].iloc[-1]
    print(f"{nm}: 11/21 종가 → 12/17 {(s.iloc[-1]/base-1)*100:+.1f}% · 올해(1/1~12/17) {(s.iloc[-1]/y0-1)*100:+.1f}% · 1/1~11/21 {(base/y0-1)*100:+.1f}%")
