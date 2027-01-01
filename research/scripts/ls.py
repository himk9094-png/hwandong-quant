import pandas as pd,numpy as np,os
def run(s,a,b,sl=None,side="both",fee=.0005,lev=1.,start="2018-01-01",fund=True,sslip=.0002):
    x=pd.read_pickle(f"etf/{s}_4h.pkl");c=x.c.values;o=x.o.values;h,l=x.h.values,x.l.values
    hh=x.h.shift(1).rolling(a).max().values;ll=x.l.shift(1).rolling(a).min().values;xl=x.l.shift(1).rolling(b).min().values;xh=x.h.shift(1).rolling(b).max().values
    fr=pd.Series(.0001,x.index[x.index.hour%8==0])
    if fund and os.path.exists(f"etf/{s}_fund.pkl"):
        f=pd.read_pickle(f"etf/{s}_fund.pkl");f=f.groupby(f.index.floor("4h")).sum();fr=f.combine_first(fr[fr.index<f.index[0]]) ;fr=pd.concat([fr[fr.index<=f.index[-1]],pd.Series(.0001,x.index[(x.index>f.index[-1])&(x.index.hour%8==0)])])
    fr=fr.reindex(x.index).fillna(0).values if fund else np.zeros(len(x));i0=max(x.index.searchsorted(pd.Timestamp(start)),a+2)
    E=1.;d=0;eq=[];T=[];k=fee+sslip
    for i in range(i0,len(x)):          # 종가 신호 → 다음 봉 시가. 진입 때 자산×lev만큼, 보유 중 수량 고정
        j=i-1
        if d and ((d>0 and c[j]<xl[j]) or (d<0 and c[j]>xh[j]) or (sl and d*(c[j]/en-1)<=-sl)):
            r=d*(o[i]/en-1);E=E0*(1+lev*(r-pay-2*k));T.append((d,r-pay-2*k));d=0
        if not d:
            n=1 if c[j]>hh[j] and side!="숏" else -1 if c[j]<ll[j] and side!="롱" else 0
            if n:d=n;en=o[i];E0=E;pay=0.
        if d:
            pay+=d*fr[i]*o[i]/en;w=E0*(1+lev*(d*(c[i]/en-1)-pay-k));lo=E0*(1+lev*(d*((l[i] if d>0 else h[i])/en-1)-pay))
            if lo<=E0*.02*lev:E=1e-6;eq.append(E);T.append((d,-1));break
            eq.append(w)
        else:eq.append(E)
    return pd.Series(eq,x.index[i0:i0+len(eq)]),T
f=lambda x:(x.iloc[-1]/x.iloc[0])**(365.25/(x.index[-1]-x.index[0]).days)*100-100
def show(n,z):
    e,T=z;r=np.array([t[1] for t in T]);L=[t[1] for t in T if t[0]>0];Sh=[t[1] for t in T if t[0]<0];y=e.resample("YE").last();y=(y/y.shift(1).fillna(1)-1)*100
    print("%-34s 연%6.1f 낙폭%4.0f 승률%3.0f 건/년%3.0f 롱평균%+.1f%% 숏평균%+.1f%%"%(n,f(e),(e/e.cummax()-1).min()*100,(r>0).mean()*100,len(r)/((e.index[-1]-e.index[0]).days/365.25),np.mean(L or [0])*100,np.mean(Sh or [0])*100),{int(k.year):int(round(v)) for k,v in y.items()})
for s,st in(("ETH","2018-01-01"),("SOL","2020-09-10")):
    x=pd.read_pickle(f"etf/{s}_4h.pkl").c[st:];print("==",s,"보유 연%.1f 낙폭%.0f"%(f(x),(x/x.cummax()-1).min()*100))
    for sd in("롱","숏","both"):show(f"20일/10일 {sd}",run(s,120,60,side=sd,start=st))
    show("20일/10일 양방향 손절-5%",run(s,120,60,.05,start=st));show("20일/10일 롱 손절-5%",run(s,120,60,.05,"롱",start=st));show("양방향 펀딩 없음",run(s,120,60,start=st,fund=False))
    for a,b in((60,30),(90,45),(180,90),(240,120)):show(f"{a//6}일/{b//6}일 양방향",run(s,a,b,start=st));show(f"{a//6}일/{b//6}일 롱만",run(s,a,b,side="롱",start=st))
    for L in(2.,3.,5.):show(f"20일/10일 양방향 {L:.0f}배",run(s,120,60,lev=L,start=st))
    for L in(2.,3.):show(f"20일/10일 롱만 {L:.0f}배",run(s,120,60,lev=L,side="롱",start=st))
