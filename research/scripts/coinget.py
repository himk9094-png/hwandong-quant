import subprocess,json,pandas as pd,time
for s in("BTC","ETH","SOL","XRP"):
  for iv in("1d","4h"):
    t=1483228800000;R=[]
    while True:
        x=json.loads(subprocess.run(["curl","-s","-m","30",f"https://data-api.binance.vision/api/v3/klines?symbol={s}USDT&interval={iv}&limit=1000&startTime={t}"],capture_output=True).stdout)
        if not x:break
        R+=x;t=x[-1][0]+1
        if len(x)<1000:break
    d=pd.DataFrame(R).iloc[:-1,:6].astype(float);d.columns=list("tohlcv");d.index=pd.to_datetime(d.t,unit="ms");d.to_pickle(f"etf/{s}_{iv}.pkl");print(s,iv,len(d),d.index[0],d.index[-1])
