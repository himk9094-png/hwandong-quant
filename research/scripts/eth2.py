import re
exec(open("cist.py").read().split('for t in("TQQQ"')[0]);ldx=ld
exec("from turtle_ import load\n"+"def cc"+open("us1.py").read().split("def cc")[1].split("for t,s in((")[0])
def L(t):
    x=pd.read_pickle(f"etf/{t}.pkl");x.index=pd.to_datetime(x.index);return x
def Y(s,drag):
    d=syn(s,drag=drag);d.index=pd.to_datetime(d.index);return d
def spot(s):
    C,O=cc(s);C.index=O.index=C.index.normalize();k=C.index.dayofweek<5;return pd.DataFrame({"o":O[k],"c":C[k]}).dropna()
def s2(e):
    y=(e.index[-1]-e.index[0]).days/365.25;return (e.iloc[-1]/e.iloc[0])**(1/y)*100-100,(e/e.cummax()-1).min()*100,(e.iloc[-1]/e.iloc[0]-1)*100
R=[(f"20일신고가/10일신저가 손절-{k}%",dict(a=20,b=10,sl=k/100)) for k in(5,10,20)]+[(f"20일신고가/고점-{k}%",dict(a=20,b=5,sl=None,tr=k/100)) for k in(15,20,25,30,40)]+[(f"10일신고가/고점-{k}%",dict(a=10,b=5,sl=None,tr=k/100)) for k in(15,25,40)]+[("55일신고가/고점-25%",dict(a=55,b=5,sl=None,tr=.25)),("20일신고가/고점-25%+손절-10%",dict(a=20,b=5,sl=.10,tr=.25))]
def go(nm,x,st,f):
    h=x.c[st:];print("%s %s~ 보유 총%.0f%% 낙폭%.0f"%(nm,st,s2(h)[2],s2(h)[1]))
    for n,k in R:
        e,T,iv=cis(x,f=f,start=st,**k);z=s2(e);p=lambda a,b:"%.0f"%((e[:b].iloc[-1]/(e[:a].iloc[-1] if len(e[:a]) else 1)-1)*100) if len(e[:b]) else "-"
        print("   %-30s 연%6.1f 낙폭%4.0f 총%+6.0f%% | 승률%3.0f 이익%+.0f%% 손실%+.0f%% 거래%d 투자%.0f%% | 연도별"%(n,*z,(T>0).mean()*100 if len(T) else 0,T[T>0].mean()*100 if (T>0).any() else 0,T[T<=0].mean()*100 if (T<=0).any() else 0,len(T),iv*100),{y:float(p(str(y-1),str(y))) for y in range(e.index[0].year,2027)})
for t,s,st in(("ETHU","ETH","2024-07-05"),("SOLT","SOL","2025-04-21")):
    go(t+" 실제",L(t),st,.0015);go(s+" 현물 같은기간",spot(s),st,.001)
for s,st in(("ETH","2018-01-01"),("SOL","2020-10-01")):
    go(s+" 가상2배(비용 연20%)",Y(s,.20),st,.0015);go(s+" 현물",spot(s),st,.001)
