s=open("bb2.py").read().split('V=[("그냥"')[0];exec(s)
G=m["gap"].values;I_=m["intra"].values;TRD=m["tradable"];LSx=m["listing_state"];Tn=len(dates)
def trade(i,k,H=60,tp=.2):
    # i일 시가 매수(전날 종가 신호) → 종가 +20%면 다음 시가, 아니면 H일 뒤 종가
    if i>=Tn-1 or not TRD[i,k] or LSx[i,k]:return None
    g=1.;sell=False
    for j in range(i,min(i+H,Tn)):
        if j>i:
            if not AL[j:,k].any():return -1.,j-i
            if np.isfinite(G[j,k]):g*=1+G[j,k]
            if (sell or LSx[j,k]) and TRD[j,k]:break
        if np.isfinite(I_[j,k]):g*=1+I_[j,k]
        if g>=1+tp:sell=True
    else:
        if i+H>Tn:return None
        j=i+H-1
    return g*(1-S.COMM-.005-S.sell_tax(dates[j]))/(1+S.COMM+.005)-1,j-i+1
def work(a):
    mi,N=a;i0=M[mi];i1=M[mi+1] if mi+1<len(M) else Tn;L=RKV[i0][:N];o=[]
    for i in range(i0,i1):
        for c in L:
            k=col[c];r=trade(i,k)
            if r is None:continue
            f={}
            for bw in BBs:
                B=BBs[bw][0];f[bw[0]]=(B[i-1,k],B[i-2,k])
            V=m["val"].values;v20=np.nanmean(V[max(0,i-21):i-1,k]);vr=V[i-1,k]/v20 if v20>0 else np.nan
            o.append((i,mi,c,L.index(c),r[0],r[1],*f[20],*f[30],vr))
    return o
if __name__=="__main__":
    with Pool(2) as p:
        RKV=dict(p.imap_unordered(rank,M,chunksize=6))
    with Pool(2) as p:X=[x for r in p.imap_unordered(work,[(q,40) for q in range(len(M))],chunksize=4) for x in r]
    d=pd.DataFrame(X,columns="i mi c rk r days b20 p20 b30 p30 vr".split());d.to_pickle("up.pkl");d["y"]=d.i.map(lambda i:int(dates[i][:4]))
    d["x"]=d.r-d.groupby("i").r.transform("mean");d["w"]=(d.r>0)*1.;d["xw"]=d.w-d.groupby("i").w.transform("mean")
    def rep(z,nm):
        # 같은 종목이 한 달에 여러 번 나오면 첫 신호만
        z=z.sort_values("i").drop_duplicates(["c","mi"]);mm=z.groupby("mi")[["x","xw"]].mean();t=lambda q:q.mean()/q.std()*len(q)**.5
        a,b=z[z.y<2021],z[z.y>=2021]
        print(f"{nm:26s} n={len(z):5d} 승률 {z.w.mean()*100:.1f} (같은날 대비 {z.xw.mean()*100:+.1f}) 평균 {z.r.mean()*100:+.1f} (대비 {z.x.mean()*100:+.1f}) 월별t 승 {t(mm.xw):.1f} 익 {t(mm.x):.1f} | ~20 승 {a.w.mean()*100:.1f}({a.xw.mean()*100:+.1f}) 익 {a.x.mean()*100:+.1f} | 21~ 승 {b.w.mean()*100:.1f}({b.xw.mean()*100:+.1f}) 익 {b.x.mean()*100:+.1f} | -20↓ {(z.r<-.2).mean()*100:.0f}% 일수 {z.days.mean():.0f}",flush=True)
    for N in (20,40):
        q=d[d.rk<N];print("== 상위",N,"전체 승률 %.1f 평균 %.1f"%(q.w.mean()*100,q.r.mean()*100))
        for b in (20,30):
            B,P=q[f"b{b}"],q[f"p{b}"]
            rep(q[(B>1)&(P<=1)],f"상단돌파 {b}일");rep(q[(B>1)&(P<=1)&(q.vr>=2)],f"  +거래 2배↑ {b}");rep(q[(B>1)&(P<=1)&(q.vr<2)],f"  +거래 2배↓ {b}");rep(q[(B<0)&(P>=0)],f"하단이탈 {b}일")
