s=open("mic.py").read().split('if __name__')[0].replace("risk=True)","risk=(mk[-1]!='+'))").replace('mk=="KP"','mk[:2]=="KP"').replace('mk=="KQ"','mk[:2]=="KQ"');exec(s)
if __name__=="__main__":
    ds=sorted({i+k for i in M for k in range(3) if i+k<len(dates)});MK=("ALL","ALL+","KP","KP+")
    with Pool(2) as p:RK2=dict(p.imap_unordered(rk,[(a,b,i) for a in MK for b in("pct","abs") for i in ds],chunksize=8))
    with Pool(2) as p:R=p.map(one,[(a,b,v,f,ph,k,n) for a in MK for b in("pct","abs") for v in(0,1) for n in(10,20) for f in "QM" for ph in(range(3) if f=="Q" else [0]) for k in range(3)],chunksize=6)
    h="mk fl v f ph k n".split();t=pd.DataFrame([x for r in R for x in r[0]],columns=h+"i c days r why".split());c=pd.DataFrame([r[1] for r in R],columns=h+"cagr mdd h2 y26 inv cost".split())
    t["w"]=(t.r>0)*100.;t["b20"]=(t.r<-.2)*100.;t["dead"]=(t.why=="dead")*1.;t["r"]*=100;g=["f","n","fl","mk","v"]
    q=t.groupby(g)[["w","r","b20"]].mean().join(c.groupby(g)[["cagr","mdd","h2","y26","inv","cost"]].mean()).round(1);q["상폐"]=t.groupby(g).dead.sum();print(q.to_string())
    for fl in("pct","abs"):
        z=c[(c.f=="Q")&(c.n==10)&(c.fl==fl)&(c.v==1)&c.mk.isin(["ALL","ALL+"])].pivot_table(index=["ph","k"],columns="mk",values=["cagr","mdd","h2"]);u=t[(t.f=="Q")&(t.n==10)&(t.fl==fl)&(t.v==1)&t.mk.isin(["ALL","ALL+"])].groupby(["ph","k","mk"])[["w","r"]].mean().unstack()
        print(fl,"포함이 나은 횟수",{x:int((z[x]["ALL+"]>z[x]["ALL"]).sum()) for x in("cagr","mdd","h2")},{x:int((u[x]["ALL+"]>u[x]["ALL"]).sum()) for x in("w","r")});print(z["cagr"].round(1).T.to_string())
    i=ds[0];rs=[np.mean([bool(m["risk"].iloc[i-1][c_]) for c_ in RK2[("ALL+","pct",i)][0][:10]]) for i in ds];print("포함 시 상위10 중 희석 종목 비중",np.mean(rs))
