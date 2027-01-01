import fut;from fut import *
U=list(A);print("== 위험 낮춤")
for a,b in((20,10),(55,20),(100,50),(200,100)):
    for rk in(.0005,.001,.0015):show(f"{a}/{b} 위험{rk:.2%}",run(U,a,b,risk=rk))
for x in((80,40),(120,60),(150,75),(250,120)):show(f"{x} 위험0.10%",run(U,*x,risk=.001))
show("200/100 비용2배 0.1%",run(U,200,100,risk=.001,slip=.1));show("200/100 사기만 0.1%",run(U,200,100,risk=.001,short=False))
S=A["SP500"].diff()/R["SP500"].shift(1);print("S&P 보유 샤프 %.2f"%(S["1991":].mean()/S["1991":].std()*252**.5), "2008년 55/20·200/100 0.1%%: %.0f %.0f"%tuple((lambda e:(e[:"2008"].iloc[-1]/e[:"2007"].iloc[-1]-1)*100)(run(U,*x,risk=.001)[0]) for x in((55,20),(200,100))))
E_={"SPY":"지수","QQQ":"지수","SHY":"채권","IEF":"채권","TLT":"채권","GLD":"귀금속","SLV":"귀금속","CPER":"귀금속","PPLT":"귀금속","USO":"에너지","UGA":"에너지","UNG":"에너지","CORN":"곡물","WEAT":"곡물","SOYB":"곡물","CANE":"소프트","FXE":"통화","FXY":"통화","FXB":"통화","FXC":"통화","FXA":"통화","FXF":"통화"}
import os
X=pd.DataFrame({t:pd.read_pickle(f"etf/{t}.pkl").c for t in E_ if os.path.exists(f"etf/{t}.pkl")});X.index=pd.to_datetime(X.index);X=X["2011-06":];print(X.shape,X.notna().sum().min(),{c:round(X[c].pct_change().abs().max(),2) for c in X if X[c].pct_change().abs().max()>.2})
for a,b in((55,20),(100,50),(200,100)):
    kw=dict(A=X,R=X,CL=E_,risk=.001,start="2012-06-01");e=run(list(X),a,b,**kw)[0];f=run(U,a,b,risk=.001)[0]
    o=pd.concat([e.resample("ME").last().pct_change(),f.resample("ME").last().pct_change()],axis=1).dropna();print(a,b,"ETF대용 12.6~24.3 %.1f/%.0f, 선물 같은기간 %.1f/%.0f, 월상관 %.2f | 24.4~26.12 ETF대용 연%.1f 낙폭%.0f"%(*st(e[:"2024-03"]),*st(f["2012-06":]),o.corr().iloc[0,1],*st(e["2024-03-28":])),(e.resample("YE").last().pct_change()*100).round(1).tolist()[-3:])
# 필요한 자본: 마이크로 1계약의 1N 손익
c=pd.read_csv(B+"csvconfig/instrumentconfig.csv",index_col=0)
for k,m in(("SP500_micro",5),("NASDAQ_micro",2),("GOLD_micro",10),("CRUDE_W_micro",100),("CORN",50),("EUR_micro",12500),("US10",1000),("COFFEE",37500)):
    a=pd.read_csv(B+f"adjusted_prices_csv/{k}.csv",index_col=0,parse_dates=True).iloc[:,0].dropna();a=a.groupby(a.index.normalize()).last();n=a.diff().abs().iloc[-20:].mean()*1.4;ps=float(c.Pointsize.get(k,m));print(k,"1포인트",ps,"1계약 1N=$%.0f"%(n*ps))
