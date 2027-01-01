import subprocess,io,zipfile,numpy as np,pandas as pd
from math import erf
def get(u):
    r=subprocess.run(["curl","-s","-m","120","-f",u],capture_output=True);return r.stdout if r.returncode==0 else None
def z(u):
    b=get(u)
    if not b:return None
    f=zipfile.ZipFile(io.BytesIO(b));return f.open(f.namelist()[0])
B="https://data.binance.vision/data/spot"
print("== 5분봉으로 흉내 낸 체결강도 vs 진짜(바이낸스는 매수체결량을 줌), 30분 창")
Phi=np.vectorize(lambda x:.5*(1+erf(x/2**.5)))
for s in("PEPEUSDT","DOGEUSDT","SHIBUSDT","SOLUSDT","WIFUSDT","BONKUSDT"):
    X=[]
    for m in("2026-10","2026-11"):
        f=z(f"{B}/monthly/klines/{s}/5m/{s}-5m-{m}.zip")
        if f:X.append(pd.read_csv(f,header=None))
    if not X:print(s,"없음");continue
    x=pd.concat(X);o,h,l,c,v,tb=[x[i].astype(float) for i in(1,2,3,4,5,9)];w=lambda a:a.rolling(6).sum()
    true=w(tb)/w(v);clv=((c-l)/(h-l).replace(0,np.nan)).fillna(.5);sg=(np.sign(c-o)+1)/2;r=c.pct_change();bvc=pd.Series(Phi((r/r.rolling(100).std()).fillna(0).values),c.index)
    P={"봉 색깔":w(sg*v)/w(v),"봉 안 위치":w(clv*v)/w(v),"BVC":w(bvc*v)/w(v)}
    print("%-9s"%s," ".join("%s 상관 %.2f"%(k,p.corr(true)) for k,p in P.items()),"| 진짜 체결강도 상위10%% 평균 %.0f, 전체 %.0f"%((true[true>true.quantile(.9)]/(1-true[true>true.quantile(.9)])).mean()*100,(true/(1-true)).median()*100))
print("\n== 토스 방식(가격·수량만 오는 체결을 틱 규칙으로 매수/매도 추정) 정확도, 하루치 실제 체결")
for s in("PEPEUSDT","BONKUSDT","WIFUSDT","DOGEUSDT"):
    f=z(f"{B}/daily/aggTrades/{s}/{s}-aggTrades-2026-12-15.zip")
    if f is None:print(s,"없음");continue
    x=pd.read_csv(f,header=None);p=x[1].astype(float).values;q=x[2].astype(float).values;buy=~x[6].astype(str).str.lower().eq("true").values;ts=x[5].values
    if ts[0]>1e14:ts=ts//1000
    dp=np.sign(np.r_[0,np.diff(p)]);sgn=pd.Series(np.where(dp==0,np.nan,dp)).ffill().fillna(1).values>0
    acc=(sgn==buy).mean();va=q[sgn==buy].sum()/q.sum();mn=ts//300000;g=pd.DataFrame(dict(m=mn,t=q*buy,e=q*sgn,q=q)).groupby("m").sum();a=(g.t/g.q);b=(g.e/g.q)
    # 50건 창만 몇 초마다 보는 경우(체결 누락)
    k=ts//1000;keep=np.zeros(len(p),bool);sec=pd.Series(np.arange(len(p))).groupby(k//5).tail(50).values;keep[sec]=True;gg=pd.DataFrame(dict(m=mn[keep],e=(q*sgn)[keep],q=q[keep])).groupby("m").sum();bb=(gg.e/gg.q).reindex(g.index)
    print("%-9s 체결 %d건 틱크기 %.3f%% | 건수 정확도 %.0f%% 수량 %.0f%% | 5분 체결강도 상관 %.2f | 5초마다 50건만 봤을 때 상관 %.2f (담긴 비율 %.0f%%)"%(s,len(p),np.min(np.diff(np.unique(p)))/p.mean()*100,acc*100,va*100,a.corr(b),a.corr(bb),keep.mean()*100))
