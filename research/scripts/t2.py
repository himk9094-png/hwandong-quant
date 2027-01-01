import sys;sys.path.insert(0,"../..")
from turtle_ import *;import glob
from backtest import smallcap as S
K=pd.concat([pd.read_parquet(f,columns=["date","code","close","high","low"]) for f in sorted(glob.glob("../../store/krx/*.parquet"))])
m=S.load();C=m["close"].astype(float);d=m["dates"];al=m["alive"].values
mc=m["mcap"].where(m["alive"]);v20=m["val"].rolling(20).mean()
tx=np.array([S.sell_tax(x) for x in d]);import re
def uni(lo,hi,minval):
    r=mc.rank(axis=1,ascending=False);z=((r>lo)&(r<=hi)&(v20>=minval)).values
    out=np.zeros_like(z);key=[x[:6] for x in d];cur=z[0]
    for i in range(len(d)):
        if i==0 or key[i]!=key[i-1]:cur=z[i]
        out[i]=cur
    return out
g=m["cumidx"] if "cumidx" in m else (1+m["ret"].fillna(0)).cumprod()
for nm,lo,hi,mv,sl in(("시총 상위50",0,50,5e9,.0010),("시총 51~200위",50,200,3e9,.0015)):
    M=uni(lo,hi,mv);k=np.flatnonzero(M.any(axis=0));cs=[m["codes"][j] for j in k]
    adj=(g[cs]/C[cs]);q=K[K.code.isin(cs)];hi_=q.pivot(index="date",columns="code",values="high").reindex(index=d,columns=cs);lo_=q.pivot(index="date",columns="code",values="low").reindex(index=d,columns=cs)
    ok=(m["val"][cs]>0)&m["alive"][cs]
    c=g[cs].where(ok);o=(m["open"][cs].astype(float)*adj).where(ok);h=(hi_*adj).where(ok);l=(lo_*adj).where(ok);h=h.where(h>=c,c).where(h>=o,o) if False else np.maximum(np.maximum(h,c),o);l=np.minimum(np.minimum(l,c),o)
    P=dict(o=o,h=h,l=l,c=c,ix=pd.to_datetime(pd.Index(d)));mm=M[:,k];print(nm,"종목",len(cs),"일평균",mm.sum(1).mean().round(0))
    e=(1+m["ret"][cs].where(pd.DataFrame(np.vstack([mm[:1],mm[:-1]]),index=d,columns=cs)).mean(axis=1)).cumprod();e.index=P["ix"];show("  같은 종목 고르게 보유",(e[e.index>="2016-10-01"],[(0.,1)],1))
    for a,b in((10,5),(20,10),(55,20)):
        for md in("장중","종가"):
            for rk in(.005,.01):show(f"  터틀 {a}/{b} {md} 위험{rk:.1%}",turtle(P,a,b,"2016-10-01",risk=rk,cost=sl+S.COMM,sell=tx,mem=mm,mode=md,cap=.1))
    show("  터틀 55/20 장중 +200일선",turtle(P,55,20,"2016-10-01",risk=.005,cost=sl+S.COMM,sell=tx,mem=mm,cap=.1,trend=200))
