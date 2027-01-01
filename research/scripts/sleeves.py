import io,contextlib,pickle
with contextlib.redirect_stdout(io.StringIO()):
    from panic3 import *
from backtest import daynight as N
import datetime as dt
out={}
c0=cand(a&P20,ra);E_=[];
for k in range(41):
    rk=ra+np.where(np.isfinite(ra),np.random.default_rng(k).normal(0,.08,ra.shape),0) if k else ra;z,e,r,inv=g2(cand(a&P20,rk),10,.2,.2,40);E_.append((z[0],e,inv))
E_.sort(key=lambda x:x[0]);m_=E_[20];ix_=DT[i0:i1+1];out["급락"]=pd.Series(np.r_[0,m_[1][1:]/m_[1][:-1]-1],ix_);out["급락_비중"]=pd.Series(m_[2],ix_);print("급락 중간값",round(m_[0],1))
bars=N.kr_bars(dt.datetime(2027,1,1,1));us,_=N.us_closes();mv=N.us_moves([b["d"] for b in bars],us)
base=N.cost
for nm,ad in(("",0.),("_밀림",.0005)):
    N.cost=lambda p,ad=ad:base(p)+ad
    for k,nt in(("낮밤",True),("낮만",False)):
        L=N.run(bars,mv,dt.date(2016,10,1),nt)["log"];out[k+nm]=pd.Series([x["r"] for x in L],pd.to_datetime([x["d"] for x in L]))
for n in("KODEX200","반도체"):out[n]=pd.Series(E[n][2],DT)
out["과매도"]=pd.Series(os_,DT)
pickle.dump(out,open("sleeves.pkl","wb"));g_=lambda s:(1+s["2016-10-04":"2026-12-24"]).prod()**(1/10.22)*100-100
print({k:round(g_(v),1) for k,v in out.items() if k not in("급락_비중","과매도")})
