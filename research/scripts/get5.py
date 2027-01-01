import pandas as pd,numpy as np,json,urllib.request,time,pickle
from concurrent.futures import ThreadPoolExecutor
K=pd.read_parquet("../../store/krx/2026.parquet")
for q in("date","code","mkt","name"):
    if q in K:K[q]=K[q].astype(str)
print(K.columns.tolist(),K.date.max())
K=K[K.code.str.endswith("0")&~K.name.str.contains("스팩|리츠|KODEX|TIGER|ETN|호스팩|인버스|레버리지")];vc="val" if "val" in K else "value"
D=sorted(K.date.unique())[-65:];K=K[K.date.isin(D)];K["rv"]=K.groupby("date")[vc].rank(ascending=False)
A=K[K.rv<=40];B=K[(K.chg>=8)&(K[vc]>=2e10)]
Z=np.load("liq.npz",allow_pickle=True);d=list(Z["d"]);c=Z["c"];v=Z["v20"];F=set()
for i,x in enumerate(d):
    if x in D:
        pass
U=(Z["U_소형"]>0)|(Z["U_중형"]>0)|(Z["U_대형"]>0)
for i,x in enumerate(d):
    if x in D:p=np.flatnonzero(U[i]);F|={(x,c[k]) for k in p[np.argsort(-v[i,p])[:40]]}
S={"거래대금상위40":set(zip(A.date,A.code)),"전일급등(+8%·200억)":set(zip(B.date,B.code)),"퀀트상위+유동성40":F}
cnt=pd.Series([y for s in S.values() for _,y in s]).value_counts();T=list(cnt.index[:420]);mk=dict(zip(K.code,K.mkt));print({a:len({y for _,y in s}) for a,s in S.items()},"받을 종목",len(T))
def g(t):
    s=t+(".KS" if mk.get(t)=="P" else ".KQ")
    for k in range(4):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=5m&range=60d",headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0];q=r["indicators"]["quote"][0]
            return t,pd.DataFrame({x:q[x] for x in("open","high","low","close","volume")},index=pd.to_datetime(r["timestamp"],unit="s")+pd.Timedelta(hours=9)).dropna()
        except Exception as e:time.sleep(2*(k+1))
    return t,None
with ThreadPoolExecutor(3) as ex:R=dict(ex.map(g,T))
R={a:b for a,b in R.items() if b is not None and len(b)>200};pickle.dump((R,S,D),open("m5kr/d.pkl","wb"));x=next(iter(R.values()));print(len(R),x.index[0],x.index[-1],x.groupby(x.index.date).size().median());print(x.tail(3))
