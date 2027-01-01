import warnings;warnings.filterwarnings("ignore")
import pickle,numpy as np,pandas as pd
src=open("pat5.py").read();exec(src[:src.index("MD=[")])
days_=days;G={}
for t,z in R.items():
    z=z[z.index.hour<15]
    for dy,g in z.groupby(z.index.strftime("%Y%m%d")):
        if len(g)>=60:G[t,dy]=g
# 시장(전 종목 평균 시가 대비) : 봉 시각별
mk={}
for (t,dy),g in G.items():
    s=pd.Series(g.close.values/g.open.values[0]-1,g.index.strftime("%H%M"));mk.setdefault(dy,[]).append(s)
mk={dy:pd.concat(v,axis=1).mean(axis=1) for dy,v in mk.items()}
rows=[]
for t in R:
    ds=[dy for dy in days if (t,dy) in G];cum={dy:np.cumsum(G[t,dy].volume.values) for dy in ds}
    for n_,dy in enumerate(ds):
        y=prv.get(dy);lab=[a for a,s in S.items() if (y,t) in s]
        if not lab or n_<5:continue
        g=G[t,dy];o,h,l,c,v=[g[k].values for k in("open","high","low","close","volume")];tm=g.index.strftime("%H%M");pc=G[t,ds[n_-1]].close.values[-1];p0=G[t,ds[n_-1]].open.values[0]
        nd=G.get((t,ds[n_+1])) if n_+1<len(ds) else None
        for k,i,s in pats(o,h,l,c,v):
            e=o[i+1];b=np.mean([cum[q][min(i,len(cum[q])-1)] for q in ds[n_-5:n_]]);br=play(o,h,l,c,i,s,"종가까지")
            rows.append([t,dy,"|".join(lab),k,i,tm[i],e,br,play(o,h,l,c,i,s,"손익비2"),c[-1]/e-1,nd.open.values[0]/e-1 if nd is not None else np.nan,nd.close.values[-1]/e-1 if nd is not None else np.nan,
              cum[dy][i]/max(b,1),o[0]/pc-1,pc/p0-1,c[i]/o[0]-1,mk[dy].get(tm[i],np.nan),(c[i]*v[:i+1].sum()),1-s/c[i]])
X=pd.DataFrame(rows,columns="t d lab 패턴 i 시각 진입 손절종가 손익비2 무손절종가 다음시가 다음종가 상대거래량 갭 전일장중 시가대비 시장 대금 손절폭".split());X.to_pickle("m5kr/c.pkl")
X=X[(X["다음시가"].abs()<.31)|X["다음시가"].isna()];ds=sorted(X.d.unique());A=X.d<ds[len(ds)//2];print(len(X),len(ds))
def rep(nm,key):
    print("##",nm);o=[]
    for k,g in X.groupby(key,observed=True):
        a=A[g.index];o.append([k,len(g)]+[round(g[m].mean()*100,2) for m in("손절종가","손익비2","무손절종가","다음시가","다음종가")]+[round(g[a]["손익비2"].mean()*100,2),round(g[~a]["손익비2"].mean()*100,2),round(g[a]["다음시가"].mean()*100,2),round(g[~a]["다음시가"].mean()*100,2)])
    print(pd.DataFrame(o,columns=[nm,"건","손절종가","손익비2","무손절종가","다음시가","다음종가","전반R2","후반R2","전반다시","후반다시"]).to_string(index=False))
C={"시간대":pd.cut(X["시각"].astype(int),[0,930,1000,1100,1300,1400,1500]),"상대거래량":pd.cut(X["상대거래량"],[0,.5,1,2,4,1e9]),"갭":pd.cut(X["갭"],[-1,-.03,-.01,.01,.03,.08,1]),"시장":pd.cut(X["시장"],[-1,-.01,-.003,.003,.01,1]),"시가대비":pd.cut(X["시가대비"],[-1,-.05,-.02,0,.02,.05,.1,1]),"대금":pd.cut(X["대금"],[0,5e9,2e10,1e11,1e14])}
for a,b in C.items():rep(a,b)
rep("패턴",X["패턴"]);
# 2조건 조합: 전반에서 고르고 후반 채점
J=[];ks=list(C)
for p in list(X["패턴"].unique())+["전체"]:
    for i in range(len(ks)):
        for j in range(i+1,len(ks)):
            base=X if p=="전체" else X[X["패턴"]==p]
            for (a,b),g in base.groupby([C[ks[i]][base.index],C[ks[j]][base.index]],observed=True):
                q=A[g.index]
                if q.sum()<25 or (~q).sum()<25:continue
                for m in("손익비2","다음시가"):J.append([p,ks[i],str(a),ks[j],str(b),m,len(g),g[q][m].mean()*100,g[~q][m].mean()*100,g[m].mean()*100])
J=pd.DataFrame(J,columns="패턴 조건1 값1 조건2 값2 매도 건 전반 후반 전체".split());print("조합",len(J),"전후 상관",round(J["전반"].corr(J["후반"]),2));t=J.nlargest(20,"전반");print(t.round(2).to_string(index=False));print("전반 상위20 평균",t["전반"].mean(),"→ 후반",t["후반"].mean());J["m"]=J[["전반","후반"]].min(axis=1);print("둘 다 0.5↑",((J["전반"]>.5)&(J["후반"]>.5)).sum());print(J.nlargest(12,"m").round(2).to_string(index=False))
