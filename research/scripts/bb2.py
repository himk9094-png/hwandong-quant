s=open("bb.py").read().split('def rank(i)')[0]
s=s.replace("ns.update(BX=None,BB_IN=None);exec(compile(src,\"sim\",\"exec\"),ns)",'''
rp("if c in w or len(w) >= n or cash < slot * .3 or not (BB_IN[i-1, k] < 0) or","if c in w or c in SOLD or len(w) >= n or cash < slot * .3 or not (BB_IN[i-1, k] < TH or i - max(x for x in rd if x <= i) >= DL) or")
rp("tgt = [c for c in tgt if c in w or BB_IN[i-1, col[c]] < 0]","tgt = [c for c in tgt if c in w or BB_IN[i-1, col[c]] < TH]")
rp("if c in w or c in SOLD or not tradable","if c in w or c in SOLD or (RBB is not None and not (RBB[i-1, k] < TH)) or not tradable")
ns.update(BX=None,BB_IN=None,RBB=None,TH=0,DL=999);exec(compile(src,"sim","exec"),ns)''')
exec(s)
exec("def rank(i)"+open("bb.py").read().split("def rank(i)")[1].split("EN={")[0])
V=[("그냥",{})]+[(f"기다림 b<{th} 최대{dl}일",dict(BB=1,TH=th,DL=dl)) for th in (0,.2,.5) for dl in (5,10,20)]+[("익절금 바로 재매수",dict(REFILL=1))]+[(f"익절금 b<{th}일 때 재매수",dict(REFILL=1,RB=1,TH=th)) for th in (0,.2,.5)]
def one(a):
    vi,bw,f,ph,k=a;o=V[vi][1];B=BBs[bw][0];D=M[ph::3] if f=="Q" else M;d=[i+k for i in D if i+k<len(dates)]
    ns.update(BB_IN=B if o.get("BB") else None,TH=o.get("TH",0),DL=o.get("DL",999),REFILL=bool(o.get("REFILL")),RBB=B if o.get("RB") else None)
    r=S.sim(m,F,3,"Q",20,close_tp=.2,targets={i:RKV[i][:40] for i in d},red=True,rebalance_days=d);e=r["curve"];h=e[e.index<"2021"]
    return (V[vi][0],bw[0],f,ph,k),(r["cagr"]*100,r["mdd"]*100,sub(h,"2016-01-01"),sub(e,"2021-01-01"),sub(e,"2023-01-01"),r["yearly"]["2026"],r["invested"]*100,r["cost"]*100)
if __name__=="__main__":
    ds=sorted({i+k for i in M for k in range(3) if i+k<len(dates)})
    with Pool(2) as p:RKV=dict(p.imap_unordered(rank,ds,chunksize=8))
    jb=[(v,bw,f,ph,k) for v in range(len(V)) for bw in BBs for f in "QM" for ph in (range(3) if f=="Q" else [0]) for k in range(3)]
    with Pool(2) as p:R=p.map(one,jb,chunksize=6)
    d=pd.DataFrame([(*a,*r) for a,r in R],columns="v bw f ph k cagr mdd h1 h2 y23 y26 inv cost".split());pd.set_option("display.width",200)
    print(d.groupby(["f","bw","v"],sort=False)[["cagr","mdd","h1","h2","y23","y26","inv","cost"]].mean().round(1).sort_index(level=[0,1],sort_remaining=False).to_string())
    q=d[d.f=="Q"].pivot_table(index=["ph","k"],columns=["bw","v"],values="cagr");b0=q[(20,"그냥")]
    print({c:f"{int((q[c]>b0+.05).sum())}/9" for c in q.columns})
    x=d[(d.f=="Q")&(d.ph==2)].groupby(["bw","v"],sort=False)[["cagr","mdd","h2"]].mean().round(1);print("ph2",x.to_string());print("분기 시작월",[dates[M[p]] for p in range(3)])
