import warnings;warnings.filterwarnings("ignore")
import sw
from sw import *
PV=mask["소형 슈퍼가치"];PL=mask["소형 파마LSV"];m200=D.rolling(200).mean().values
_S0=run2
base=dict(tp=.20,mx=120)
WIN=np.array([not "05"<=x[4:6]<="10" for x in d])
def one(a):
    lab,pool,sig,kw,slip=a
    if isinstance(sig,tuple):   # 가짜 신호: 종목·날짜 무작위, 같은 빈도
        sd_,q=sig;r=np.random.default_rng(sd_);sig=r.random(P.shape)<q
    return lab,_S0(pool&good&sig,pool,slip,**{**base,**kw})
def sg(a=10,b=120):return (r2<a)&((P>{60:ma[60],120:ma[120],200:m200}[b]) if b else True)
J=[]
for pn,pool in(("가치",PV),("LSV",PL)):
    q=(sg()&pool&good)[M[0]:].sum()/(pool&good)[M[0]:].sum();J.append((f"{pn} 기준",pool,sg(),{},.005))
    for a in(5,20,30):J.append((f"{pn} RSI2<{a}",pool,sg(a),{},.005))
    for b in(0,60,200):J.append((f"{pn} {b}일선 위",pool,sg(10,b),{},.005))
    J.append((f"{pn} 120선 아래 RSI2<10",pool,(r2<10)&(P<ma[120]),{},.005))
    for t in(.10,.15,.25,.30,.50):J.append((f"{pn} 익절{t:.0%}",pool,sg(),dict(tp=t),.005))
    for x in(60,90,180,250):J.append((f"{pn} 최대{x}일",pool,sg(),dict(mx=x),.005))
    for n in(5,15,20):J.append((f"{pn} {n}종목",pool,sg(),dict(n=n),.005))
    for s_ in(.0025,.01):J.append((f"{pn} 슬리피지{s_:.2%}",pool,sg(),{},s_))
    for s_ in(.10,.20):J.append((f"{pn} 손절{s_:.0%}",pool,sg(),dict(sl=s_),.005))
    J.append((f"{pn} 11~4월 매수만",pool,sg()&WIN[:,None],{},.005));J.append((f"{pn} 11~4월만(5월 청산)",pool,sg()&WIN[:,None],dict(ex=np.repeat(~WIN[:,None],P.shape[1],1)),.005))
    for k in range(40):J.append((f"{pn} 무작위",pool,(k,q),{},.005))
if __name__=="__main__":
    with Pool(2) as p:R=p.map(one,J,chunksize=4)
    c="연 낙폭 ~20 21~ 낙폭21 21~24 승률 건당 건/년 보유일 투자".split();X=pd.DataFrame([[a,*b] for a,b in R],columns=["설정"]+c);pd.set_option("display.width",200)
    print(X[~X["설정"].str.contains("무작위")].round(1).to_string(index=False))
    for a,g in X[X["설정"].str.contains("무작위")].groupby("설정"):print(a,g[["연","낙폭","21~"]].describe(percentiles=[.05,.5,.9,.95]).round(1).to_string());print("기준보다 나은 무작위",(g["연"]>X[X["설정"]==a[:-3]+"기준"]["연"].iloc[0]).mean())
