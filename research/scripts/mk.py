import subprocess,io,zipfile,pandas as pd,concurrent.futures as cf
B="https://data.binance.vision/data/futures/um/"
def rd(u):
    r=subprocess.run(["curl","-s","-f","-m","40",u],capture_output=True).stdout
    try:z=zipfile.ZipFile(io.BytesIO(r));d=pd.read_csv(z.open(z.namelist()[0]),header=None,low_memory=False);d=d[pd.to_numeric(d[0],errors="coerce").notna()].iloc[:,:6].astype(float);d.columns=list("tohlcv");return d
    except Exception:return None
s="ETH";U=[f"{B}monthly/markPriceKlines/{s}USDT/4h/{s}USDT-4h-{m}.zip" for m in pd.period_range("2019-11","2026-11",freq="M")]+[f"{B}daily/markPriceKlines/{s}USDT/4h/{s}USDT-4h-{x.date()}.zip" for x in pd.date_range("2026-12-01","2026-12-27")]
with cf.ThreadPoolExecutor(6) as p:R=[x for x in p.map(rd,U) if x is not None]
d=pd.concat(R).drop_duplicates("t").sort_values("t");d.index=pd.to_datetime(d.t,unit="ms");d.to_pickle("etf/ETHM_4h.pkl");print(len(d),d.index[0],d.index[-1],"빠진 봉",len(pd.date_range(d.index[0],d.index[-1],freq="4h"))-len(d))
