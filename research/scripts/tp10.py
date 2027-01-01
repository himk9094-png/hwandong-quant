import sys, inspect
sys.path[:0]=["../older/engine_1227","../.."]   # 손절이 들어가기 전(2026-12-27) 엔진
import numpy as np, pandas as pd
from backtest import smallcap as S, listing_risk as L
m=S.load();F=S.fundamentals(m);m["risk"]=S.risk_matrix(m);m["cumidx"]=(1+m["ret"]).cumprod()
dates=m["dates"]
m["listing_state"]=L.build(S.STORE,dates,m["codes"],dates[-1],traded=((m["val"]>0)&m["alive"]).to_numpy())
m["guard"]=L.guard(m,dates[-1])
m["tradable"]=(m["intra"].notna()&m["gap"].notna()&(m["val"]>0)).to_numpy()
S.CAP_LO,S.SMALL_Q,S.SEASON,S.SLIP,S.TP=0.,.2,False,.005,0.
src=inspect.getsource(S.simulate).replace("def simulate(","def sim(",1)
def rep(a,b):
    global src
    assert a in src,a; src=src.replace(a,b,1)
rep("""        if red:
            pending_exit.update(c for c in w if restricted[i, col[c]])
""","""        if REFILL and i not in rset and cash > 0 and i > start:
            slot = (cash + sum(w.values())) / n
            for c in LIST:
                if len(w) >= n or cash < slot * .5: break
                k = col[c]
                if c in w or c in SOLD or not tradable[i, k] or restricted[i, k] or m["guard"][i][k]: continue
                amt = min(slot, cash / (1 + COMM + SLIP)); fee = amt * (COMM + SLIP)
                cash -= amt + fee; w[c], g[c] = amt, 1.0
                costpaid += fee / slot / n; traded += amt / slot / n / 2; NREF[0] += 1
        if red:
            pending_exit.update(c for c in w if restricted[i, col[c]])
""")
rep("            g.pop(c)\n            pending_exit.remove(c)","            TR.append((d, g[c]-1, 'tp' if g[c]>1 and not restricted[i, k] else 'etc')); SOLD.add(c)\n            g.pop(c)\n            pending_exit.remove(c)")
rep("            sold, pend, watch = set(), [], {}\n","            sold, pend, watch = set(), [], {}\n            SOLD.clear(); LIST[:] = targets[i]\n")
rep("                    w.pop(c, None)\n                    g.pop(c, None)\n            traded","                    w.pop(c, None)\n                    TR.append((d, g.pop(c, 1.0)-1, 'swap'))\n            traded")
rep("""                        pending_exit.add(c)
        for c in list(watch)""","""                        pending_exit.add(c)
            elif _gone(alive, i, k):
                TR.append((d, -1.0, 'dead')); w.pop(c); g.pop(c, None); pending_exit.discard(c)
        for c in list(watch)""")
ns=S.__dict__; ns.update(REFILL=False,LIST=[],SOLD=set(),TR=[],NREF=[0]); exec(compile(src,"sim","exec"),ns)
def tg(days):
    o={}
    for i in days:
        X=S.factors(m,F,i-1,trade_ok=None,risk=False)
        if X is None: o[i]=[];continue
        bad=(m["listing_state"][i]>0)|(m["guard"][i]>0)
        X=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)]
        o[i]=list(S.score(X,0).dropna().sort_values().index[:30])
    return o
base=S.reb_days(dates,"M"); SC=[]
for k in range(4):
    d=[i+k for i in base if i+k<len(dates)]; SC.append((d,tg(d)))
def sub(e,a):
    e=e[e.index>=a];return (e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100
print("마지막",dates[-1],"· 교체일 1~4번째 거래일 평균 · 상폐 0원 · 슬리피지 0.5%")
for rf in (False,True):
  for tp in (.1,.15,.2,.3):
    R=[];ns["TR"].clear();ns["NREF"][0]=0;ns["REFILL"]=rf
    for d,t in SC:
        r=S.sim(m,F,0,"M",10,close_tp=tp,targets=t,red=True,rebalance_days=d);e=r["curve"]
        R.append((r["cagr"]*100,r["mdd"]*100,sub(e,"2021-01-01"),sub(e,"2023-01-01"),r["yearly"]["2026"],r["cost"]*100,r["invested"]*100))
    A=np.mean(R,0);T=pd.DataFrame(ns["TR"],columns=["d","r","w"]);x=T.r*100
    tpx=x[T.w=="tp"];ot=x[T.w!="tp"]
    print(f"{'바로 재매수' if rf else '현금 대기 '} +{tp*100:.0f}%: 연 {A[0]:+.1f} 낙폭 {A[1]:.0f} 21~ {A[2]:+.1f} 23~ {A[3]:+.1f} 26 {A[4]:+.1f} 비용 {A[5]:.1f} 투자 {A[6]:.0f}% | 거래 {len(x)} 익절 {len(tpx)/len(x)*100:.0f}% 평균 {tpx.mean():+.1f} · 나머지 평균 {ot.mean():+.1f} · -20%↓ {(x<=-20).mean()*100:.1f}% · 전체평균 {x.mean():+.2f} | 교체일별 {[round(q[0]) for q in R]} 재매수 {ns['NREF'][0]//4}",flush=True)
