import subprocess,re,pandas as pd,time
L={"091170":"KODEX은행","102110":"TIGER200","117700":"KODEX건설","091180":"KODEX자동차","117460":"KODEX에너지화학","102960":"KODEX기계장비","117680":"KODEX철강","102970":"KODEX증권","140700":"KODEX보험","143860":"TIGER헬스케어","139260":"TIGER200IT","130680":"TIGER원유선물","101280":"KODEX일본","192090":"TIGER차이나CSI300","195930":"TIGER유로스탁스50","144600":"KODEX은선물","138910":"KODEX구리선물","137610":"TIGER농산물","143850":"TIGER S&P500선물","251340":"KODEX코스닥150선물인버스","305720":"KODEX2차전지","271060":"KODEX3대농산물"}
for c,n in L.items():
    x=subprocess.run(["curl","-s","-m","40",f"https://fchart.stock.naver.com/sise.nhn?symbol={c}&timeframe=day&count=6000&requestType=0"],capture_output=True).stdout.decode("euc-kr","ignore")
    r=[a.split("|") for a in re.findall(r'data="([^"]+)"',x)]
    d=pd.DataFrame(r,columns="d o h l c v".split())
    if len(d)==0:print(n,"없음",x[:100]);continue
    for k in"ohlcv":d[k]=pd.to_numeric(d[k],errors="coerce")
    d=d.set_index("d");d.to_pickle(f"etf/{c}.pkl");rt=d.c.pct_change()
    print(c,n,len(d),d.index[0],d.index[-1],"종가",d.c.iloc[-1],"최대등락 %.1f/%.1f"%(rt.max()*100,rt.min()*100),"o=0:",(d.o<=0).sum(),"거래대금20일 %.0f억"%((d.c*d.v)[-20:].mean()/1e8));time.sleep(.3)
