import json,subprocess,pandas as pd,numpy as np,os
def bn(s,st):
    f=f"kd_{s}.json"
    if not os.path.exists(f):
        o=[];t=int(pd.Timestamp(st,tz="UTC").value//10**6)
        while 1:
            j=json.loads(subprocess.check_output(["curl","-s","-m","40",f"https://data-api.binance.vision/api/v3/klines?symbol={s}USDT&interval=1d&startTime={t}&limit=1000"]))
            if not j:break
            o+=[[x[0],float(x[4])] for x in j]
            if len(j)<1000:break
            t=j[-1][6]+1
        json.dump(o,open(f,"w"))
    a=json.load(open(f));return pd.Series([x[1] for x in a],pd.to_datetime([x[0] for x in a],unit="ms"))
def full(c,s):
    b=bn(s,"2017-08-17")
    try:
        d=pd.read_csv(f"cm_{c}.csv",usecols=["time","PriceUSD"]);d=pd.Series(d.PriceUSD.values,pd.to_datetime(d.time)).dropna();print(c,"옛 자료",d.index[0].date(),d.index[-1].date());b=pd.concat([d[d.index<b.index[0]],b])
    except Exception as e:print(c,e)
    return b
P={"BTC":full("btc","BTC"),"ETH":full("eth","ETH"),"SOL":bn("SOL","2020-08-11")}
import pickle;pickle.dump(P,open("cyc.pkl","wb"))
for k,p in P.items():
    y=p.groupby(p.index.year).last();y0=pd.concat([pd.Series({y.index[0]-1:p.iloc[0]}),y]);r=(y0.pct_change().dropna()*100).round(0).astype(int);print(k,p.index[0].date(),p.index[-1].date(),r.to_dict())
    for a,b in(("2013-06","2015-12"),("2017-06","2019-06"),("2021-01","2023-06"),("2024-06","2026-12")):
        q=p[a:b]
        if len(q)>100:
            hi=q.idxmax();lo=q[hi:].idxmin();print("   꼭대기",hi.date(),round(q[hi]),"바닥",lo.date(),round(q[lo]),"%.0f%%"%((q[lo]/q[hi]-1)*100),(lo-hi).days,"일")
