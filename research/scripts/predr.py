import numpy as np,pandas as pd,sys,warnings;warnings.filterwarnings("ignore")
sys.path.insert(0,"../..")
from backtest import smallcap as S
Y=pd.read_pickle("pred.pkl");Z=np.load("bk.npz",allow_pickle=True);d=[str(x) for x in Z["d"]];Y["tax"]=np.array([S.sell_tax(x) for x in d])[np.minimum(Y.i+1,len(d)-1)]
Y["c1"]=Y.r1;days=Y.i.nunique();yrs=days/245.5
def tp(z,t,s=None):
    # 종가 매수, 다음 날: 시가가 목표↑면 시가, 고가 닿으면 목표, 아니면 종가. 손절 있으면 손절 먼저 본다(불리하게)
    r=np.where(z.g1>=t,z.g1,np.where(z.h1>=t,t,z.r1))
    if s:r=np.where(z.g1<=-s,z.g1,np.where((z.l1<=-s)&(z.g1<t),-s,r))
    return r
base=(Y.h1>=.1).mean()*100;print("기간",d[Y.i.min()],"~",d[Y.i.max()],"| 아무거나 골랐을 때 내일 고가 +10%%: %.1f%%"%base)
def ev(z,nm,n):
    c0=z.tax+.0003;ex={"시가매도":z.g1.values,"+3%익절/종가":tp(z,.03),"+5%익절/종가":tp(z,.05),"+10%익절/종가":tp(z,.10),"+5%/-3%":tp(z,.05,.03),"종가매도":z.r1.values}
    print("\n[%s] 하루 %d개 | 내일 고가 +10%% 적중 %.0f%%, +5%% 닿음 %.0f%%, 거래대금 2배↑ %.0f%%, 저가 -5%%↓ %.0f%%"%(nm,n,(z.h1>=.1).mean()*100,(z.h1>=.05).mean()*100,(z.v1>=np.log(2)).mean()*100,(z.l1<=-.05).mean()*100))
    for k,r in ex.items():
        q=pd.DataFrame(dict(i=z.i.values,r=r,c=c0.values,y=z.yr.values));o=[]
        for s in(0,.001,.0025):
            e=(q.r-q.c-2*s).groupby(q.i).mean();v=np.cumprod(1+e.values);o.append("%.1f/%.0f"%((max(v[-1],1e-9)**(1/yrs)-1)*100,(v/np.maximum.accumulate(v)-1).min()*100))
        print("   %-14s 건당 총 %+.2f%% (19~22 %+.2f, 23~26 %+.2f) 승률 %.0f%% | 연수익/낙폭 밀림0 %s, 0.1%% %s, 0.25%% %s"%(k,q.r.mean()*100,q.r[q.y<=2022].mean()*100,q.r[q.y>2022].mean()*100,(q.r>0).mean()*100,*o))
for liq,nm in((0,"전체"),(1e9,"평소대금 10억↑"),(5e9,"평소대금 50억↑")):
    W=Y[Y.v20>=liq]
    for p in("급등","밤","하루"):
        for n in(10,) if liq else(5,10,30):
            z=W[W.groupby("i")["p_"+p].rank(ascending=False,method="first")<=n];ev(z,f"{nm} · '{p}' 예측 상위",n)
z=Y[Y.groupby("i")["p_밤"].rank(ascending=False,method="first")<=10];print("\n연도별 '밤' 상위10 시가매도 건당 총",z.groupby("yr").g1.mean().mul(100).round(2).to_dict())
