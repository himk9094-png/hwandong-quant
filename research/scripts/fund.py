import subprocess,io,zipfile,pandas as pd,concurrent.futures as cf
def g(a):
    s,m=a;r=subprocess.run(["curl","-s","-f","-m","30",f"https://data.binance.vision/data/futures/um/monthly/fundingRate/{s}USDT/{s}USDT-fundingRate-{m}.zip"],capture_output=True).stdout
    try:z=zipfile.ZipFile(io.BytesIO(r));return pd.read_csv(z.open(z.namelist()[0]))
    except Exception:return None
for s in("ETH","SOL"):
    ms=[str(x) for x in pd.period_range("2020-01","2026-12",freq="M")]
    with cf.ThreadPoolExecutor(6) as p:R=[x for x in p.map(g,[(s,m) for m in ms]) if x is not None]
    if R:
        d=pd.concat(R);d.index=pd.to_datetime(d.calc_time,unit="ms").dt.round("h");f=d.last_funding_rate.astype(float);f=f[~f.index.duplicated()];f.to_pickle(f"etf/{s}_fund.pkl");print(s,len(f),f.index[0],f.index[-1],"연평균 %.1f%%"%(f.groupby(f.index.year).sum()*100).mean(),(f.groupby(f.index.year).sum()*100).round(1).to_dict())
    else:print(s,"펀딩 자료 없음")
