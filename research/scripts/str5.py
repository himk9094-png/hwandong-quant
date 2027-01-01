import pandas as pd,numpy as np,os
from math import erf
E=pd.read_pickle("sang.pkl");Z=np.load("bk.npz",allow_pickle=True);d=[str(x) for x in Z["d"]];c=[str(x) for x in Z["c"]]
e=E[(E.i>=d.index("20261001"))&(E.hi>=.20)];Phi=np.vectorize(lambda x:.5*(1+erf(x/2**.5)));X={}
def tick(p):
    for l,t in((2000,1),(5000,5),(20000,10),(50000,50),(200000,100),(500000,500)):
        if p<l:return t
    return 1000
R=[];TCH=[]
for z in e.itertuples():
    f=f"m5s/{c[z.k]}.pkl"
    if not os.path.exists(f):continue
    if z.k not in X:x=pd.read_pickle(f);X[z.k]={k:v for k,v in x.groupby(x.index.strftime("%Y%m%d"))}
    b=X[z.k].get(d[z.i]);n=X[z.k].get(d[z.i+1]) if z.i+1<len(d) else None
    if b is None or n is None or len(b)<40:continue
    pc=z.px/(1+z.ret);L=pc*1.3;L=np.floor(L/tick(L)+1e-6)*tick(L)
    if abs(b.h.max()/(pc*(1+z.hi))-1)>.01:continue
    o,h,l,cl,v=[b[k].values.astype(float) for k in "ohlcv"];r=np.r_[cl[0]/o[0]-1,np.diff(cl)/cl[:-1]];sd=pd.Series(r).expanding(3).std().fillna(.01).clip(lower=.002).values
    bf=Phi(np.clip(r/sd,-5,5));up=(np.sign(cl-o)+1)/2;V=pd.Series(v);cs=lambda a,w:(pd.Series(a*v).rolling(w,1).sum()/V.rolling(w,1).sum().replace(0,np.nan)).values
    s30,s15,sall=cs(bf,6),cs(bf,3),(np.cumsum(bf*v)/np.maximum(np.cumsum(v),1));c30=cs(up,6);va=v*cl/1e8;vac=pd.Series(va).rolling(3,1).sum().values/np.maximum(pd.Series(va).expanding(1).mean().values*3,1e-9)
    no=n.o.iloc[0];lock=cl[-1]>=L*.999;j0=np.flatnonzero(h>=pc*1.199)
    if not len(j0):continue
    j0=j0[0]
    for m in range(j0,len(o)-2):
        lv=cl[m]/pc-1
        if .15<=lv<.285 and h[m]<L*.999:
            P=o[m+1];q=dict(i=z.i,k=z.k,m=m,lv=lv,s30=s30[m],s15=s15[m],sall=sall[m],c30=c30[m],vac=vac[m],val=np.cumsum(va)[m])
            for hh,nm in((1,"5분"),(3,"15분"),(6,"30분"),(12,"60분")):q[nm]=cl[min(m+hh,len(cl)-1)]/P-1
            q["종가"]=cl[-1]/P-1;q["다음시가"]=no/P-1
            for tp,sl in((.02,.01),(.03,.02),(.05,.02),(.05,.03)):
                w=None
                for t in range(m+1,len(o)):
                    if l[t]<=P*(1-sl):w=min(-sl,o[t]/P-1);break
                    if h[t]>=P*(1+tp):w=tp;break
                q[f"+{int(tp*100)}/-{int(sl*100)}"]=w if w is not None else cl[-1]/P-1
            R.append(q)
    t=np.flatnonzero(h>=L*.9999)
    if len(t) and o[0]<L*.99:
        t=t[0];a=max(t-1,0);TCH.append(dict(i=z.i,k=z.k,lock=lock,r=(no if lock else cl[-1])/L-1,s30=s30[a],s15=s15[a],sall=sall[a],c30=c30[a],vac=vac[a],val=np.cumsum(va)[a],t=t,mc=z.mc/1e8))
R=pd.DataFrame(R);T=pd.DataFrame(TCH);R.to_pickle("str_r.pkl");T.to_pickle("str_t.pkl")
mid=R.i.median();print("급등(+15~28.5%%) 상태 5분봉 신호 %d개, 종목일 %d"%(len(R),R.groupby(["i","k"]).ngroups))
ex=["5분","15분","30분","60분","종가","다음시가","+2/-1","+3/-2","+5/-2","+5/-3"]
print("전체 평균 %",R[ex].mean().mul(100).round(2).to_dict())
for f,nm in(("s30","체결강도 30분"),("s15","체결강도 15분"),("sall","체결강도 당일누적"),("vac","거래속도")):
    print("\n[%s] 5등분, 약→강 (비용 전 건당 %%)"%nm);g=pd.qcut(R[f],5,labels=False,duplicates="drop")
    for q in sorted(g.dropna().unique()):
        z=R[g==q];s=z[f].mean();print("  %d단계(%s) "%(q+1,"%.0f"%(s/(1-s)*100) if f!="vac" else "%.1f배"%s)," ".join("%s %+.2f"%(k,z[k].mean()*100) for k in ex),"| 30분 앞%+.2f 뒤%+.2f"%(z["30분"][z.i<mid].mean()*100,z["30분"][z.i>=mid].mean()*100))
print("\n== 상한가 닿기 직전 체결강도로 잠김을 맞히나",len(T),"건, 전체 잠김 %.0f%%, 건당 %+.2f"%(T.lock.mean()*100,T.r.mean()*100));mt=T.i.median()
def auc(x,y):
    r=pd.Series(x).rank().values;n1=y.sum();return (r[y].sum()-n1*(n1+1)/2)/(n1*(len(y)-n1))
for f,nm in(("s30","체결강도 30분"),("s15","체결강도 15분"),("sall","당일누적"),("vac","거래속도"),("val","그때까지 대금"),("t","닿은 시각"),("mc","시총")):
    x=T[f].fillna(T[f].median()).values;y=T.lock.values.astype(bool);g=pd.qcut(pd.Series(x).rank(method="first"),3,labels=False).values
    print("%-10s 맞히는 힘 %.2f (앞 %.2f 뒤 %.2f) | 하/중/상 잠김 %s | 건당 %s"%(nm,auc(x,y),auc(x[T.i<mt],y[T.i<mt]),auc(x[T.i>=mt],y[T.i>=mt]),"/".join("%.0f%%"%(y[g==q].mean()*100) for q in range(3)),"/".join("%+.2f"%(T.r.values[g==q].mean()*100) for q in range(3))))
