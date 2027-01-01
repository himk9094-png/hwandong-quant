exec(open("lev2.py").read().split("def run(")[0])
def run(x,lev,start,w0=.25,mode="없음",gap=.02,mxn=4,sl=.05,slb="평균",a=120,b=60,fee=.0005,slp=.0002,mm=.01):
    """수량 = 진입 때 자산 E0 × lev × 비중. 종가 신호→다음 시가. 추가도 종가 확인→다음 시가. 손절은 종가 기준(평균단가 또는 첫 진입가)"""
    c,o,h,l=[x[k].values for k in"cohl"];mH,mL=x.mh.values,x.ml.values;hh=x.h.shift(1).rolling(a).max().values;ll=x.l.shift(1).rolling(a).min().values;xl=x.l.shift(1).rolling(b).min().values;xh=x.h.shift(1).rolling(b).max().values
    f=fd.groupby(fd.index.floor("4h")).sum().reindex(x.index);f=f.where(f.notna()|(x.index.hour%8!=0),.0001).fillna(0).values;i0=x.index.searchsorted(pd.Timestamp(start));E=1.;d=0;eq=[];T=[];k=fee+slp;lq=0;q=0.;ns=[];ex=[]
    for i in range(max(i0,a+2),len(x)):
        j=i-1
        if d:
            base=avg if slb=="평균" else first
            if (d>0 and c[j]<xl[j]) or (d<0 and c[j]>xh[j]) or (sl and d*(c[j]/base-1)<=-sl):
                E+=q*d*(o[i]-avg)-q*o[i]*k;T.append(E/E0-1);ns.append(n);d=0;q=0
            elif n<mxn and mode!="없음":
                mv=d*(c[j]/last-1)
                if (mode=="물타기" and mv<=-gap) or (mode=="불타기" and mv>=gap):
                    z=E0*lev*w0/o[i];E-=z*o[i]*k;avg=(avg*q+o[i]*z)/(q+z);q+=z;n+=1;last=o[i]
        if not d:
            s=1 if c[j]>hh[j] else -1 if c[j]<ll[j] else 0
            if s:d=s;E0=E;q=E0*lev*w0/o[i];E-=q*o[i]*k;avg=first=last=o[i];n=1
        if d:
            ad=mL[i] if d>0 else mH[i]
            if E+q*d*(ad-avg)<=q*ad*mm:E=1e-9;T.append(-1);lq+=1;d=0;q=0
            else:E-=d*f[i]*q*o[i]
        eq.append(max(E+q*d*(c[i]-avg),1e-9) if d else E);ex.append(q*c[i]/eq[-1] if d else 0)
        if eq[-1]<=1e-6:break
    return pd.Series(eq,x.index[max(i0,a+2):][:len(eq)]),np.array(T),lq,np.mean(ns),np.mean(ex)
def st(z):
    e,T,q,n,ex=z;f=(e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100;y=e.resample("YE").last();y=(y/y.shift(1).fillna(1)-1)*100
    return "연%6.1f 낙폭%4.0f 연/낙폭%.2f 승률%2.0f 최악%4.0f%% 평균%.1f번 노출%.2f 청산%d |"%(f,(e/e.cummax()-1).min()*100,f/-((e/e.cummax()-1).min()*100),(T>0).mean()*100,T.min()*100,n,ex,q)+str({int(k.year)%100:int(round(v)) for k,v in y.items()})
for L in(1,2):
  for nm,x,s in(("선물20~",Fu,"2020-01-01"),("현물18~",S,"2018-01-01")):
    print("==",L,"배",nm);print("한번에 100%      ",st(run(x,L,s,w0=1.)))
    for w,mx in((.25,4),(.10,10)):
        print(f"첫 {w:.0%}만          ",st(run(x,L,s,w0=w)))
        for g in(.01,.02,.03,.04,.05):print(f"첫 {w:.0%} 불타기 +{g:.0%}   ",st(run(x,L,s,w0=w,mxn=mx,mode="불타기",gap=g)))
        for g,sl,b in((.01,.05,"평균"),(.015,.05,"첫"),(.02,.10,"평균"),(.03,.15,"첫"),(.05,.30,"첫"),(.05,None,"평균")):print(f"첫 {w:.0%} 물타기 -{g:.1%} 손절{sl}{b}",st(run(x,L,s,w0=w,mxn=mx,mode="물타기",gap=g,sl=sl,slb=b)))
