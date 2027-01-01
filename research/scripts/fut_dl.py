import subprocess,json,time,pandas as pd
R=[]
for p in range(1,70):
    t=subprocess.run(["curl","-s","-m","20","-A","Mozilla/5.0",f"https://m.stock.naver.com/api/index/FUT/price?pageSize=60&page={p}"],capture_output=True,text=True).stdout
    try:j=json.loads(t)
    except Exception:print("끝",p,t[:100]);break
    if not j:break
    R+=j
    if j[-1]["localTradedAt"][:10]<"2014-10-01":break
    time.sleep(.15)
f=lambda s:float(s.replace(",",""))
x=pd.DataFrame([[r["localTradedAt"][:10],f(r["openPrice"]),f(r["highPrice"]),f(r["lowPrice"]),f(r["closePrice"])] for r in R],columns=["d","o","h","l","c"]).drop_duplicates("d").set_index("d").sort_index();x.index=pd.to_datetime(x.index);x.to_pickle("fut200.pkl");print(len(x),x.head(2),x.tail(2));print("시가0",(x.o<=0).sum(),"이상",((x.o/x.c.shift()-1).abs()>.12).sum())
