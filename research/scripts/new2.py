import sys,pickle,time
s=open("alt.py").read().split('def rank(args)')[0];exec(s)
def sub(e,x):
    e=e[e.index>=x];return (e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100
_i=dates.index("20260209");_x=MC[_i][m["codes"].index("052670")]/MC[_i-1][m["codes"].index("052670")]
_o,_c=m["open"].at["20260209","052670"],m["close"].at["20260209","052670"]
m["intra"].at["20260209","052670"]=_c/_o-1;m["gap"].at["20260209","052670"]=_x*_o/_c-1;m["ret"].at["20260209","052670"]=_x-1;m["cumidx"]=(1+m["ret"]).cumprod()
BD={"S":(0.,.2),"MS":(.2,.5),"BIG":(.5,1.)}
ci=m["cumidx"].astype("float64");rt=m["ret"].astype("float64");al_=m["alive"]
r_=rt.where((m["val"]>0)&al_)
J={"vol":r_.rolling(120,min_periods=90).std(),"hi":ci/ci.rolling(245,min_periods=200).max(),"m12":ci.shift(20)/ci.shift(245)-1,"m6":ci.shift(20)/ci.shift(120)-1,
"r5":ci/ci.shift(5)-1,"r20":ci/ci.shift(20)-1,"max":r_.rolling(20,min_periods=15).apply(lambda x:np.sort(x[np.isfinite(x)])[-3:].mean(),raw=True),
"to":m["val20"]/m["mcap"]}
op=F["op"].reindex(columns=m["codes"]);As=F["assets"].reindex(columns=m["codes"]);cf=F["cfo"].reindex(columns=m["codes"]);ni=F["ni"].reindex(columns=m["codes"])
J["dop"]=(op-op.shift(245))/m["mcap"];J["ag"]=As/As.shift(245)-1;J["acc"]=(cf-ni)/As;J["ey"]=op/m["mcap"]
J["dop3"]=(op-op.shift(61))/m["mcap"]
J={k:v.reindex(columns=m["codes"]).values for k,v in J.items()}
NM={"lowvol":"저변동성","high52":"52주 신고가 근접","mom12":"12개월 모멘텀","rev5":"단기 반전(1주 급락)","rev20q":"우량주 급락 반등(역추세)","nolot":"급등주 피하기","lowto":"소외주(저회전)","growth":"이익 급증","growmom":"이익 급증+모멘텀","invest":"보수적 투자(자산 안 늘림)","accr":"현금이익 우량","valvol":"가치+저변동성","valmom":"가치+모멘텀","vvm":"가치+모멘텀+저변동","valgrow":"가치+이익 급증","oldval":"[기존]슈퍼가치","oldcap":"[기존]초소형"}
def rank(args):
    bk,i=args;S.CAP_LO,S.SMALL_Q=BD[bk]
    X=S.factors(m,F,i-1,trade_ok=None,risk=False)
    if X is None:return args,{s:[] for s in NM}
    v=MC[i-1];K=KO[i-1];ok=AL[i-1]&np.isfinite(v)
    tq,tk=np.quantile(v[ok&~K],PQ),np.quantile(v[ok&K],PK)
    bad=(m["listing_state"][i]>0)|~(CL[i-1]>=1000)|(~K&~(v>=tq))|(K&~(v>=tk))
    X=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)]
    D=pd.DataFrame({k:a[i-1] for k,a in J.items()},index=m["codes"]).reindex(X.index)
    lo=lambda z:z.rank(pct=True);hi=lambda z:z.rank(pct=True,ascending=False)
    val=S.score(X,3).rank(pct=True);good=(X["ni"]>0)&(X["cfo"]>0)&(X["pbr"]<X["pbr"].median())
    Z={"lowvol":lo(D.vol),"high52":hi(D.hi),"mom12":hi(D.m12),"rev5":lo(D.r5),"rev20q":lo(D.r20).where(good),"nolot":lo(D["max"]),"lowto":lo(D.to),"growth":hi(D.dop),
       "growmom":hi(D.dop)+hi(D.m6),"invest":lo(D.ag),"accr":hi(D.acc),"valvol":val+lo(D.vol),"valmom":val+hi(D.m6),"vvm":val+hi(D.m6)+lo(D.vol),"valgrow":val+hi(D.dop),"oldval":S.score(X,3),"oldcap":X["cap"]}
    return args,{k:list(z.dropna().sort_values().index[:30]) for k,z in Z.items()}
def one(a):
    bk,s,f,n,tp,k,slip=a;S.SLIP=slip
    d=[i+k for i in base[f] if i+k<len(dates)]
    r=S.sim(m,F,3,f,n,close_tp=tp,targets={i:RK[(bk,i)][s] for i in d},red=True,rebalance_days=d);e=r["curve"];h=e[e.index<"2021-01-01"]
    return a,(r["cagr"]*100,r["mdd"]*100,sub(h,"2016-01-01"),sub(e,"2021-01-01"),sub(e,"2023-01-01"),r["yearly"]["2026"],r["cost"]*100),e.resample("ME").last()
if __name__=="__main__":
    t=time.time()
    days=sorted({i+k for f in "QMW" for i in base[f] for k in range(3) if i+k<len(dates)})
    with Pool(2) as p: RK=dict(p.imap_unordered(rank,[(b_,i) for b_ in BD for i in days],chunksize=20))
    pickle.dump(RK,open("rkn2.pkl","wb"));print("순위",round(time.time()-t),flush=True)
    jobs=[(b_,s,f,20,tp,k,.005) for b_ in BD for s in NM for f in "QMW" for tp in (0,.1,.2) for k in range(3)]
    with Pool(2) as p: res=p.map(one,jobs,chunksize=9)
    pickle.dump(res,open("new2.pkl","wb"));print("완료",round(time.time()-t),len(res),flush=True)
