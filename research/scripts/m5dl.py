import pandas as pd,numpy as np,subprocess,json,os,time
E=pd.read_pickle("sang.pkl");Z=np.load("bk.npz",allow_pickle=True);d=[str(x) for x in Z["d"]];c=[str(x) for x in Z["c"]]
e=E[(E.i>=d.index("20261001"))&(E.hi>=.20)];g=e.groupby("k").kp.last();print(len(e),"사건",len(g),"종목");ok=0
for k,kp in g.items():
    f=f"m5s/{c[k]}.pkl"
    if os.path.exists(f):ok+=1;continue
    s=c[k]+(".KS" if kp else ".KQ");t=subprocess.run(["curl","-s","-m","20","-A","Mozilla/5.0",f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=60d&interval=5m"],capture_output=True,text=True).stdout
    try:
        r=json.loads(t)["chart"]["result"][0];q=r["indicators"]["quote"][0];x=pd.DataFrame({a:q[b] for a,b in zip("ohlcv",("open","high","low","close","volume"))},index=pd.to_datetime(r["timestamp"],unit="s")+pd.Timedelta(hours=9)).dropna();x.to_pickle(f);ok+=1
    except Exception as ex:
        if "Too Many" in t:print("제한");time.sleep(20)
    time.sleep(.12)
print("받음",ok)
