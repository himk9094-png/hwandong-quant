import subprocess,json,pandas as pd,sys,time
def get(t):
    for s in(".K",".O",".N",""):
        x=subprocess.run(["curl","-s","-m","30",f"https://api.stock.naver.com/chart/foreign/item/{t}{s}/day?startDateTime=200501010000&endDateTime=202612280000"],capture_output=True).stdout
        try:x=json.loads(x)
        except Exception:continue
        if isinstance(x,list) and len(x)>5:
            d=pd.DataFrame(x).set_index("localDate");d=d[["openPrice","highPrice","lowPrice","closePrice","accumulatedTradingVolume"]].astype(float);d.columns=list("ohlcv");d.to_pickle(f"etf/{t}.pkl");r=d.c.pct_change();print(t+s,len(d),d.index[0],d.index[-1],"종가",d.c.iloc[-1],"등락 %.0f/%.0f"%(r.max()*100,r.min()*100));return
    print(t,"없음")
for t in sys.argv[1:]:get(t);time.sleep(.2)
