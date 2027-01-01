from turtle_ import *
def cc(s):
    d=pd.read_pickle(f"etf/{s}_4h.pkl");return d.c[d.index.hour==16],d.o[d.index.hour==16]     # 20시UTC 종가(미국 장마감 무렵), 16시UTC 가격(장중)
def syn(s,days=None,drag=.10):
    C,O=cc(s);C.index=C.index.normalize();O.index=O.index.normalize();k=C.index.dayofweek<5;C,O=C[k],O[k]
    r=2*(C/C.shift(1)-1)-drag/252;r=r.clip(lower=-.98);v=(1+r.fillna(0)).cumprod()*100;o=v.shift(1)*(1+(2*(O/C.shift(1)-1)).clip(lower=-.98))
    d=pd.DataFrame({"o":o.fillna(100),"c":v});d["h"]=d[["o","c"]].max(axis=1);d["l"]=d[["o","c"]].min(axis=1);d.index=d.index.strftime("%Y%m%d");return d
for t,s in(("ETHU","ETH"),("SOLT","SOL"),("SLON","SOL")):
    a=pd.read_pickle(f"etf/{t}.pkl").c;b=syn(s,drag=0).c.reindex(a.index);x=pd.concat([a,b],axis=1).dropna();yr=len(x)/252;g=np.log(x.iloc[-1]/x.iloc[0]);h,_=cc(s);h.index=h.index.strftime("%Y%m%d");h=h.reindex(x.index)
    print(t,x.index[0],"실제 %.1f%% 이론2배 %.1f%% 코인 %.1f%% 연간 새는비용 %.1f%% 상관 %.3f"%((np.exp(g.iloc[0])-1)*100,(np.exp(g.iloc[1])-1)*100,(h.iloc[-1]/h.iloc[0]-1)*100,(g.iloc[1]-g.iloc[0])/yr*100,x.pct_change().corr().iloc[0,1]))
def P1(d):
    P={k:pd.DataFrame({"x":d[k]}) for k in"ohlc"};P["ix"]=pd.to_datetime(d.index);return P
def rep(nm,d,st,cost=.0015):
    P=P1(d);x=d.c[d.index>=st.replace("-","")];h=x/x.iloc[0];h.index=pd.to_datetime(h.index);show(nm+" 보유",(h,[(0.,1)],1))
    for a,b in((10,5),(20,10),(55,20)):
        for rk in(.01,.02):show(f"  {a}/{b} 위험{rk:.0%}",turtle(P,a,b,st,risk=rk,cost=cost,mode="종가",cap=.5))
    
print("== 실제 ETF (짧음)")
for t in("ETHU","SOLT","SLON","BITX"):
    d=pd.read_pickle(f"etf/{t}.pkl");st=str(pd.Timestamp(d.index[25]).date());rep(t+" "+st,d,st)
print("== 이론 2배 과거 (연 10% 비용)")
S={"ETH2x":syn("ETH"),"SOL2x":syn("SOL"),"BTC2x":syn("BTC")};rep("ETH2배",S["ETH2x"],"2018-01-01");rep("SOL2배",S["SOL2x"],"2020-10-01")
