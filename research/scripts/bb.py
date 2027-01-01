import warnings;warnings.filterwarnings("ignore")
s=open("new2.py").read().split('NM={')[0];exec(s)
M=base["M"];col={c:k for k,c in enumerate(m["codes"])}
P0=m["cumidx"].ffill()
def bands(n,z):
    a=P0.rolling(n).mean();b=P0.rolling(n).std(ddof=0);return ((P0-(a-z*b))/(2*z*b)).values,(4*b/a).values
BBs={(20,2.):bands(20,2.),(30,2.5):bands(30,2.5)}
# 엔진에 볼린저 매도·대기매수 훅 추가
def rp(a,b):
    global src
    assert a in src,a;src=src.replace(a,b,1)
rp("""                        pending_exit.add(c)
            elif _gone""","""                        pending_exit.add(c)
                    if BX and not np.isnan(intra[i, k]) and BX(i, k, g[c]): pending_exit.add(c)
            elif _gone""")
rp("        if REFILL and i not in rset","""        if BB_IN is not None and i not in rset and cash > 0 and i > start:
            slot = (cash + sum(w.values())) / n
            for c in LIST[:n]:
                k = col[c]
                if c in w or len(w) >= n or cash < slot * .3 or not (BB_IN[i-1, k] < 0) or not tradable[i, k] or restricted[i, k]: continue
                amt = min(slot, cash / (1 + COMM + SLIP)); fee = amt * (COMM + SLIP)
                cash -= amt + fee; w[c], g[c] = amt, 1.0
                costpaid += fee / slot / n; traded += amt / slot / n / 2; NREF[0] += 1
        if REFILL and i not in rset""")
rp("            total = cash + sum(w.values())\n            tw = {","            if BB_IN is not None: tgt = [c for c in tgt if c in w or BB_IN[i-1, col[c]] < 0]\n            total = cash + sum(w.values())\n            tw = {")
ns.update(BX=None,BB_IN=None);exec(compile(src,"sim","exec"),ns)
def rank(i):
    S.CAP_LO,S.SMALL_Q=0.,.2;X=S.factors(m,F,i-1,trade_ok=None,risk=False)
    v=MC[i-1];K=KO[i-1];ok=AL[i-1]&np.isfinite(v);tq,tk=np.quantile(v[ok&~K],PQ),np.quantile(v[ok&K],PK)
    bad=(m["listing_state"][i]>0)|~(CL[i-1]>=1000)|(~K&~(v>=tq))|(K&~(v>=tk))
    X=X.loc[~pd.Series(bad,index=m["codes"]).reindex(X.index)]
    return i,list(S.score(X,3).dropna().sort_values().index[:80])
EN={"그냥":None,"중심선 아래만 매수":lambda b,w:b<.5,"하단 근처만 매수":lambda b,w:b<.2,"상단 근처만 매수":lambda b,w:b>.8}
def exits(B):
    up=lambda i,k:B[i,k]>1 and B[i-1,k]<=1
    return {"+20%":(.2,None),"상단 돌파 매도":(0,lambda i,k,g:up(i,k)),"상단 돌파+수익중 매도":(0,lambda i,k,g:up(i,k) and g>1.0),"+20% 또는 상단(+10%이상)":(.2,lambda i,k,g:up(i,k) and g>=1.1),
     "+15% 또는 상단(+10%이상)":(.15,lambda i,k,g:up(i,k) and g>=1.1),"상단(+20%이상)":(0,lambda i,k,g:up(i,k) and g>=1.2),"+20% 후 중심선 깨지면":(0,lambda i,k,g:g>=1.2 and B[i,k]<.5),"+20%, 하단 이탈 손절":(.2,lambda i,k,g:B[i,k]<0 and B[i-1,k]>=0)}
def one(a):
    en,ex,bw,f,ph,k=a;B,Wd=BBs[bw];tp,fx=exits(B)[ex];D=M[ph::3] if f=="Q" else M;d=[i+k for i in D if i+k<len(dates)]
    ns["BX"]=fx;ns["BB_IN"]=B if en=="하단 이탈 때까지 기다렸다 매수" else None
    fn=EN.get(en);t={i:(RKV[i][:20] if fn is None else [c for c in RKV[i] if fn(B[i-1,col[c]],0)][:20]) for i in d}
    r=S.sim(m,F,3,"Q",20,close_tp=tp,targets=t,red=True,rebalance_days=d);e=r["curve"];h=e[e.index<"2021"]
    return a,(r["cagr"]*100,r["mdd"]*100,sub(h,"2016-01-01"),sub(e,"2021-01-01"),sub(e,"2023-01-01"),r["yearly"]["2026"],r["invested"]*100,r["cost"]*100)
if __name__=="__main__":
    ds=sorted({i+k for i in M for k in range(3) if i+k<len(dates)})
    with Pool(2) as p:RKV=dict(p.imap_unordered(rank,ds,chunksize=8))
    c=[("그냥",x) for x in exits(BBs[(20,2.)][0])]+[(e_,"+20%") for e_ in list(EN)[1:]]+[("하단 이탈 때까지 기다렸다 매수",x) for x in ("+20%","상단 돌파 매도","+20% 또는 상단(+10%이상)")]+[("하단 근처만 매수","상단 돌파+수익중 매도")]
    jb=[(e_,x,bw,f,ph,k) for e_,x in c for bw in BBs for f in "QM" for ph in (range(3) if f=="Q" else [0]) for k in range(3)]
    with Pool(2) as p:R=p.map(one,jb,chunksize=6)
    d=pd.DataFrame([(*a,*r) for a,r in R],columns="en ex bw f ph k cagr mdd h1 h2 y23 y26 inv cost".split());d.to_pickle("bb.pkl")
    pd.set_option("display.width",220);print(d.groupby(["f","bw","en","ex"],sort=False)[["cagr","mdd","h1","h2","y23","y26","inv","cost"]].mean().round(1).sort_index(level=[0,1],sort_remaining=False).to_string())
    q=d[(d.f=="Q")&(d.en=="그냥")].pivot_table(index=["ph","k"],columns=["bw","ex"],values="cagr").round(1)
    for bw in BBs:
        b0=q[bw]["+20%"];print(bw,{x:f"{int((q[bw][x]>b0).sum())}/9" for x in q[bw]})
