import pickle,time,warnings;warnings.filterwarnings("ignore")
s=open("new2.py").read().split('NM={')[0];exec(s)
M=base["M"];VAL=m["val"].values.astype(float);A=m["cumidx"].values
OP=A/(1+m["intra"].values);HI=np.where(np.isfinite(m["hro"].values),OP*m["hro"].values,A);LO=np.where(np.isfinite(m["lro"].values),OP*m["lro"].values,A)
col={c:k for k,c in enumerate(m["codes"])}
def prof(i,k,W):
    a=max(0,i-W);h,l,c,v=HI[a:i,k],LO[a:i,k],A[a:i,k],VAL[a:i,k]
    ok=np.isfinite(h)&np.isfinite(l)&np.isfinite(c)&(np.nan_to_num(v)>0)
    if ok.sum()<W*.6:return None
    h,l,c,v=h[ok],l[ok],c[ok],v[ok]/c[ok];lo,hi=l.min(),h.max()
    if hi<=lo:return None
    B=24;e=np.linspace(lo,hi,B+1);p=np.zeros(B);w=e[1]-e[0]
    for H,L,V in zip(h,l,v):
        o=np.clip(np.minimum(H,e[1:])-np.maximum(L,e[:-1]),0,None);t=o.sum()
        if t>0:p+=V*o/t
        else:p[min(B-1,int((L-lo)/w))]+=V
    q=int(p.argmax());x=y=q;tot=p[q]
    while tot<.7*p.sum():
        dn=p[x-1] if x>0 else -1;up=p[y+1] if y<B-1 else -1
        if up>=dn:y+=1;tot+=up
        else:x-=1;tot+=dn
    now=c[-1];b=min(B-1,int((now-lo)/w))
    return -1 if now<e[q] else (1 if now>e[q+1] else 0), now<e[x], p[b+1:].sum()/p.sum(), now/((e[q]+e[q+1])/2)-1
def rank(i):
    S.CAP_LO,S.SMALL_Q=0.,.2;X=S.factors(m,F,i-1,trade_ok=None,risk=False)
    v=MC[i-1];K=KO[i-1];ok=AL[i-1]&np.isfinite(v);tq,tk=np.quantile(v[ok&~K],PQ),np.quantile(v[ok&K],PK)
    bad=(m["listing_state"][i]>0)|~(CL[i-1]>=1000)|(~K&~(v>=tq))|(K&~(v>=tk))
    X=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)]
    L=list(S.score(X,3).dropna().sort_values().index[:80])
    return i,L,{W:{c:prof(i,col[c],W) for c in L} for W in (60,120,250)}
def T(mode,W,i,rng=None):
    L,Pf=RKV[i];P=Pf[W]
    ok=lambda c,f:P[c] is not None and f(P[c])
    if mode=="base":return L[:20]
    if mode=="below":return [c for c in L if ok(c,lambda z:z[0]==-1)][:20]
    if mode=="above":return [c for c in L if ok(c,lambda z:z[0]==1)][:20]
    if mode=="va":return [c for c in L if ok(c,lambda z:z[1])][:20]
    if mode=="belowcash":return [c for c in L[:20] if ok(c,lambda z:z[0]==-1)]
    if mode=="abovecash":return [c for c in L[:20] if ok(c,lambda z:z[0]>=0)]
    if mode=="heavy":return sorted(L[:40],key=lambda c:-(P[c][2] if P[c] else -1))[:20]
    if mode=="light":return sorted(L[:40],key=lambda c:(P[c][2] if P[c] else 9))[:20]
    if mode=="rand":
        n=len(T("below",W,i));N=sum(ok(c,lambda z:z[0]==-1) for c in L);p=N/len(L);return [c for c in L if rng.random()<p][:20]
def one(a):
    mode,W,f,ph,k,tp,seed=a;D=M[ph::3] if f=="Q" else M;d=[i+k for i in D if i+k<len(dates)];rng=np.random.default_rng(seed)
    r=S.sim(m,F,3,"Q",20,close_tp=tp,targets={i:T(mode,W,i,rng) for i in d},red=True,rebalance_days=d);e=r["curve"];h=e[e.index<"2021"]
    return a,(r["cagr"]*100,r["mdd"]*100,sub(h,"2016-01-01"),sub(e,"2021-01-01"),sub(e,"2023-01-01"),r["yearly"]["2026"],r["invested"]*100,r["cost"]*100)
if __name__=="__main__":
    ds=sorted({i+k for i in M for k in range(3) if i+k<len(dates)})
    with Pool(2) as p:RKV={i:(L,x) for i,L,x in p.imap_unordered(rank,ds,chunksize=8)}
    z=[x[120][c][0] for L,x in RKV.values() for c in L[:20] if x[120][c]];print("상위20 중 매물대 아래 %.0f%% 안 %.0f%% 위 %.0f%%"%tuple(100*np.mean(np.array(z)==q) for q in(-1,0,1)),flush=True)
    jb=[(mo,W,f,ph,k,.2,0) for W in (60,120,250) for mo in ("base","below","above","va","belowcash","abovecash","heavy","light") if not(mo=="base" and W!=120) for f in "QM" for ph in (range(3) if f=="Q" else [0]) for k in range(3)]
    jb+=[("rand",120,"Q",ph,k,.2,sd) for ph in range(3) for k in range(3) for sd in range(20)]
    with Pool(2) as p:R=p.map(one,jb,chunksize=6)
    d=pd.DataFrame([(*a,*r) for a,r in R],columns="mode W f ph k tp seed cagr mdd h1 h2 y23 y26 inv cost".split());d.to_pickle("vp.pkl")
    pd.set_option("display.width",200);print(d[d["mode"]!="rand"].groupby(["f","W","mode"])[["cagr","mdd","h1","h2","y23","y26","inv","cost"]].mean().round(1).to_string())
    r=d[d["mode"]=="rand"].groupby("seed")[["cagr","mdd","h2"]].mean();print("무작위 20회",r.describe().loc[["mean","min","max"]].round(1).to_string())
    q=d[(d.f=="Q")&(d.W==120)&d["mode"].isin(["base","below"])].pivot_table(index=["ph","k"],columns="mode",values="cagr").round(1);print(q)
    # 앱 교체월(4·6·9·12) 근사 대신 시작 위상별 결과까지
