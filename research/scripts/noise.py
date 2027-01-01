import pandas as pd,numpy as np,glob
a=[]
for f in sorted(glob.glob("m5s/*.pkl"))+sorted(glob.glob("m5kr/*.pkl"))[:200]:
    try:x=pd.read_pickle(f)
    except Exception:continue
    if not hasattr(x,"index") or not isinstance(x.index,pd.DatetimeIndex) or "c" not in x:continue
    for k,b in x.groupby(x.index.date):
        t=b.index.hour*100+b.index.minute;p=b[t<=1510];
        if len(b)<50 or not len(p) or b.c.iloc[-1]<=0:continue
        a.append((b.c.iloc[-1]/p.c.iloc[-1]-1,b.h.max()/b.l.min()-1,p.v.sum()/max(b.v.sum(),1)))
a=pd.DataFrame(a,columns="e r vf".split());a=a[a.e.abs()<.15];print(len(a),"15:15 가격과 종가 차이: 표준편차 %.2f%%, 평균 %+.2f%%, 거래량 비율 %.2f"%(a.e.std()*100,a.e.mean()*100,a.vf.mean()));a["q"]=pd.qcut(a.r,5,labels=False);print(a.groupby("q").agg(r=("r","mean"),e=("e","std")).round(4));print("하루 폭 대비 비율",(a.e/a.r).std())
