import numpy as np,pandas as pd,numba as nb,warnings;warnings.filterwarnings("ignore")
D=pd.read_pickle("etf/SOL_5m.pkl");o,h,l,c,v=[D[k].values for k in"ohlcv"];S=pd.Series
ch=lambda w:c/np.r_[np.full(w,np.nan),c[:-w]]-1
hi=lambda w:S(h).rolling(w).max().values;lo=lambda w:S(l).rolling(w).min().values
vr=(S(v).rolling(3).mean()/S(v).rolling(288).mean()).values;sd=S(ch(3)).rolling(2016).std().values
z15=ch(3)/sd;pos1=(c-lo(12))/np.maximum(hi(12)-lo(12),1e-9);pos4=(c-lo(48))/np.maximum(hi(48)-lo(48),1e-9)
@nb.njit
def sim(sig,o,h,l,c,tp,sl,mx,lad,step,fee,w):
    """sig: +1 롱,-1 숏. 다음 봉 시가. 분할 lad번(step% 불리해질 때마다). 평균단가 기준 익절은 지정가, 손절은 스톱"""
    n=len(c);e=1.;eq=np.empty(n);T=[];d=0
    for i in range(n):
        if d==0:
            if i>0 and sig[i-1]!=0:
                d=sig[i-1];k=1;q=w/lad;avg=o[i];first=o[i];t0=i;e0=e;e*=1-fee*q
        if d!=0:
            # 불리한 쪽 먼저
            while k<lad and ((d>0 and l[i]<=first*(1-step*k)) or (d<0 and h[i]>=first*(1+step*k))):
                px=first*(1-d*step*k);avg=(avg*k+px)/(k+1);k+=1;q=w*k/lad;e-=e0*fee*w/lad
            ex=0.
            s=avg*(1-d*sl);t=avg*(1+d*tp)
            if (d>0 and l[i]<=s) or (d<0 and h[i]>=s):ex=s if (o[i]-s)*d>0 else o[i]
            elif i>t0 and ((d>0 and h[i]>=t) or (d<0 and l[i]<=t)):ex=t if (t-o[i])*d>0 else o[i]
            elif i-t0>=mx:ex=c[i]
            if ex>0:
                r=d*(ex/avg-1);e+=e0*(q*r-fee*q);T.append(r-2*fee);d=0
        eq[i]=e if d==0 else e+e0*q*d*(c[i]/avg-1)
        if e<=.01:eq[i:]=max(e,0.0001);break
    return eq,np.array(T)
def st(e):
    e=S(e,D.index).resample("D").last().dropna();f=lambda x:(max(x.iloc[-1],1e-6)/x.iloc[0])**(365.25/(x.index[-1]-x.index[0]).days)*100-100
    return "연%6.1f 낙폭%4.0f | 20~21 %6.1f  22~26 %6.1f"%(f(e),(e/e.cummax()-1).min()*100,f(e[:"2021"]),f(e["2021-12-31":]))
def go(nm,L,Sh,**k):
    for lab,sg in(("현물(롱만)",np.where(L,1,0)),("롱+숏",np.where(L,1,np.where(Sh,-1,0)))):
        o_=[]
        for fee in(0.,.0005):
            e,T=sim(sg.astype(np.int64),o,h,l,c,k["tp"],k["sl"],k["mx"],k.get("lad",1),k.get("step",.01),fee,1.);o_.append("비용%.2f%% "%(fee*100)+st(e))
        print("%-26s %-8s"%(nm,lab)," || ".join(o_),"|| 승률%.0f 건당%+.3f%% 건/년%.0f"%((T>0).mean()*100,T.mean()*100,len(T)/6.4))
if __name__=="__main__":
    b=vr>=1.4
    go("초기형: 급락+거래량, +0.3/-0.5",(z15<=-1.5)&b&(pos1<.25),(z15>=1.5)&b&(pos1>.75),tp=.003,sl=.005,mx=12)
    go("초기형: 넓게 +0.6/-1",(z15<=-2)&b&(pos1<.25),(z15>=2)&b&(pos1>.75),tp=.006,sl=.01,mx=48)
    go("초기형: 거래량 3배",(z15<=-2)&(vr>=3)&(pos1<.25),(z15>=2)&(vr>=3)&(pos1>.75),tp=.006,sl=.01,mx=48)
    for step in(.007,.015):
        for sl in(.03,.07):go(f"후기형: 분할5, 간격{step:.1%} +2.4/-{sl:.0%}",(z15<=-2)&b&(pos4<.25)&(ch(288)<0),(z15>=2)&b&(pos4>.75)&(ch(288)>0),tp=.024,sl=sl,mx=288*4,lad=5,step=step)
    go("후기형: 1일-5%+거래량2배",(z15<=-2)&(vr>=2)&(ch(288)<-.05),(z15>=2)&(vr>=2)&(ch(288)>.05),tp=.024,sl=.07,mx=288*4,lad=5,step=.015)
    go("반대로: 급등 추격(거래량)",(z15>=2)&b&(pos4>.75),(z15<=-2)&b&(pos4<.25),tp=.024,sl=.01,mx=288)
    print("솔라나 보유",st(c/c[0]))
    print("신호 뒤 평균수익% (아무때 0 기준)");
    for nm,m in(("급락+거래량",(z15<=-2)&b&(pos1<.25)),("급락 거래량3배",(z15<=-2)&(vr>=3)),("급등+거래량",(z15>=2)&b&(pos1>.75))):
        for a,z in(("2020","2021"),("2022","2026")):
            t=(D.index>=a)&(D.index<str(int(z)+1));k=np.flatnonzero(m&t);k=k[k<len(c)-300];print(nm,a,len(k),[(w*5,round((c[k+w]/c[k]-1).mean()*100,3)) for w in(1,3,12,48,288)])
