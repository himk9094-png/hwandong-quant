exec(open("us1.py").read().split("for t,s in((")[0])
exec("def P1"+open("us1.py").read().split("def P1")[1].split("print(\"== 실제")[0])
def sig(s,a,b,st4=True):      # 코인 원본 4시간봉 터틀 상태(보유/현금). 13시30분 UTC(미국 개장) 전 마지막 봉까지
    P=load([s+"_4h"]);H,L,C=[P[k].iloc[:,0] for k in"hlc"];hh=H.shift(1).rolling(a).max().values;ll=L.shift(1).rolling(b).min().values;h=H.values;l=L.values;o=[];x=0
    for i in range(len(h)):
        if x and l[i]<=ll[i]:x=0
        elif not x and h[i]>=hh[i]:x=1
        o.append(x)
    q=pd.Series(o,P["ix"]);q=q[q.index.hour==8];q.index=q.index.strftime("%Y%m%d");return q      # 08~12시UTC 봉 마감까지 = 개장 전
def hold(d,q,w,st,cost=.0015):   # 진입 때 자산의 w만큼 매수, 나갈 때 전량
    q=q.reindex(d.index).fillna(0).values;i0=d.index.searchsorted(st);cash=1.;sh=0;e=[];T=[]
    for i in range(i0,len(d)):
        if q[i] and not sh:a=cash*w;sh=a*(1-cost)/d.o.iloc[i];cash-=a
        elif not q[i] and sh:v=sh*d.o.iloc[i]*(1-cost);T.append((v/a-1,1));cash+=v;sh=0
        e.append(cash+sh*d.c.iloc[i])
    return pd.Series(e,pd.to_datetime(d.index[i0:])),T or [(0.,1)],0
def spot(s):
    C,O=cc(s);C.index=O.index=C.index.normalize();k=C.index.dayofweek<5;d=pd.DataFrame({"o":O[k],"c":C[k]}).dropna();d.index=d.index.strftime("%Y%m%d");return d
for t,s in(("ETHU","ETH"),("SOLT","SOL"),("SLON","SOL"),("BITX","BTC")):
    d=pd.read_pickle(f"etf/{t}.pkl");st=d.index[2];print(t,st)
    for a,b in((60,30),(90,45),(120,60),(150,75)):
        q=sig(s,a,b);show(f"  코인신호 {a//6}일/{b/6:.0f}일 ETF 50%",hold(d,q,.5,st));show(f"     같은 신호 코인 현물 100%",hold(spot(s),q,1.,st,.001))
for s,st in(("ETH","20180101"),("SOL","20201001")):
    d=syn(s,drag=.20);print(s,"이론2배, 비용 연20%",st)
    for a,b in((60,30),(90,45),(120,60),(150,75)):
        q=sig(s,a,b);show(f"  {a//6}일/{b/6:.0f}일 ETF 25%",hold(d,q,.25,st));show(f"  {a//6}일/{b/6:.0f}일 ETF 50%",hold(d,q,.5,st));show(f"     현물 100%",hold(spot(s),q,1.,st,.001))
