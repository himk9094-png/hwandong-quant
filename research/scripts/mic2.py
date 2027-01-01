s=open("mic.py").read().split('if __name__')[0]
s=s.replace("prof(i,col[c],120)","prof(i,col[c],WW)");exec(s)
T=pd.read_pickle("Tm.pkl");C=pd.read_pickle("Cm.pkl")
for fl in("abs","pct"):
  for mk in("ALL","KP"):
    t=T[(T.f=="Q")&(T.fl==fl)&(T.mk==mk)&T.v.isin([0,1])];c=C[(C.f=="Q")&(C.fl==fl)&(C.mk==mk)&C.v.isin([0,1])]
    a=t.assign(w=t.r>0).groupby(["ph","k","v"])[["w","r"]].mean().unstack();p=c.pivot_table(index=["ph","k"],columns="v",values=["cagr","mdd","h2","inv"])
    print(fl,mk,"승률↑ %d/9 평균↑ %d/9 낙폭↓ %d/9 21~↑ %d/9"%((a["w"][1]>a["w"][0]).sum(),(a["r"][1]>a["r"][0]).sum(),(p["mdd"][1]>p["mdd"][0]).sum(),(p["h2"][1]>p["h2"][0]).sum()))
if __name__=="__main__":
    ds=sorted({i+k for i in M for k in range(3) if i+k<len(dates)})
    for WW in (60,120,250):
        globals()["WW"]=WW
        with Pool(2) as p:RK2=dict(p.imap_unordered(rk,[("ALL",b,i) for b in("pct","abs") for i in ds],chunksize=8))
        with Pool(2) as p:R=p.map(one,[("ALL",b,v,"Q",ph,k,n) for n in(10,20) for b in("pct","abs") for v in(0,1) for ph in range(3) for k in range(3)],chunksize=6)
        h="mk fl v f ph k n".split();t=pd.DataFrame([x for r in R for x in r[0]],columns=h+"i c days r why".split());c=pd.DataFrame([r[1] for r in R],columns=h+"cagr mdd h2 y26 inv cost".split())
        t["w"]=(t.r>0)*100.;t["r"]*=100;print(WW);print(t.groupby(["n","fl","v"])[["w","r"]].mean().join(c.groupby(["n","fl","v"])[["cagr","mdd","h2","y26","inv"]].mean()).round(1).to_string(),flush=True)
