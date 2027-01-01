import pandas as pd,numpy as np
S=pd.read_pickle("etf/ETH_4h.pkl")["2017-08":];Fu=pd.read_pickle("etf/ETHF_4h.pkl");fd=pd.read_pickle("etf/ETH_fund.pkl")
Mk=pd.read_pickle("etf/ETHM_4h.pkl")
# 청산·즉시손절은 마크 가격(없으면 현물)으로 판정
for k in "hl":Fu["m"+k]=Mk[k].reindex(Fu.index).fillna(S[k].reindex(Fu.index));S["m"+k]=S[k]
def run(x,lev,start,sl=.05,stop="종가",side=0,a=120,b=60,fee=.0005,slp=.0002,mm=.01):
    c,o,h,l=[x[k].values for k in"cohl"];mH,mL=x.mh.values,x.ml.values;hh=x.h.shift(1).rolling(a).max().values;ll=x.l.shift(1).rolling(a).min().values;xl=x.l.shift(1).rolling(b).min().values;xh=x.h.shift(1).rolling(b).max().values
    f=fd.groupby(fd.index.floor("4h")).sum().reindex(x.index);f=f.where(f.notna()|(x.index.hour%8!=0),.0001).fillna(0).values;i0=x.index.searchsorted(pd.Timestamp(start));E=1.;d=0;eq=[];T=[];k=fee+slp;lq=0;mn=[]
    def close(px,i,p):
        nonlocal E,d
        r=lev*(d*(px/en-1)-pay-k-k*px/en);E=max(E0*(1+r),1e-9);T.append((d,r,x.index[t0]));d=0
    for i in range(max(i0,a+2),len(x)):
        j=i-1
        if d and ((d>0 and c[j]<xl[j]) or (d<0 and c[j]>xh[j]) or (sl and d*(c[j]/en-1)<=-sl)):close(o[i],i,0)
        if not d and E>1e-6:
            n=1 if c[j]>hh[j] and side>=0 else -1 if c[j]<ll[j] and side<=0 else 0
            if n:d=n;en=o[i];E0=E;pay=0.;t0=i
        if d:
            ad=mL[i] if d>0 else mH[i]
            if stop=="즉시" and sl and d*(ad/en-1)<=-sl:
                s=en*(1-d*sl);close(s if d*(o[i]-s)>0 else o[i],i,0)
            elif 1+lev*(d*(ad/en-1)-pay)<=lev*mm:E=1e-9;T.append((d,-1.,x.index[t0]));lq+=1;d=0
            else:pay+=d*f[i]*o[i]/en
        eq.append(max(E0*(1+lev*(d*(c[i]/en-1)-pay-k)),1e-9) if d else E)
        if E<=1e-6:break
    return pd.Series(eq,x.index[max(i0,a+2):][:len(eq)]),T,lq
def st(z):
    e,T,q=z;f=lambda y:(y.iloc[-1]/y.iloc[0])**(365.25/(y.index[-1]-y.index[0]).days)*100-100;y=e.resample("YE").last();y=(y/y.shift(1).fillna(1)-1)*100;r=np.array([t[1] for t in T]);m=n=0
    for v in r:m=m+1 if v<=0 else 0;n=max(n,m)
    dd=e/e.cummax()-1;u=(e<e.cummax());g=(~u).cumsum();lg=max((t.index[-1]-t.index[0]).days for _,t in e.groupby(g))
    return "연%6.1f 낙폭%4.0f 최종%.1f배 승률%.0f 최악거래%.0f%% 연속패%d 회복최장%d일 청산%d | "%(f(e),dd.min()*100,e.iloc[-1],(r>0).mean()*100,r.min()*100,n,lg,q)+str({int(k.year):int(round(v)) for k,v in y.items()})
for nm,x,s0 in(("바이낸스 선물 2020~",Fu,"2020-01-01"),):
    print("==",nm,"보유 연%.1f 낙폭%.0f"%(lambda y:((y.iloc[-1]/y.iloc[0])**(365.25/(y.index[-1]-y.index[0]).days)*100-100,(y/y.cummax()-1).min()*100))(x.c[s0:]))
    for stp in("종가","즉시"):
        for L in(1,1.5,2,3,5):print(f"손절{stp} {L}배",st(run(x,L,s0,stop=stp)))
    print("2배 롱만",st(run(x,2,s0,side=1)));print("2배 숏만",st(run(x,2,s0,side=-1)));print("2배 손절없음",st(run(x,2,s0,sl=None)));print("2배 비용2배",st(run(x,2,s0,fee=.001,slp=.0004)))
print("설정 주변(선물 2020~, 2배, 종가 손절)")
for a,b in((60,30),(90,45),(120,60),(150,75),(180,90),(240,120)):
    print(a//6,b//6,*["| -%d%% %s"%(q*100,(lambda e:"%.0f/%.0f"%((e.iloc[-1])**(365.25/(e.index[-1]-e.index[0]).days)*100-100 if 0 else ((e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100),(e/e.cummax()-1).min()*100))(run(Fu,2,"2020-01-01",sl=q,a=a,b=b)[0])) for q in(.03,.05,.08)])
print("시작 시점별 2배(선물)",{y:"%.0f%%"%((run(Fu,2,f"{y}-01-01")[0].iloc[-1]-1)*100) for y in range(2020,2027)},"1배",{y:"%.0f%%"%((run(Fu,1,f"{y}-01-01")[0].iloc[-1]-1)*100) for y in range(2020,2027)})
