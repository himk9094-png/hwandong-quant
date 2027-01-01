src=open("tp10.py").read().split("def tg(days)")[0]
exec(src)
i=len(dates); 
mc=m["mcap"].iloc[-1]; ko=m["kospi"].iloc[-1].fillna(False).astype(bool); al=m["alive"].iloc[-1]
print("마지막",dates[-1],"상장",int(al.sum()),"코스피",int((al&ko).sum()),"코스닥",int((al&~ko).sum()))
a=mc[al&~ko]; print("코스닥 300억 미만",int((a<300e8).sum()),"200억 미만",int((a<200e8).sum()),"300억의 전체 백분위 %.1f"%((mc[al]<300e8).mean()*100), "코스닥 백분위 %.1f"%((a<300e8).mean()*100))
for day in ("20261228","20270104"):
    g=L.guard(m,day)[i]; bad=(m["listing_state"][i]>0)|(g>0)
    X=S.factors(m,F,i-1,trade_ok=None,risk=False)
    try:
        X=S.factors(m,F,i,trade_ok=None,risk=False) if i<len(dates) else X
    except Exception: pass
    Y=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)]
    r=S.score(Y,0).dropna().sort_values().index
    print(day,"소형주 구간",len(X),"→ 거르고 남는 종목",len(r),"그중 코스피",int(ko.reindex(r).sum()))
    print("  상위10",[(m["names"][c],"P" if ko[c] else "Q",round(mc[c]/1e8)) for c in r[:10]], "구간 시총 최대 %.0f억"%(mc.reindex(X.index).max()/1e8))
base=S.reb_days(dates,"M")
def sub(e,a):
    e=e[e.index>=a];return (e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100
W=L.guard.__globals__
MC=m["mcap"].values; KO=m["kospi"].fillna(False).values.astype(bool); AL=m["alive"].values; CL=m["close"].values
def tg(days,mode):
    o={}
    for i in days:
        X=S.factors(m,F,i-1,trade_ok=None,risk=False)
        if X is None:o[i]=[];continue
        bad=(m["listing_state"][i]>0)|~(CL[i-1]>=1000)
        v=MC[i-1]
        if mode=="abs": bad|=(~KO[i-1])&~(v>=300e8)
        if mode=="absall": bad|=~(v>=300e8)
        if mode=="pct":
            q=AL[i-1]&~KO[i-1]&np.isfinite(v); th=np.quantile(v[q],PC); bad|=(~KO[i-1])&~(v>=th)
        X=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)]
        o[i]=list(S.score(X,0).dropna().sort_values().index[:30])
    return o
PC=(a<300e8).mean()

P2=(a<200e8).mean(); ak=mc[al&ko]; K3=(ak<300e8).mean()
print("지금 200억의 코스닥 백분위 %.1f · 코스피 300억 미만 %d개(%.1f%%) 500억 미만 %d"%(P2*100,int((ak<300e8).sum()),K3*100,int((ak<500e8).sum())))
def tg2(days,qk,pk,ab=None):
    o={}
    for i in days:
        X=S.factors(m,F,i-1,trade_ok=None,risk=False)
        if X is None:o[i]=[];continue
        bad=(m["listing_state"][i]>0)|~(CL[i-1]>=1000);v=MC[i-1];K=KO[i-1];ok=AL[i-1]&np.isfinite(v)
        tq,tk=(ab if ab else (np.quantile(v[ok&~K],qk) if qk else 0,np.quantile(v[ok&K],pk) if pk else 0))
        bad|=(~K&~(v>=tq))|(K&~(v>=tk))
        X=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)]
        o[i]=list(S.score(X,0).dropna().sort_values().index[:30])
    return o
S.SMALL_Q=.2
for nm,q,p,ab in (("시총 제한 없음",0,0,None),("코스닥 200억·코스피 300억 금액 그대로",0,0,(200e8,300e8)),("지금 기준과 같은 순위(코스닥 하위 12퍼·코스피 하위 11퍼 제외)",P2,K3,None)):
  for n in (10,20):
    R=[]
    for k in range(4):
        d=[x+k for x in base if x+k<len(dates)];t=tg2(d,q,p,ab)
        r=S.sim(m,F,0,"M",n,close_tp=.2,targets=t,red=True,rebalance_days=d);e=r["curve"]
        R.append((r["cagr"]*100,r["mdd"]*100,sub(e,"2021-01-01"),sub(e,"2023-01-01"),r["yearly"]["2026"]))
    A=np.mean(R,0);print(f"{nm} {n}종목: 연 {A[0]:+.1f} 낙폭 {A[1]:.0f} 21~ {A[2]:+.1f} 23~ {A[3]:+.1f} 26 {A[4]:+.1f} 교체일별 {[round(x[0]) for x in R]}",flush=True)
