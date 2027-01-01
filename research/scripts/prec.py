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
print("(상장폐지 종목은 0원으로 계산, 슬리피지 편도 0.5%)")
T0 = targets(None)
r0, h0 = go("지금 규칙(정지·상폐 공시만 거름)", T0)
print("   그때 물린 종목:", ", ".join(f"{d}:{c}" for d, c in h0[-8:]))
for days in (180, 365):
    for pats in (["불성실"], ["불성실", "횡령배임"], ["불성실", "횡령배임", "감사의견", "관리종목"]):
        W = window(pats, days); T = targets(W)
        nm = "+".join(pats)
        go(f"{nm} {days}일 안 공시 종목 안 삼", T)
        go(f"  └ 보유 중 새로 뜨면 다음 시가 매도", T, exit_m=W)
W = window(["불성실", "횡령배임", "감사의견", "관리종목"], 365); T = targets(W)
r, h = go("20종목 · 전조 4종 365일 + 보유 중 매도", T, exit_m=W, n=20)
go("20종목 · 지금 규칙", T0, n=20)
# 크라우드웍스가 걸렸을지
i = dates.index("20261201"); k = col["355390"]
print("12/1에 크라우드웍스(355390) 전조 필터:", {f"{'+'.join(p)} {dd}일": bool(window(p, dd)[i, k]) for p in (["불성실"],) for dd in (180, 365)})
