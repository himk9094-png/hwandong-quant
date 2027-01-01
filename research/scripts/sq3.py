s=open("trade.py").read();exec(s[:s.index("M=S.reb_days")])
M=S.reb_days(d,"M");Q=S.reb_days(d,"Q");C=m["cumidx"].astype(float);rt=m["ret"].astype(float)
sig={"6개월수익":-(C.shift(20)/C.shift(120)-1),"1개월하락":C/C.shift(20)-1,"저변동":rt.rolling(120,min_periods=90).std()}
RK={}
for i in sorted({i+k for i in M for k in range(5) if i+k<len(d)}):
    X=S.factors(m,F,i-1,trade_ok=None,risk=True);bad=(m["listing_state"][i]>0)|(m["guard"][i]>0);X=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)]
    q=S.score(X,6).dropna().rank();v=S.score(X,3).dropna().rank();mg=S.score(X,4).dropna().rank();o={"기본":q}
    o["+슈퍼가치 순위합"]=(q+v).dropna();o["+신마법 순위합"]=(q+mg).dropna()
    top=q[q<=60].index
    for nm,z in sig.items():o["상위60중 "+nm]=z.iloc[i-1].reindex(top).dropna()
    RK[i]={a:list(b.sort_values().index[:30]) for a,b in o.items()}
def sub(e,a):
    e=e[e.index>=a];return (e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100
names=list(next(iter(RK.values())))
def go(nm,D,n,tp,win=False):
    if win:D=[i for i in D if not "05"<=d[i][4:6]<="10"]
    x=S.simulate(m,F,6,"M",n,rebalance_days=D,winter=win,close_tp=tp,targets={i:RK[i][nm] for i in D},red=True);return x["cagr"]*100,x["mdd"]*100,sub(x["curve"],"2021-01-01")
for f,B in(("매월",M),("분기",Q)):
  for n in(5,10,20):
    for nm in names:
        o=[]
        for tp in(0,.15,.3):
            z=np.array([go(nm,[i+k for i in B if i+k<len(d)],n,tp) for k in range(5)]);o.append("첫날 %5.1f/%.0f 평균 %5.1f/%.0f 21~%5.1f"%(*z[0,:2],*z.mean(0)))
        print(f,n,"%-14s"%nm,"익절없음",o[0]," |15",o[1]," |30",o[2],flush=True)
