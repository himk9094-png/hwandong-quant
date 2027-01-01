import sys,json;sys.path.insert(0,"../..")
import numpy as np
from backtest import smallcap as S,smallcap_app as A,listing_risk as L
S.SLIP=.005
m=S.load();m["cumidx"]=(1+m["ret"]).cumprod();F=S.fundamentals(m);m["risk"]=S.risk_matrix(m);d=m["dates"]
m["listing_state"]=L.build(S.STORE,d,m["codes"],d[-1],traded=((m["val"]>0)&m["alive"]).to_numpy())
m["tradable"]=(m["intra"].notna()&m["gap"].notna()&(m["val"]>0)).to_numpy()
m["guard"],sh=L.rank_guard(m,"20261227");A.band_cfg("S")
M=S.reb_days(d,"M");R={}
def sub(e,a):
    e=e[e.index>=a];return (e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100
for k in range(5):
    D=[i+k for i in M if i+k<len(d)];rk=A.rank_days(m,F,[2,0],D,True)
    for s,r,tp in((2,1,10),(2,1,20),(0,0,20)):
        for sl in(0,5,10,15,20,30):
            x=S.simulate(m,F,s,"M",10,rebalance_days=D,close_tp=tp/100,close_sl=sl/100,targets={i:v[s] for (i,q),v in rk.items() if q==r},red=True)
            R[s,tp,sl,k]=(x["cagr"]*100,x["mdd"]*100,sub(x["curve"],"2021-01-01"),x["cost"]*100)
for s,tp in((2,10),(2,20),(0,20)):
    for sl in(0,5,10,15,20,30):
        z=np.array([R[s,tp,sl,k] for k in range(5)]);b=np.array([R[s,tp,0,k] for k in range(5)]);print("파마" if s else "봇(초소형 희석포함)","익절",tp,"손절",sl,"첫날 %.1f/%.0f"%tuple(z[0,:2]),"평균 연%.1f 낙폭%.0f 21~%.1f 비용%.1f"%tuple(z.mean(0)),"나은횟수 연",(z[:,0]>b[:,0]).sum(),"낙폭",(z[:,1]>b[:,1]).sum())
