import pandas as pd,numpy as np
N={"069500":"KODEX200","229200":"코스닥150","122630":"레버리지","233740":"코스닥150레버","114800":"인버스","251340":"코스닥150인버스","091160":"반도체","091170":"은행","091180":"자동차","102970":"증권","305720":"2차전지","143860":"헬스케어","139260":"200IT","117700":"건설","117460":"에너지화학","117680":"철강","133690":"나스닥100","360750":"S&P500"}
f=lambda s:"%+.3f(~20 %+.3f, 21~ %+.3f)"%(s.mean()*100,s[:"2020"].mean()*100,s["2021":].mean()*100);t=lambda s:s.mean()/s.std()*len(s.dropna())**.5
for c,n in N.items():
    x=pd.read_pickle(f"etf/{c}.pkl");x.index=pd.to_datetime(x.index);x=x[(x[list("ohlc")]>0).all(axis=1)]
    on=x.o.shift(-1)/x.c-1;i=x.c/x.o-1
    print("%-12s %s~%s %d | 밤 %s t%.1f | 낮 %s t%.1f"%(n,x.index[0].date(),x.index[-1].date(),len(x),f(on),t(on),f(i),t(i)))
