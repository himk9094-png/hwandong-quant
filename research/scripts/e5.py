import subprocess,json,pandas as pd,concurrent.futures as cf
def g(t):
    for _ in range(4):
        try:
            x=json.loads(subprocess.run(["curl","-s","-m","30",f"https://data-api.binance.vision/api/v3/klines?symbol=ETHUSDT&interval=5m&limit=1000&startTime={t}"],capture_output=True).stdout)
            if isinstance(x,list):return x
        except Exception:pass
    return []
S=1514764800000;st=300000*1000;N=1798416000000
with cf.ThreadPoolExecutor(6) as p:R=[y for x in p.map(g,range(S,N,st)) for y in x]
d=pd.DataFrame(R).iloc[:,:6].astype(float);d.columns=list("tohlcv");d=d.drop_duplicates("t").sort_values("t");d.index=pd.to_datetime(d.t,unit="ms");d.to_pickle("etf/ETH_5m.pkl");print(len(d),d.index[0],d.index[-1])
