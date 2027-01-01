import pandas as pd,numpy as np,re,urllib.request,pickle,os
N={"069500":"KODEX200","229200":"KODEX코스닥150","122630":"KODEX레버리지","233740":"KODEX코스닥150레버","114800":"KODEX인버스","251340":"KODEX코스닥150인버스","252670":"KODEX200선물인버스2X","091160":"KODEX반도체","091170":"KODEX은행","091180":"KODEX자동차","102970":"KODEX증권","305720":"KODEX2차전지","143860":"TIGER헬스케어","139260":"TIGER200IT","117700":"KODEX건설","117460":"KODEX에너지화학","117680":"KODEX철강","133690":"TIGER나스닥100","360750":"TIGER S&P500"}
def get(c):
    t=urllib.request.urlopen(urllib.request.Request(f"https://fchart.stock.naver.com/sise.nhn?symbol={c}&timeframe=day&count=6000&requestType=0",headers={"User-Agent":"Mozilla/5.0"}),timeout=60).read().decode("euc-kr");r=[z.split("|") for z in re.findall(r'data="([^"]+)"',t)]
    x=pd.DataFrame([[float(v) for v in z[1:6]] for z in r],index=pd.to_datetime([z[0] for z in r]),columns=list("ohlcv"));return x[(x[list("ohlc")]>0).all(axis=1)]
D={}
for c in N:
    try:D[c]=get(c)
    except Exception as e:print("실패",c,e)
pickle.dump((N,D),open("etfon.pkl","wb"))
print("하루 평균 % 비용 전 | 전체, ~20, 21~, 21~26.6 제외 없음")
for c,x in D.items():
    on=x.o.shift(-1)/x.c-1;id_=x.c/x.o-1;f=lambda s:"%+.3f %+.3f %+.3f"%(s.mean()*100,s[:"2020"].mean()*100,s["2021":].mean()*100);t=lambda s:s.mean()/s.std()*len(s.dropna())**.5
    print("%-18s %s %d일 | 밤 %s t%.1f | 낮 %s t%.1f | 보유 하루 %+.3f"%(N[c],x.index[0].date(),len(x),f(on),t(on),f(id_),t(id_),x.c.pct_change().mean()*100))
