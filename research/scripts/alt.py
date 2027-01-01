import sys,pickle,time
src=open("tp10.py").read().split("def tg(days)")[0]
exec(src)
from multiprocessing import Pool
MC=m["mcap"].values;KO=m["kospi"].fillna(False).values.astype(bool);AL=m["alive"].values;CL=m["close"].values
a=MC[-1][AL[-1]&~KO[-1]];b=MC[-1][AL[-1]&KO[-1]];PQ=(a<200e8).mean();PK=(b<300e8).mean()
BD={"S":(0.,.2),"MS":(.2,.5),"ML":(.5,.8)}
STR=[0,1,2,3,4,5,6,7,12]
base={f:S.reb_days(dates,f) for f in "QMW"}
ns["m"],ns["F"]=m,F
def rank(args):
    bk,mode,i=args
    S.CAP_LO,S.SMALL_Q=BD[bk]
    X=S.factors(m,F,i-1,trade_ok=None,risk=False)
    if X is None:return args,{s:[] for s in STR}
    v=MC[i-1];K=KO[i-1];ok=AL[i-1]&np.isfinite(v)
    tq,tk=(200e8,300e8) if mode=="abs" else (np.quantile(v[ok&~K],PQ),np.quantile(v[ok&K],PK))
    bad=(m["listing_state"][i]>0)|~(CL[i-1]>=1000)|(~K&~(v>=tq))|(K&~(v>=tk))
    X=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)]
    return args,{s:list(S.score(X,s).dropna().sort_values().index[:30]) for s in STR}
def sub(e,x):
    e=e[e.index>=x];return (e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100
def one(a):
    bk,mode,s,f,n,tp,k=a
    d=[i+k for i in base[f] if i+k<len(dates)]
    r=S.sim(m,F,s,f,n,close_tp=tp,targets={i:RK[(bk,mode,i)][s] for i in d},red=True,rebalance_days=d);e=r["curve"]
    h=e[e.index<"2021-01-01"];
    return a,(r["cagr"]*100,r["mdd"]*100,(h.iloc[-1]/h.iloc[0])**(365.25/(h.index[-1]-h.index[0]).days)*100-100,sub(e,"2021-01-01"),sub(e,"2023-01-01"),r["yearly"]["2026"],r["cost"]*100)
if __name__=="__main__":
    t=time.time();OFF=range(3)
    days=sorted({i+k for f in "QMW" for i in base[f] for k in OFF if i+k<len(dates)})
    combos=[("S","abs"),("S","pct"),("MS","pct"),("ML","pct")]
    with Pool(2) as p: RK=dict(p.imap_unordered(rank,[(b_,m_,i) for b_,m_ in combos for i in days],chunksize=20))
    print("순위",round(time.time()-t),flush=True)
    jobs=[(b_,m_,s,f,n,tp,0) for b_,m_ in combos for s in STR for f in "QMW" for n in (10,20) for tp in (0,.1,.2)]
    pickle.dump(RK,open("rk.pkl","wb"))
    with Pool(2) as p: res=p.map(one,jobs,chunksize=6)
    pickle.dump(res,open("alt.pkl","wb"));print("완료",round(time.time()-t),len(res),flush=True)
