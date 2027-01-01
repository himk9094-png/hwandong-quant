import pandas as pd,numpy as np
k=pd.read_parquet("../../store/krx/2026.parquet");p=k[(k.mkt=="P")]
for d in("20260729","20260730","20260731","20260803","20260804"):
    x=p[p.date==d];w=x.mcap/(1+x.chg/100);t=x.nlargest(200,"mcap");wt=t.mcap/(1+t.chg/100);print(d,len(x),"시총가중 상위200 %.1f%%"%(((t.mcap.sum()/wt.sum())-1)*100),"중앙값",round(x.chg.median(),2),x[x.code.isin(["005930","000660"])][["name","close","chg"]].values.tolist())
import urllib.request,json
for s in("069500","102110"):
    r=json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}.KS?interval=1d&period1=1785024000&period2=1786060800",headers={"User-Agent":"Mozilla/5.0"})))["chart"]["result"][0];q=r["indicators"]["quote"][0];print(s,[(str(pd.to_datetime(t,unit="s").date()),q["open"][i],q["close"][i],q["volume"][i]) for i,t in enumerate(r["timestamp"])])
