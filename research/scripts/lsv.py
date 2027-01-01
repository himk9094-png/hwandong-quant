s=open("tr.py").read().split('EN=[("그냥')[0];exec(s)
def rk(a):
    mk,fl,i=a;S.CAP_LO,S.SMALL_Q=0.,.2;X=S.factors(m,F,i-1,trade_ok=None,risk=True)
    v=MC[i-1];K=KO[i-1];ok=AL[i-1]&np.isfinite(v)
    tq,tk=(200e8,300e8) if fl=="abs" else (np.quantile(v[ok&~K],PQ),np.quantile(v[ok&K],PK))
    bad=(m["listing_state"][i]>0)|~(CL[i-1]>=1000)|(~K&~(v>=tq))|(K&~(v>=tk))
    if mk=="KP":bad|=~K
    if mk=="KQ":bad|=K
    X=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)]
    L=list(S.score(X,2).dropna().sort_values().index[:20]);return a,(L,{c:prof(i,col[c],120) for c in L},np.mean([K[col[c]] for c in L[:10]]) if L else np.nan)
VR=["그냥","매물대 아래","중심선 아래 기다림","하단 근처 기다림","하단 이탈 기다림","매물대 아래+하단 근처","상단 돌파 기다림"]
B=BBs[(20,2.)][0]
def one(a):
    mk,fl,v,f,ph,k,n,tp=a;D=M[ph::3] if f=="Q" else M;d=[i+k for i in D if i+k<len(dates)];Z=None;th=0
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
    r=S.sim(m,F,2,"Q",n,close_tp=tp,targets={i:RK2[(mk,fl,i)][0][:n] for i in d},red=True,rebalance_days=d);e=r["curve"]
    return [(*a,i,c,i-j,(1+x)*(1-S.COMM-.005-S.sell_tax(dates[i]))/(1+S.COMM+.005)-1,y) for i,c,j,x,y in ns["TR"]],(*a,r["cagr"]*100,r["mdd"]*100,sub(e,"2021-01-01"),r["yearly"]["2026"],r["invested"]*100,r["cost"]*100)

if "052670" in col:
    q=dates.index("20260209") if "20260209" in dates else None
    if q: print("제일바이오 수익률",m["ret"].values[q,col["052670"]],m["gap"].values[q,col["052670"]])
if __name__=="__main__":
    ds=sorted({i+k for i in M for k in range(5) if i+k<len(dates)})
    with Pool(2) as p:RK2=dict(p.imap_unordered(rk,[("ALL",b,i) for b in("pct","abs") for i in ds],chunksize=8))
    jb=[("ALL",b,v,f,ph,k,n,tp) for b in("pct","abs") for n in(10,20) for tp in(.1,.2) for v in range(7) for f in "M" for ph in [0] for k in range(5)]
    with Pool(2) as p:R=p.map(one,jb,chunksize=4)
    h="mk fl v f ph k n tp".split();T=pd.DataFrame([x for r in R for x in r[0]],columns=h+"i c days r why".split());C=pd.DataFrame([r[1] for r in R],columns=h+"cagr mdd h2 y26 inv cost".split());T.to_pickle("Tl.pkl");C.to_pickle("Cl.pkl")
    T["w"]=(T.r>0)*100.;T["b"]=(T.r<-.2)*100.;T["r"]*=100;T["w21"]=T.w.where(T.i.map(lambda i:dates[i]>="2021"));T["r21"]=T.r.where(T.w21.notna())
    g=["fl","n","f","tp","v"];q=T.groupby(g)[["w","r","b","days","w21","r21"]].mean().join(C.groupby(g)[["cagr","mdd","h2","y26","inv","cost"]].mean()).round(1);q["건"]=(T.groupby(g).size()/C.groupby(g).size()).round(0)
    q.index=q.index.set_levels(VR,level=4);pd.set_option("display.width",250,"display.max_rows",300);print(q.to_string())
    c0=C[(C.fl=="pct")&(C.v==0)&(C.f=="M")&(C.n==10)&(C.tp==.1)];print("앱 대조(16.2/-38)",c0[["k","cagr","mdd"]].round(1).values.tolist())
    for f in "M":
      for tp in(.1,.2):
        for n in (10,20):
          z=C[(C.fl=="pct")&(C.f==f)&(C.n==n)&(C.tp==tp)].set_index(["ph","k"]);u=T[(T.fl=="pct")&(T.f==f)&(T.n==n)&(T.tp==tp)].groupby(["v","ph","k"])[["w","r"]].mean()
          print(f,n,tp,{VR[v]:[int((z[z.v==v][x]>z[z.v==0][x]).sum()) for x in("cagr","mdd","h2")]+[int((u.loc[v][x]>u.loc[0][x]).sum()) for x in("w","r")] for v in range(1,7)})
