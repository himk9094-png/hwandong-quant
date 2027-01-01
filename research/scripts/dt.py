import sys;sys.path.insert(0,"../..")
import numpy as np,pandas as pd,glob,warnings;warnings.filterwarnings("ignore")
from backtest import smallcap as S,listing_risk as L
m=S.load();d=m["dates"];cs=m["codes"];T=len(d);dt=pd.to_datetime(pd.Index(d))
K=pd.concat([pd.read_parquet(f,columns=["date","code","open","close","high","low"]) for f in sorted(glob.glob("../../store/krx/*.parquet"))])
pv=lambda c:K.pivot_table(index="date",columns="code",values=c,aggfunc="last").reindex(index=d,columns=cs).astype(float).values
O,H,Lo,C=[pv(c) for c in("open","high","low","close")]
ret=m["ret"].astype(float).values.copy();gap=m["gap"].astype(float).values;intra=m["intra"].astype(float).values;V=m["val"].astype(float).fillna(0).values;al=m["alive"].values
ok=al&(V>0)&(O>0)&np.isfinite(gap)&np.isfinite(intra);bad=np.abs(ret)>.305;ok&=~bad;ret[~ok]=np.nan;gap=np.where(ok,gap,np.nan);intra=np.where(ok,intra,np.nan)
ls=L.build(S.STORE,d,cs,d[-1],traded=ok);clean=~(ls[:T]>0)
P=(1+pd.DataFrame(ret).fillna(0)).cumprod().values;ma=lambda n:pd.DataFrame(P).rolling(n).mean().values
v20=pd.DataFrame(V).shift(1).rolling(20).mean().values;vr=V/v20;pos=(C-Lo)/np.where(H>Lo,H-Lo,np.nan)
sh=lambda x,n=1:np.vstack([np.full((n,x.shape[1]),np.nan if x.dtype!=bool else False),x[:-n]]).astype(x.dtype)
tax=np.array([S.sell_tax(x) for x in d]);SL=.001;fee=lambda i:2*S.COMM+2*SL+tax[i]
i0=dt.searchsorted(pd.Timestamp("2016-10-01"))
def stat(eq):
    e=pd.Series(eq,dt[i0:i0+len(eq)]);f=lambda x:(x.iloc[-1]/x.iloc[0])**(365.25/(x.index[-1]-x.index[0]).days)*100-100
    return f(e),(e/e.cummax()-1).min()*100,f(e[:"2020"]),f(e["2020-12-30":"2024"]),f(e["2024-12-30":"2025"]),(e.iloc[-1]/e[:"2025"].iloc[-1]-1)*100
def one(nm,sig,rk,r,n=5):    # 하루짜리: sig[i]=i일 매수판정, r[i]=그 거래 총수익(비용 전)
    eq=[];e=1.;A=[];G=[]
    for i in range(i0,T):
        k=np.flatnonzero(sig[i]&np.isfinite(r[i]))
        if len(k):
            G+=list(r[i,k]);k=k[np.argsort(-rk[i,k])][:n];x=r[i,k]-fee(i);A+=list(x);e*=1+x.sum()/n
        eq.append(e)
    A=np.array(A);G=np.array(G);s=stat(eq);print("%-36s 연%6.1f 낙폭%5.0f [~20 %6.1f 21~24 %6.1f 25 %6.1f 26 %6.1f] 승률%3.0f 건당 전%+.2f%% 후%+.2f%% 건/년%4.0f 전체신호%d 평균%+.2f%%"%(nm,*s,(A>0).mean()*100,(A.mean()+np.mean([fee(i) for i in range(i0,T)]))*100,A.mean()*100,len(A)/10.2,len(G),G.mean()*100),flush=True)
liq=v20>=5e9;nxt=np.vstack([gap[1:],np.full((1,len(cs)),np.nan)]);nd=np.vstack([ret[1:],np.full((1,len(cs)),np.nan)]);B=ok&clean&liq
if __name__=="__main__":
    print("평균 비용 %.2f%%"%(np.mean([fee(i) for i in range(i0,T)])*100),"최근 %.2f%%"%(fee(T-1)*100))
    lim=ret<.28
    print("== 종가 매수 → 다음날 시가 매도")
    r1=sh(ma(20)) 
    big=pd.DataFrame(np.where(B,V,np.nan)).rank(axis=1,ascending=False).values
    one("거래대금 상위5 무조건",B&(big<=5),V,nxt)
    for a,b in((.03,.10),(.05,.15),(.10,.20),(.15,.28)):
        one(f"당일 +{a:.0%}~{b:.0%}, 고가 마감, 대금2배",B&(ret>=a)&(ret<b)&(pos>=.8)&(vr>=2),V,nxt)
    one("당일+5~20% 고가마감 +20일신고가",B&(ret>=.05)&(ret<.2)&(pos>=.8)&(vr>=2)&(P>=pd.DataFrame(P).rolling(20).max().values),V,nxt)
    one("당일+5~20% 윗꼬리(고가대비 밀림)",B&(ret>=.05)&(ret<.2)&(pos<.5)&(vr>=2),V,nxt)
    one("당일 -10% 이하 급락",B&(ret<=-.10)&(ret>-.29),V,nxt);one("당일 -10% 이하 급락→다음날 종가",B&(ret<=-.10)&(ret>-.29),V,nd)
    print("== 시가 매수 → 당일 종가 매도")
    Bp=ok&sh(B)
    for a,b in((.02,.05),(.05,.10),(.10,.25)):one(f"갭상승 +{a:.0%}~{b:.0%}",Bp&(gap>=a)&(gap<b),sh(V),intra)
    for a,b in((-.05,-.02),(-.10,-.05),(-.28,-.10)):one(f"갭하락 {b:.0%}~{a:.0%}",Bp&(gap>=a)&(gap<b),sh(V),intra)
    one("전날+10%이상 후 갭하락-2~-7%",Bp&(sh(ret)>=.10)&(gap<=-.02)&(gap>-.07),sh(V),intra)
    print("== 변동성 돌파(시가+k×전일폭 돌파 매수 → 다음날 시가 매도)")
    adj=O/np.where(C>0,C,np.nan)
    for k in(.5,.8):
        rg=sh((H-Lo)/C)*np.where(ok,C/(1+ret),np.nan);tg=O+k*rg;hit=Bp&(H>=tg)&(tg>0)&(rg>0);rr=C/tg*(1+nxt)-1
        one(f"거래대금 상위30, k{k}",hit&(sh(big)<=30),sh(V),np.where(tg/O<1.29,rr,np.nan))
        one(f"거래대금 상위30, k{k}, 20일선 위",hit&(sh(big)<=30)&(sh(P)>sh(ma(20))),sh(V),rr)
