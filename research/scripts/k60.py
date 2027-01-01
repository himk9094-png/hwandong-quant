import json,urllib.request,time,pickle,os,pandas as pd
from secbt import PK,nm
def g(t):
    for k in range(4):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}.KS?interval=60m&range=730d",headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0]
            q=r["indicators"]["quote"][0];return pd.DataFrame({x:q[x] for x in("open","high","low","close","volume")},index=pd.to_datetime(r["timestamp"],unit="s")+pd.Timedelta(hours=9)).dropna()
        except Exception as e:x=e;time.sleep(3*(k+1))
    print("실패",t,x)
O={}
for s,a,b in PK+[("지수","069500",None)]:
    for n in(a,b):
        if n:
            c=nm.get(n,n);z=g(c)
            if z is not None:O[c]=z
            time.sleep(.5)
pickle.dump(O,open("kr60/d.pkl","wb"));print(len(O))
for c in list(O)[:3]+["069500"]:print(c,len(O[c]),O[c].index[0],O[c].index[-1]);
x=O["005930"] if "005930" in O else O[list(O)[0]];print(x.tail(8).to_string());print(x.groupby(x.index.date).size().value_counts().to_string())
