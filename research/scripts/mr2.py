s=open("trade.py").read();exec(s[:s.index("M=S.reb_days")])
Mo=S.reb_days(d,"M");Q=S.reb_days(d,"Q")
rt=m["ret"].fillna(0);P=(1+rt).cumprod();ma={n:P.rolling(n).mean().values for n in(20,60,120)};p=P.values
u=rt.clip(lower=0).ewm(alpha=1/14,adjust=False).mean();q_=(-rt.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean();R=(100*u/(u+q_)).values
mom=(P.shift(20)/P.shift(240)-1)
FL={"없음":lambda i:np.ones(p.shape[1],bool),"20일선 위":lambda i:p[i]>ma[20][i],"60일선 위":lambda i:p[i]>ma[60][i],"120일선 위":lambda i:p[i]>ma[120][i],"120일선 아래":lambda i:p[i]<ma[120][i],"20일선>60일선":lambda i:ma[20][i]>ma[60][i],
 "RSI 50미만":lambda i:R[i]<50,"RSI 40미만":lambda i:R[i]<40,"RSI 50이상":lambda i:R[i]>=50,"RSI 70미만":lambda i:R[i]<70,"120선위+RSI50미만":lambda i:(p[i]>ma[120][i])&(R[i]<50)}
days=sorted({i+k for i in Mo for k in range(5) if i+k<len(d)});RK={}
for i in days:
    X=S.factors(m,F,i-1,trade_ok=None,risk=True);bad=(m["listing_state"][i]>0)|(m["guard"][i]>0);X=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)]
    o={}
    for nm,f in(("슈퍼퀄리티",6),("슈퍼가치",3),("신마법공식",4)):o[nm]=S.score(X,f).dropna().sort_values().index
    o["모멘텀"]=(-mom.iloc[i-1].reindex(X.index)).dropna().sort_values().index
    a=[pd.Series(range(len(o[z])),o[z]) for z in o];o["멀티팩터(가치+퀄+모멘텀)"]=(a[0]+a[1]+a[3]).dropna().sort_values().index
    RK[i]={k:(v,len(X)) for k,v in o.items()}
print("풀",np.median([v["슈퍼퀄리티"][1] for v in RK.values()]))
def sub(e,a):e=e[e.index>=a];return (e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100
def go(fac,fl,D,n,tp,win):
    if win:D=[i for i in D if not "05"<=d[i][4:6]<="10"]
    t={}
    for i in D:
        ok=FL[fl](i-1);c=[x for x in RK[i][fac][0][:max(n,int(RK[i][fac][1]*.3))] if ok[col[x]]];t[i]=c[:n]
    x=S.simulate(m,F,6,"M",n,rebalance_days=D,winter=win,close_tp=tp,targets=t,red=True);return x["cagr"]*100,x["mdd"]*100,sub(x["curve"],"2021-01-01"),np.mean([len(v) for v in t.values()])
for fac in("슈퍼퀄리티","슈퍼가치","신마법공식","모멘텀","멀티팩터(가치+퀄+모멘텀)"):
  for f,B,n,tp,win in(("매월",Mo,20,0,False),("분기",Q,30,.15,True)):
    for fl in FL:
        z=np.array([go(fac,fl,[i+k for i in B if i+k<len(d)],n,tp,win) for k in range(5)])
        print(f"{fac} {f}{n}{' 11~4월 +15%%익절' if win else ''} | {fl:12s} 첫날 %5.1f/%.0f 평균 %5.1f/%.0f 21~ %5.1f 종목%.0f"%(*z[0,:2],*z.mean(0)),flush=True)
