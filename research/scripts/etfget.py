import subprocess,re,pandas as pd,time
L={"069500":"KODEX200","229200":"KODEX코스닥150","122630":"KODEX레버리지","233740":"KODEX코스닥150레버리지","114800":"KODEX인버스","360750":"TIGER S&P500","133690":"TIGER나스닥100","132030":"KODEX골드선물","148070":"KIWOOM국고채10년","261240":"KODEX달러선물","091160":"KODEX반도체","153130":"KODEX단기채권"}
for c,n in L.items():
    x=subprocess.run(["curl","-s","-m","40",f"https://fchart.stock.naver.com/sise.nhn?symbol={c}&timeframe=day&count=3000&requestType=0"],capture_output=True).stdout.decode("euc-kr","ignore")
    r=[a.split("|") for a in re.findall(r'data="([^"]+)"',x)]
    d=pd.DataFrame(r,columns="d o h l c v".split())
    if len(d)==0:print(n,"없음",x[:100]);continue
    for k in"ohlcv":d[k]=pd.to_numeric(d[k],errors="coerce")
    d=d.set_index("d");d.to_pickle(f"etf/{c}.pkl");rt=d.c.pct_change()
    print(c,n,len(d),d.index[0],d.index[-1],"종가",d.c.iloc[-1],"최대등락 %.1f/%.1f"%(rt.max()*100,rt.min()*100),"o=0:",(d.o<=0).sum(),"거래대금20일 %.0f억"%((d.c*d.v)[-20:].mean()/1e8));time.sleep(.3)
