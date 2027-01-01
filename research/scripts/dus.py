import pandas as pd,numpy as np,warnings;warnings.filterwarnings("ignore")
E=["SPY","QQQ","IWM","SMH","XBI","TQQQ","SOXL","UPRO","TNA"];K=["AAPL","MSFT","NVDA","AMZN","GOOGL","META","TSLA","AMD","AVGO","NFLX","INTC","MU","BAC","JPM","XOM","WMT","KO","DIS","BA"];F=.0012
def ld(t):
    x=pd.read_pickle(f"etf/{t}.pkl");x=x[(x.o>0)&(x.c>0)];x.index=pd.to_datetime(x.index);return x["2010":]
def st(e):
    f=lambda x:(x.iloc[-1]/x.iloc[0])**(365.25/(x.index[-1]-x.index[0]).days)*100-100
    return f(e),(e/e.cummax()-1).min()*100,f(e[:"2020"]),f(e["2020-12-30":"2024"]),f(e["2024-12-30":])
def swing(x,inn,out,mx=99,nxto=True):   # 종가 신호 → 다음 시가 체결
    o,c=x.o.values,x.c.values;h=0;e=1.;eq=[];T=[];n=0
    for i in range(1,len(x)):
        g=o[i]/c[i-1];r=c[i]/o[i]
        if h:e*=g
        if h and (out[i-1] or n>=mx):e*=1-F;T.append(e/e0-1);h=0
        elif not h and inn[i-1]:e0=e;e*=1-F;h=1;n=0
        if h:e*=r;n+=1
        eq.append(e)
    return pd.Series(eq,x.index[1:]),np.array(T)
def day(x,sig,r):
    q=(sig&np.isfinite(r));y=np.where(q,r-2*F,0);return pd.Series(np.cumprod(1+y),x.index),y[q]
def pr(n,z,x):
    e,T=z;e=e["2016-10":];yr=(e.index[-1]-e.index[0]).days/365.25;b=st(x.c["2016-10":]);T=T if len(T) else np.array([0.]);print("  %-26s 연%6.1f 낙폭%4.0f [%5.1f %5.1f %5.1f] 승률%3.0f 건당%+.2f%% 건/년%3.0f | 보유 %.1f/%.0f"%(n,*st(e),(T>0).mean()*100,T.mean()*100,len(T)/((x.index[-1]-x.index[0]).days/365.25),*b[:2]))
def rules(x):
    c=x.c;g=c.diff();u=g.clip(lower=0).ewm(alpha=.5).mean();dn=(-g.clip(upper=0)).ewm(alpha=.5).mean();rsi=100*u/(u+dn);ibs=((x.c-x.l)/(x.h-x.l).replace(0,np.nan)).fillna(.5);m5,m200=c.rolling(5).mean(),c.rolling(200).mean();ph=x.h.shift(1);R={}
    R["RSI2<10→5일선"]=swing(x,(rsi<10).values,(c>m5).values);R["RSI2<10+200일선위"]=swing(x,((rsi<10)&(c>m200)).values,(c>m5).values)
    R["IBS<.2→전날고가위"]=swing(x,(ibs<.2).values,(c>ph).values);R["IBS<.2+200일선위"]=swing(x,((ibs<.2)&(c>m200)).values,(c>ph).values)
    n=(x.o.shift(-1)/c-1).values;i=(c/x.o-1).values;gp=(x.o/c.shift(1)-1).values
    R["밤만(종가→시가)"]=day(x,np.ones(len(x),bool),n);R["낮만(시가→종가)"]=day(x,np.ones(len(x),bool),i);R["갭하락-1%↓→종가"]=day(x,gp<-.01,i);R["갭상승+1%↑→종가"]=day(x,gp>.01,i)
    t=x.o+.5*(x.h-x.l).shift(1);R["변동성돌파 k.5"]=day(x,(x.h>=t).values,(x.o.shift(-1)/t-1).values);return R
for t in E:
    x=ld(t);print(t,x.index[0].date());[pr(n,z,x) for n,z in rules(x).items()]
print("대형주 19개 평균(지금 살아남은 종목이라 유리함)");X={t:rules(ld(t)) for t in K if __import__("os").path.exists(f"etf/{t}.pkl")}
for n in X["AAPL"]:
    r=pd.DataFrame({t:X[t][n][0].pct_change() for t in X}).loc["2016-10":].mean(axis=1);e=(1+r.fillna(0)).cumprod();T=np.concatenate([X[t][n][1] for t in X]);print("  %-24s 연%6.1f 낙폭%4.0f [%5.1f %5.1f %5.1f]"%(n,*st(e)),"승률%.0f 건당%+.2f%%"%((T>0).mean()*100,T.mean()*100))
b=(1+pd.DataFrame({t:ld(t).c.pct_change() for t in X}).loc["2016-10":].mean(axis=1).fillna(0)).cumprod();print("  보유 %.1f/%.0f"%st(b)[:2])
