import sys;sys.path.insert(0,"../..")
import numpy as np,pandas as pd
from backtest import smallcap as S,listing_risk as L
m=S.load();F=S.fundamentals(m);m["risk"]=S.risk_matrix(m);m["cumidx"]=(1+m["ret"]).cumprod();d=m["dates"]
ls=L.build(S.STORE,d,m["codes"],d[-1],traded=((m["val"]>0)&m["alive"]).to_numpy())[len(d)]
mc=m["mcap"].iloc[-1];cl=m["close"].iloc[-1];K=m["kospi"].iloc[-1].fillna(False).astype(bool)
S.CAP_LO,S.SMALL_Q=0.,.2
X=S.factors(m,F,len(d)-1,risk=False)
def lst(kq,kp):
    bad=(ls>0)|(cl.values<1000)|((~K&(mc<kq))|(K&(mc<kp))).values
    Y=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)];r=list(S.score(Y,0).dropna().sort_values().index[:10])
    return [f"{m['names'].get(c)}({mc[c]/1e8:.0f}{'P' if K[c] else 'Q'})" for c in r]
for a in((300e8,0),(200e8,0),(200e8,300e8)):print([x/1e8 for x in a],lst(*a))
