"""토스 봇 현재 설정(초소형 10 · 매월 · 종가 +20% 익절 · 🟡포함 · 🔴빼기) 점검용 백테스트."""
import sys, time, inspect, json
sys.path[:0]=["../older/engine_1227","../.."]   # 손절이 들어가기 전(2026-12-27) 엔진
import numpy as np, pandas as pd
from backtest import smallcap as S, listing_risk
t0 = time.time()
m = S.load(); F = S.fundamentals(m); m["risk"] = S.risk_matrix(m); m["cumidx"] = (1 + m["ret"]).cumprod()
m["listing_state"] = listing_risk.build(S.STORE, m["dates"], m["codes"], m["dates"][-1])
m["tradable"] = (m["intra"].notna() & m["gap"].notna() & (m["val"] > 0)).to_numpy()
S.CAP_LO, S.SMALL_Q, S.SEASON, S.SLIP, S.TP = 0.0, 0.2, False, 0.005, 0.0
dates = m["dates"]
src = inspect.getsource(S.simulate).replace("def simulate(", "def simulate2(", 1)
def rep(a, b):
    global src
    assert a in src, a[:70]
    src = src.replace(a, b, 1)
# (1) 상장폐지 처리 선택: None=지금 코드 그대로, 1=마지막 가격에 현금화, 0=0원 처리
rep("""                    if close_tp and not np.isnan(intra[i, k]) and g[c] >= 1 + close_tp - 1e-12:
                        pending_exit.add(c)
""", """                    if close_tp and not np.isnan(intra[i, k]) and g[c] >= 1 + close_tp - 1e-12:
                        pending_exit.add(c)
            elif GONE_MULT is not None and _gone(alive, i, k):
                GONE_LOG.append((d, c, w[c] / max(cash + sum(w.values()), 1e-12)))
                cash += w.pop(c) * GONE_MULT
                g.pop(c, None)
                pending_exit.discard(c)
""")
# (2) 시가 지정가 상한: 전일 종가 +LIMIT_UP 보다 높게 시작하면 미체결 → 다음 날 다시
rep("""                delta = new - cur
                if abs(delta) < 1e-12:
                    continue
""", """                delta = new - cur
                if abs(delta) < 1e-12:
                    continue
                if LIMIT_UP is not None and delta > 0:
                    NTRY[0] += 1
                    if not (gap[i, col[c]] <= LIMIT_UP):
                        WANT[c] = delta
                        NMISS[0] += 1
                        continue
""")
rep("""        if i in rset:
            sold, pend, watch = set(), [], {}
""", """        if LIMIT_UP is not None and WANT and i not in rset:
            for c in list(WANT):
                k = col[c]
                if not alive[i, k] or np.isnan(intra[i, k]) or np.isnan(gap[i, k]) or (tradable is not None and not tradable[i, k]):
                    continue
                if restricted is not None and restricted[i, k]:
                    WANT.pop(c); continue
                if gap[i, k] > LIMIT_UP:
                    continue
                amt = min(WANT.pop(c), cash / (1 + COMM + SLIP))
                if amt <= 0:
                    continue
                fee = amt * (COMM + SLIP)
                cash -= amt + fee
                costpaid += fee / max(cash + sum(w.values()), 1e-12)
                if c in w:
                    g[c] = (w[c] + amt) / (w[c] / g[c] + amt)
                    w[c] += amt
                else:
                    w[c], g[c] = amt, 1.0
        if i in rset:
            WANT.clear()
            sold, pend, watch = set(), [], {}
""")
ns = S.__dict__
ns.update(GONE_MULT=None, GONE_LOG=[], LIMIT_UP=None, WANT={}, NTRY=[0], NMISS=[0])
exec(compile(src, "sim2", "exec"), ns)
sim = ns["simulate2"]
def targets(days, lag=1):
    out = {}
    for i in days:
        X = S.factors(m, F, i - lag, trade_ok=None, risk=False)
        if X is not None:
            X = X.loc[~pd.Series(m["listing_state"][i].astype(bool), index=m["codes"]).reindex(X.index)]
        out[i] = list(S.score(X, 0).dropna().sort_values().index[:30]) if X is not None else []
    return out
base = S.reb_days(dates, "M")
T1 = targets(base)
print(f"준비 {time.time()-t0:.0f}초 · 마지막 시세 {dates[-1]} · 교체일 {len(base)}번", flush=True)
def sub(e, a):
    e = e[e.index >= a]; y = (e.index[-1] - e.index[0]).days / 365.25
    return (e.iloc[-1] / e.iloc[0]) ** (1 / y) * 100 - 100, (e / e.cummax() - 1).min() * 100
OUT = {}
def go(name, n=10, T=None, days=None, tp_close=.2, tp_limit=0.0, slip=.005, gone=None, limit=None, show_y=False):
    S.SLIP, S.TP = slip, tp_limit
    ns.update(GONE_MULT=gone, LIMIT_UP=limit); ns["GONE_LOG"].clear(); ns["WANT"].clear(); ns["NTRY"][0] = ns["NMISS"][0] = 0
    t = time.time()
    r = sim(m, F, 0, "M", n, close_tp=tp_close, targets=T or T1, red=True, rebalance_days=days or base)
    e = r["curve"]; a, b = sub(e, "2021-01-01"); c2, d2 = sub(e, "2023-01-01")
    extra = ""
    if gone is not None:
        gl = ns["GONE_LOG"]; extra = f" | 보유 중 상장폐지 {len(gl)}건(평균 비중 {np.mean([x[2] for x in gl])*100 if gl else 0:.1f}%)"
    if limit is not None:
        extra += f" | 첫 시도 미체결 {ns['NMISS'][0]}/{ns['NTRY'][0]} ({ns['NMISS'][0]/max(1,ns['NTRY'][0])*100:.0f}%)"
    print(f"{name:44s} 연 {r['cagr']*100:+5.1f}% / {r['mdd']*100:4.0f}% | 21~ {a:+5.1f}% / {b:4.0f}% | 23~ {c2:+5.1f}% | 투자 {r['invested']*100:3.0f}% 회전 {r['turnover']:.1f} 익절 {r['tp']:.0f}/년{extra} ({time.time()-t:.0f}초)", flush=True)
    if show_y:
        print("    연도별", r["yearly"], flush=True)
    OUT[name] = e
    return r
go("A. 지금 봇 설정: 10종목", show_y=True)
go("B. 20종목", n=20, show_y=True)
go("C. 10종목 · 장중 +20% 지정가 익절", tp_close=0, tp_limit=.2)
go("D. 10종목 · 상장폐지 = 마지막 가격 현금화", gone=1.0)
go("E. 10종목 · 상장폐지 = 0원 처리", gone=0.0)
go("F. 10종목 · 슬리피지 1.0%", slip=.01)
go("G. 10종목 · 슬리피지 1.5%", slip=.015)
go("H. 10종목 · 시가 지정가 +3% (못 사면 다음 날)", limit=.03)
go("I. 10종목 · 시가 지정가 +5%", limit=.05)
go("J. 10종목 · 시가 지정가 +10%", limit=.10)
go("K. 20종목 · 시가 지정가 +3%", n=20, limit=.03)
d2 = [i + 1 for i in base if i + 1 < len(dates)]
go("L. 10종목 · 교체를 둘째 거래일에", T=targets(d2), days=d2)
go("M. 10종목 · 신호 하루 더 늦게(2일 전 종가)", T=targets(base, 2))
pd.DataFrame(OUT).to_pickle("bt10.pkl")
print("끝", round(time.time() - t0), "초")
