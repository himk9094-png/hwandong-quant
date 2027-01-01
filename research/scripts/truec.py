import subprocess,io,zipfile,json,os,numpy as np,pandas as pd
from math import erf
from concurrent.futures import ThreadPoolExecutor
g=lambda u:subprocess.run(["curl","-s","-m","60","-f",u],capture_output=True).stdout
j=json.loads(g("https://data-api.binance.vision/api/v3/ticker/24hr"));S=[x["symbol"] for x in j if x["symbol"].endswith("USDT") and float(x["quoteVolume"])>3e5 and x["symbol"] not in("USDCUSDT","FDUSDUSDT","TUSDUSDT")];print("코인",len(S))
MS=("2026-09","2026-10","2026-11")
def dl(a):
    s,m=a;f=f"bn5/{s}-{m}.pkl"
    if os.path.exists(f):return
    b=g(f"https://data.binance.vision/data/spot/monthly/klines/{s}/5m/{s}-5m-{m}.zip")
    if b:
        z=zipfile.ZipFile(io.BytesIO(b));x=pd.read_csv(z.open(z.namelist()[0]),header=None,usecols=[0,1,2,3,4,5,9]);x.columns=["t","o","h","l","c","v","tb"];x.astype({k:"float32" for k in("o","h","l","c","v","tb")}).to_pickle(f)
with ThreadPoolExecutor(6) as ex:list(ex.map(dl,[(s,m) for s in S for m in MS]))
Phi=np.vectorize(lambda x:.5*(1+erf(x/2**.5)));R=[]
for s in S:
    X=[pd.read_pickle(f"bn5/{s}-{m}.pkl") for m in MS if os.path.exists(f"bn5/{s}-{m}.pkl")]
    if not X:continue
    x=pd.concat(X,ignore_index=True);c=x.c.astype(float);base=c.shift(1).rolling(288).min();up=c/c.shift(288)-1;w=lambda a,n=6:a.rolling(n).sum()
    r=c.pct_change();bvc=pd.Series(Phi((r/r.rolling(100).std()).clip(-5,5).fillna(0).values),x.index);T=w(x.tb)/w(x.v);B=w(bvc*x.v)/w(x.v)
    m=(up>.15)&(up<.6)&(x.v>0);k=np.flatnonzero(m.values)
    if not len(k):continue
    q=pd.DataFrame(dict(t=x.t.values[k],T=T.values[k],B=B.values[k]));P=x.o.shift(-1).values[k].astype(float)
    for h,n in((1,"5분"),(3,"15분"),(6,"30분"),(12,"60분"),(36,"3시간")):q[n]=(c.shift(-h).values[k]/P-1)
    R.append(q)
R=pd.concat(R).dropna();mid=R.t.median();ex=["5분","15분","30분","60분","3시간"];print("하루 +15~60% 급등 상태 시점",len(R),"전체",R[ex].mean().mul(100).round(3).to_dict(),"진짜와 추정 상관 %.2f"%R["T"].corr(R.B))
for f,nm in(("T","진짜 체결강도"),("B","봉으로 추정한 체결강도")):
    g_=pd.qcut(R[f].rank(method="first"),10,labels=False);print("[%s] 10등분"%nm)
    for q in(0,1,4,5,8,9):
        z=R[g_==q];s=z[f].mean();print("  %2d단계(%4.0f) "%(q+1,s/(1-s)*100)," ".join("%s %+.2f"%(k,z[k].mean()*100) for k in ex),"| 30분 앞%+.2f 뒤%+.2f"%(z["30분"][z.t<mid].mean()*100,z["30분"][z.t>=mid].mean()*100))
