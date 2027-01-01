import pandas as pd,numpy as np,os
E=pd.read_pickle("sang.pkl");Z=np.load("bk.npz",allow_pickle=True);d=[str(x) for x in Z["d"]];c=[str(x) for x in Z["c"]]
e=E[(E.i>=d.index("20261001"))&(E.hi>=.20)];X={};R=[]
def tick(p):
    for l,t in((2000,1),(5000,5),(20000,10),(50000,50),(200000,100),(500000,500)):
        if p<l:return t
    return 1000
bad=0
for z in e.itertuples():
    f=f"m5s/{c[z.k]}.pkl"
    if not os.path.exists(f):continue
    if z.k not in X:x=pd.read_pickle(f);X[z.k]={k:v for k,v in x.groupby(x.index.strftime("%Y%m%d"))}
    b=X[z.k].get(d[z.i]);n=X[z.k].get(d[z.i+1]) if z.i+1<len(d) else None
    if b is None or n is None or len(b)<20:continue
    pc=z.px/(1+z.ret);L=pc*1.3;L=np.floor(L/tick(L)+1e-6)*tick(L)
    if abs(b.h.max()/(pc*(1+z.hi))-1)>.01:bad+=1;continue
    o,h,l,cl,v=[b[k].values for k in "ohlcv"];t=b.index;no=n.o.iloc[0];lock=cl[-1]>=L*.999
    for ent in(.20,.25,.27,"상한가"):
        P=L if ent=="상한가" else min(pc*(1+ent),L)
        if o[0]>=P*.99:continue
        j=np.flatnonzero(h>=P*(.9999))
        if not len(j):continue
        j=j[0];P=max(P,o[j]) if o[j]>P else P
        if P>L:P=L
        r=dict(k=z.k,i=z.i,ent=str(ent),lock=lock,hm=t[j].hour*100+t[j].minute,val=(v[:j+1]*cl[:j+1]).sum()/1e8,v20=z.v20/1e8,mc=z.mc/1e8,gap=z.gap)
        r["종가청산"]=(no if lock else cl[-1])/P-1;r["다음시가"]=no/P-1
        for s in(.01,.02,.03,.05):
            sp=P*(1-s);out=None
            if cl[j]<=sp:out=cl[j]
            else:
                for m in range(j+1,len(o)):
                    if l[m]<=sp:out=min(sp,o[m]);break
            r[f"손절{int(s*100)}%"]=(out if out is not None else (no if lock else cl[-1]))/P-1;r[f"컷{int(s*100)}"]=out is not None
        # 상한가 도달하면 바로 익절(스캘핑)
        for s in(.02,.03):
            sp=P*(1-s);out=None
            if ent!="상한가":
                if cl[j]<=sp:out=cl[j]
                else:
                    for m in range(j+1,len(o)):
                        if l[m]<=sp:out=min(sp,o[m]);break
                        if h[m]>=L*.999:out=L;break
                r[f"상한가익절·손절{int(s*100)}%"]=(out if out is not None else cl[-1])/P-1
        # 상한가가 풀린 뒤 다시 잠겼는지
        if ent=="상한가":
            un=np.flatnonzero(l[j+1:]<L*.999);r["풀림"]=len(un)>0;r["도달후거래(억)"]=(v[j+1:]*cl[j+1:]).sum()/1e8
        R.append(r)
R=pd.DataFrame(R);R.to_pickle("sang5.pkl");print("불일치 제외",bad,"| 기간",d[e.i.min()],d[e.i.max()]);mid=R.i.median()
cols=["다음시가","종가청산","손절1%","손절2%","손절3%","손절5%","상한가익절·손절2%","상한가익절·손절3%"]
for ent,q in R.groupby("ent",sort=False):
    print("\n진입 +%s 건 %d (하루 %.1f) 잠김 %.0f%%"%(ent,len(q),len(q)/q.i.nunique(),q.lock.mean()*100))
    for k in cols:
        if k in q and q[k].notna().any():print("  %-18s 건당 %+.2f%% (앞 %+.2f 뒤 %+.2f) 승률 %.0f%% t%.1f"%(k,q[k].mean()*100,q[k][q.i<mid].mean()*100,q[k][q.i>=mid].mean()*100,(q[k]>0).mean()*100,q[k].mean()/q[k].std()*len(q)**.5))
q=R[R.ent=="상한가"].copy();print("\n상한가 매수: 닿은 뒤 한 번이라도 풀림 %.0f%%, 그중 다시 잠겨 마감 %.0f%%"%(q["풀림"].mean()*100,q[q["풀림"]].lock.mean()*100))
q["빠름"]=q.hm;S_="손절2%"
for n,m in {"9:30 전":q.hm<930,"9:30~11시":q.hm.between(930,1059),"11~14시":q.hm.between(1100,1359),"14시 이후":q.hm>=1400,"그때까지 대금 100억미만":q.val<100,"100~500억":q.val.between(100,500),"500억↑":q.val>=500,"대금이 평소 10배↑":q.val>q.v20*10,"시총 3000억↑":q.mc>=3000,"시총 1000억미만":q.mc<1000}.items():
    z=q[m];print("%-20s 건 %3d 잠김 %.0f%% | 손절없이 %+.2f | 손절2%% %+.2f | 손절3%% %+.2f (앞 %+.2f 뒤 %+.2f)"%(n,len(z),z.lock.mean()*100,z["종가청산"].mean()*100,z["손절2%"].mean()*100,z["손절3%"].mean()*100,z["손절3%"][z.i<mid].mean()*100,z["손절3%"][z.i>=mid].mean()*100))
