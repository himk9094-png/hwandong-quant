import json
s=open("tp10.py").read().split("def tg(days)")[0];exec(s)
from multiprocessing import Pool
MC=m["mcap"].values;KO=m["kospi"].fillna(False).values.astype(bool);AL=m["alive"].values;CL=m["close"].values
a_=MC[-1][AL[-1]&~KO[-1]];b_=MC[-1][AL[-1]&KO[-1]];PQ=(a_<200e8).mean();PK=(b_<300e8).mean()
def sub(e,x):
    e=e[e.index>=x];return (e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100
g=json.load(open("../../docs/smallcap.json"))["grid"]
def app(s_,f,n,r):
    x=next(x for x in g if (x['b'],x['s'],x['f'],x['n'],x['r'],x['red'],x['tp'])==('S',s_,f,n,r,1,20));return x['cagr'],x['mdd'],x['y']['2026'],x['y']['2025']
def tgt(days,s_,rk,fl):
    o={};S.CAP_LO,S.SMALL_Q=0.,.2
    for i in days:
        X=S.factors(m,F,i-1,trade_ok=None,risk=bool(rk))
        if X is None:o[i]=[];continue
        bad=(m["listing_state"][i]>0)
        if fl=="app":bad|=m["guard"][i]>0
        else:
            v=MC[i-1];K=KO[i-1];ok=AL[i-1]&np.isfinite(v);tq,tk=np.quantile(v[ok&~K],PQ),np.quantile(v[ok&K],PK)
            bad|=~(CL[i-1]>=1000)|(~K&~(v>=tq))|(K&~(v>=tk))
        X=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)];o[i]=list(S.score(X,s_).dropna().sort_values().index[:30])
    return o
ORIG=S.simulate
def job(a):
    s_,f,n,rk,fl,dead,ph,k=a;D=S.reb_days(dates,"M")[ph::3] if ph is not None else S.reb_days(dates,f);d=[i+k for i in D if i+k<len(dates)];t=tgt(d,s_,rk,fl)
    r=(S.sim if dead else ORIG)(m,F,s_,f,n,close_tp=.2,targets=t,red=True,rebalance_days=d);e=r["curve"]
    return a,(r["cagr"]*100,r["mdd"]*100,sub(e,"2021-01-01"),r["yearly"]["2026"],r["yearly"]["2025"])
if __name__=="__main__":
    C=[]
    for s_,f,n,rk in ((3,"M",20,1),(0,"M",20,1),(6,"M",20,1),(0,"Q",10,1),(3,"Q",20,1),(3,"Q",20,0)):
        C+=[(s_,f,n,rk,"app",0,None,0),(s_,f,n,rk,"app",1,None,0),(s_,f,n,rk,"pct",1,None,0)]
        C+=[(s_,f,n,rk,"pct",1,p,k) for p in ((0,1,2) if f=="Q" else (None,)) for k in (0,1,2)]
    with Pool(2) as p:R=dict(p.map(job,list(dict.fromkeys(C)),chunksize=2))
    for s_,f,n,rk in ((3,"M",20,1),(0,"M",20,1),(6,"M",20,1),(0,"Q",10,1),(3,"Q",20,1),(3,"Q",20,0)):
        z=lambda x:" ".join("%+.1f"%q for q in x);print("\n",{3:"슈퍼가치",0:"초소형",6:"슈퍼퀄"}[s_],f,n,"희석빼기" if rk else "희석포함","| 앱 (연,낙폭,26,25)",app(s_,f,n,rk))
        print("  재현          ",z(R[(s_,f,n,rk,"app",0,None,0)]));print("  +상폐 0원     ",z(R[(s_,f,n,rk,"app",1,None,0)]));print("  +퇴출순위 제외 ",z(R[(s_,f,n,rk,"pct",1,None,0)]))
        L=[R[(s_,f,n,rk,"pct",1,p,k)] for p in ((0,1,2) if f=="Q" else (None,)) for k in (0,1,2)];print("  +교체시점 평균 ",z(np.mean(L,0)))
