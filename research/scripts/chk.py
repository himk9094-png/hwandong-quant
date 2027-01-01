import sys,json;sys.path.insert(0,"../..")
import numpy as np
from backtest import smallcap as S,smallcap_app as A,listing_risk as L
S.SLIP=.005
m=S.load();m["cumidx"]=(1+m["ret"]).cumprod();F=S.fundamentals(m);m["risk"]=S.risk_matrix(m);d=m["dates"]
m["listing_state"]=L.build(S.STORE,d,m["codes"],d[-1],traded=((m["val"]>0)&m["alive"]).to_numpy())
m["tradable"]=(m["intra"].notna()&m["gap"].notna()&(m["val"]>0)).to_numpy()
m["guard"],sh=L.rank_guard(m,"20261227");A.band_cfg("S")
g={(x["s"],x["r"],x["tp"]):x for x in json.load(open("docs/smallcap.json"))["grid"] if (x["b"],x["red"],x["f"],x["n"])==("S",1,"M",10)}
M=S.reb_days(d,"M");R={}
for k in range(5):
    D=[i+k for i in M if i+k<len(d)];rk=A.rank_days(m,F,[2,3,0],D,True)
    for s,r in((2,1),(3,1),(0,0)):
        for tp in(10,20):
            x=S.simulate(m,F,s,"M",10,rebalance_days=D,close_tp=tp/100,targets={i:v[s] for (i,q),v in rk.items() if q==r},red=True)
            R[s,r,tp,k]=(x["cagr"]*100,x["mdd"]*100)
for s,r in((2,1),(3,1),(0,0)):
    for tp in(10,20):
        z=[R[s,r,tp,k] for k in range(5)];print({2:"파마LSV",3:"슈퍼가치",0:"초소형 희석포함"}[s],tp,"앱",g[s,r,tp]["cagr"],g[s,r,tp]["mdd"],"| 1~5일째",[round(a,1) for a,_ in z],"평균 %.1f"%np.mean([a for a,_ in z]),"낙폭",[round(b) for _,b in z],"%.0f"%np.mean([b for _,b in z]))
