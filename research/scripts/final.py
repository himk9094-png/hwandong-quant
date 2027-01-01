"""거래정지 '전조' 공시(불성실공시·횡령배임·감사의견·관리종목)를 걸렀을 때 초소형 10종목 매월 전략."""
import sys, re, glob
sys.path[:0]=["../older/engine_1227","../.."]   # 손절이 들어가기 전(2026-12-27) 엔진
import numpy as np, pandas as pd
src = open("bt10.py", encoding="utf-8").read()
head = src[:src.index('base = S.reb_days(dates, "M")')]
head = head.replace('''        if red:
            pending_exit.update(c for c in w if restricted[i, col[c]])''', '''        if red:
            for c in w:
                if restricted[i, col[c]] and c not in pending_exit:
                    HIT.append((d, c))
            pending_exit.update(c for c in w if restricted[i, col[c]])''')
extra = """rep('''        exited_today = set()
''', '''        if tradable is not None and i > start:
            for c in w:
                kk = col[c]
                if not tradable[i, kk] and tradable[i - 1, kk] and alive[i:, kk].any():
                    HIT.append((d, c))
        exited_today = set()
''')
"""
head = head.replace("ns = S.__dict__", extra + "ns = S.__dict__")
exec(compile(head.replace('ns.update(GONE_MULT=None', 'ns.update(HIT=[], GONE_MULT=None'), "h", "exec"))
fs = sorted(glob.glob(str(S.STORE / "disc" / "I_*.parquet")))
D = pd.concat(pd.read_parquet(f) for f in fs).drop_duplicates("rcept_no")
D["r"] = D.report.str.replace(r"\s+", "", regex=True)
PAT = {"불성실": "불성실공시법인지정", "횡령배임": "횡령|배임", "감사의견": "감사의견", "관리종목": "관리종목지정"}
col = {c: k for k, c in enumerate(m["codes"])}
sess = np.array(dates)
def window(pats, days):
    E = D[D.r.str.contains("|".join(PAT[p] for p in pats)) & ~D.r.str.contains("해제|취소|미해당|철회") & D.stock.isin(col)]
    M = np.zeros((len(dates) + 1, len(m["codes"])), dtype=bool)
    dts = pd.to_datetime(sess)
    for r in E.itertuples():
        a = sess.searchsorted(r.date, side="right")                       # 다음 거래일부터
        end = pd.Timestamp(r.date) + pd.Timedelta(days=days)
        b = dts.searchsorted(end, side="right")
        M[a:b + 1, col[r.stock]] = True
    return M
base = S.reb_days(dates, "M")
def sub(e, a):
    e = e[e.index >= a]; y = (e.index[-1] - e.index[0]).days / 365.25
    return (e.iloc[-1] / e.iloc[0]) ** (1 / y) * 100 - 100, (e / e.cummax() - 1).min() * 100
def targets(excl):
    out = {}
    for i in base:
        X = S.factors(m, F, i - 1, trade_ok=None, risk=False)
        if X is not None:
            bad = m["listing_state"][i].astype(bool) | (excl[i] if excl is not None else False)
            X = X.loc[~pd.Series(bad, index=m["codes"]).reindex(X.index)]
        out[i] = list(S.score(X, 0).dropna().sort_values().index[:30]) if X is not None else []
    return out
LS = m["listing_state"].copy()
def go(name, T, exit_m=None, n=10, gone=0.0, tp_close=.2, tp_limit=0.0):
    S.SLIP, S.TP = .005, tp_limit
    m["listing_state"] = LS if exit_m is None else (LS.astype(bool) | exit_m).astype(np.uint8)
    ns.update(GONE_MULT=gone, LIMIT_UP=None); ns["GONE_LOG"].clear(); ns["HIT"].clear()
    r = sim(m, F, 0, "M", n, close_tp=tp_close, targets=T, red=True, rebalance_days=base)
    m["listing_state"] = LS
    e = r["curve"]; a, _ = sub(e, "2021-01-01"); c2, _ = sub(e, "2023-01-01")
    hits = list(ns["HIT"])
    print(f"{name:46s} 연 {r['cagr']*100:+5.1f}% / {r['mdd']*100:4.0f}% | 21~ {a:+5.1f}% | 23~ {c2:+5.1f}% | 26년 {r['yearly'].get('2026',0):+5.1f}% | 보유 중 거래정지 {len(hits)}번 · 상폐 {len(ns['GONE_LOG'])}번", flush=True)
    return r, hits

CLOSE = m["close"].values; MC = m["mcap"].values
def targets2(excl=None, cap=0.0, price=0.0):
    S.MIN_CAP = cap
    out = {}
    for i in base:
        X = S.factors(m, F, i - 1, trade_ok=None, risk=False)
        if X is not None:
            bad = m["listing_state"][i].astype(bool) | (excl[i] if excl is not None else False)
            if price:
                bad = bad | ~(CLOSE[i - 1] >= price)
            X = X.loc[~pd.Series(bad, index=m["codes"]).reindex(X.index)]
        out[i] = list(S.score(X, 0).dropna().sort_values().index[:30]) if X is not None else []
    S.MIN_CAP = 0.0
    return out
W4 = window(["불성실", "횡령배임", "감사의견", "관리종목"], 365)
def go2(name, T, exit_m=None, n=10):
    r, h = go(name, T, exit_m=exit_m, n=n)
    sel = [c for i in base[-12:] for c in T[i][:n]]
    i = base[-1]
    caps = [MC[i - 1, col[c]] / 1e8 for c in T[i][:n]]; pxs = [CLOSE[i - 1, col[c]] for c in T[i][:n]]
    print(f"      └ 12월 목록: 시총 {min(caps):.0f}~{max(caps):.0f}억 · 1,000원 미만 {sum(p < 1000 for p in pxs)}종목", flush=True)

def targets3(days, excl=None, price=0.0):
    out = {}
    for i in days:
        X = S.factors(m, F, i - 1, trade_ok=None, risk=False)
        if X is not None:
            bad = m["listing_state"][i].astype(bool) | (excl[i] if excl is not None else False)
            if price:
                bad = bad | ~(CLOSE[i - 1] >= price)
            X = X.loc[~pd.Series(bad, index=m["codes"]).reindex(X.index)]
        out[i] = list(S.score(X, 0).dropna().sort_values().index[:30]) if X is not None else []
    return out
def run(T, days, n=10, exit_m=None, gone=0.0):
    S.SLIP, S.TP = .005, 0.0
    m["listing_state"] = LS if exit_m is None else (LS.astype(bool) | exit_m).astype(np.uint8)
    ns.update(GONE_MULT=gone, LIMIT_UP=None); ns["GONE_LOG"].clear(); ns["HIT"].clear()
    r = sim(m, F, 0, "M", n, close_tp=.2, targets=T, red=True, rebalance_days=days)
    m["listing_state"] = LS
    return r, len(ns["HIT"]), len(ns["GONE_LOG"])

from backtest import listing_risk as L
TR = ((m["val"] > 0) & m["alive"]).to_numpy()
LS_old = L.build(S.STORE, dates, m["codes"], dates[-1], warn=False)
LS_fix = L.build(S.STORE, dates, m["codes"], dates[-1], traded=TR, warn=False)
LS_old_w = L.build(S.STORE, dates, m["codes"], dates[-1], warn=True)
LS_new = L.build(S.STORE, dates, m["codes"], dates[-1], traded=TR, warn=True)
G = L.guard(m, dates[-1]).astype(bool)
def tg(days, state, g=None):
    out = {}
    for i in days:
        X = S.factors(m, F, i - 1, trade_ok=None, risk=False)
        if X is not None:
            bad = state[i].astype(bool) | (g[i] if g is not None else False)
            X = X.loc[~pd.Series(bad, index=m["codes"]).reindex(X.index)]
        out[i] = list(S.score(X, 0).dropna().sort_values().index[:30]) if X is not None else []
    return out
def run2(state, g, days, n):
    S.SLIP, S.TP = .005, 0.0
    m["listing_state"] = state
    ns.update(GONE_MULT=0.0, LIMIT_UP=None); ns["GONE_LOG"].clear(); ns["HIT"].clear()
    r = sim(m, F, 0, "M", n, close_tp=.2, targets=tg(days, state, g), red=True, rebalance_days=days)
    return r, len(ns["HIT"]), len(ns["GONE_LOG"])
print("(종가 +20% 익절 · 상폐 0원 · 슬리피지 0.5%) 교체일 1~4번째 거래일 각각: 연수익/2021~/2026")
for n in (10, 20):
    for nm, st_, g in (("지금 운영 중(정지 표시 안 꺼짐)", LS_old, None), ("정지 표시 고침", LS_fix, None),
                       ("지금 + 경고공시 + 1,000원·시총", LS_old_w, G), ("새 규칙(고침 + 경고공시 + 1,000원·시총)", LS_new, G)):
        out = []
        for k in range(4):
            days = [i + k for i in base if i + k < len(dates)]
            r, h, gn = run2(st_, g, days, n)
            a, _ = sub(r["curve"], "2021-01-01")
            out.append((r["cagr"] * 100, a, r["yearly"].get("2026", 0), r["mdd"] * 100, h, gn))
        print(f"{n}종목 {nm:30s} " + " | ".join(f"{o[0]:+5.1f}/{o[1]:+5.1f}/{o[2]:+4.0f}" for o in out)
              + f" || 평균 연 {np.mean([o[0] for o in out]):+.1f}% · 21~ {np.mean([o[1] for o in out]):+.1f}% · 낙폭 {np.mean([o[3] for o in out]):.0f}% · 보유 중 정지 {np.mean([o[4] for o in out]):.0f}번 · 상폐 {np.mean([o[5] for o in out]):.1f}번", flush=True)
m["listing_state"] = LS
