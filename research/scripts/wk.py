s=open("tr.py").read().split('EN=[("그냥')[0];exec(s)
def rk(a):
    mk,fl,i=a;S.CAP_LO,S.SMALL_Q=0.,.5;X=S.factors(m,F,i-1,trade_ok=None,risk=True)
    v=MC[i-1];K=KO[i-1];ok=AL[i-1]&np.isfinite(v)
    tq,tk=(200e8,300e8) if fl=="abs" else (np.quantile(v[ok&~K],PQ),np.quantile(v[ok&K],PK))
    bad=(m["listing_state"][i]>0)|~(CL[i-1]>=1000)|(~K&~(v>=tq))|(K&~(v>=tk))
    if mk=="KP":bad|=~K
    if mk=="KQ":bad|=K
    X=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)]
    L=list(S.score(X,0).dropna().sort_values().index[:20]);return a,(L,{c:prof(i,col[c],120) for c in L},np.mean([K[col[c]] for c in L[:10]]) if L else np.nan)
VR=["그냥","매물대 아래","중심선 아래 기다림","하단 근처 기다림","하단 이탈 기다림","매물대 아래+하단 근처","상단 돌파 기다림"]
B=BBs[(20,2.)][0]
def one(a):
    mk,fl,v,f,ph,k,n=a;D=M[ph::3] if f=="Q" else M if f=="M" else WK;d=[i+k for i in D if i+k<len(dates)];Z=None;th=0
    if v:
        Z=np.full(B.shape,9.,"float32")
        for q,i in enumerate(d):
            e=(d[q+1] if q+1<len(d) else len(dates))
            L,P,_=RK2[(mk,fl,i)]
            for c in L[:n]:
                kk=col[c];bl=P[c] is not None and P[c][0]==-1
                if v==1:Z[i-1,kk]=0 if bl else 9
                elif v==5:
                    if bl:Z[i-1:e-1,kk]=B[i-1:e-1,kk]
                elif v==6:Z[i-1:e-1,kk]=np.where((B[i-1:e-1,kk]>1)&(B[i-2:e-2,kk]<=1),0,9)
                else:Z[i-1:e-1,kk]=B[i-1:e-1,kk]
        th={1:.5,2:.5,3:.2,4:0,5:.2,6:.5}[v]
    ns.update(BB_IN=Z,TH=th,DL=9999);ns["TR"].clear();ns["ENT"].clear();ns["SOLD"].clear()
    r=S.sim(m,F,0,"Q",n,close_tp=.2,targets={i:RK2[(mk,fl,i)][0][:n] for i in d},red=True,rebalance_days=d);e=r["curve"]
    return [(*a,i,c,i-j,(1+x)*(1-S.COMM-.005-S.sell_tax(dates[i]))/(1+S.COMM+.005)-1,y) for i,c,j,x,y in ns["TR"]],(*a,r["cagr"]*100,r["mdd"]*100,sub(e,"2021-01-01"),r["yearly"]["2026"],r["invested"]*100,r["cost"]*100)

WK=S.reb_days(dates,"W")
if __name__=="__main__":
    ds=sorted({i+k for i in M+WK for k in range(3) if i+k<len(dates)})
    with Pool(2) as p:RK2=dict(p.imap_unordered(rk,[("ALL",b,i) for b in("pct","abs") for i in ds],chunksize=8))
    jb=[("ALL",b,v,f,ph,k,n) for b in("pct","abs") for v in (0,1) for n in (10,20) for f in "QMW" for ph in (range(3) if f=="Q" else [0]) for k in range(3)]
    with Pool(2) as p:R=p.map(one,jb,chunksize=2)
    h="mk fl v f ph k n".split();T=pd.DataFrame([x for r in R for x in r[0]],columns=h+"i c days r why".split());C=pd.DataFrame([r[1] for r in R],columns=h+"cagr mdd h2 y26 inv cost".split());T.to_pickle("Tw.pkl");C.to_pickle("Cw.pkl")
    T["w"]=(T.r>0)*100.;T["b"]=(T.r<-.2)*100.;T["r"]*=100;g=["fl","n","v","f"]
    q=T.groupby(g)[["w","r","b","days"]].mean().join(C.groupby(g)[["cagr","mdd","h2","y26","inv","cost"]].mean()).round(1)
    q["건/년"]=(T.groupby(g).size()/C.groupby(g).size()/10.73).round(0);q["교체요일별"]=C.groupby(g).cagr.apply(lambda x:[round(float(z),1) for z in x]);pd.set_option("display.width",250);print(q.to_string())
