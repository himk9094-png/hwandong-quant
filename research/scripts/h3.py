import pickle,numpy as np,pandas as pd
H,E=pickle.load(open("m5kr/h.pkl","rb"));E=set(zip(E.date,E.code));rows=[]
al=sorted({x for z in list(H.values())[:60] for x in z.index.strftime("%Y%m%d").unique()});prv=dict(zip(al[1:],al));nx=dict(zip(al,al[1:]))
for t,z in H.items():
    z=z.assign(d=z.index.strftime("%Y%m%d"),h=z.index.hour);o=z[z.h==9].drop_duplicates("d").set_index("d");t10=z[z.h==10].drop_duplicates("d").set_index("d").open;cl=z[z.h<15].groupby("d").close.last();hi=o.high
    r=pd.DataFrame({"o":o.open,"c1":o.close,"hi":hi,"lo":o.low,"b":t10,"cl":cl});r["no"]=[o.open.get(nx.get(q),np.nan) for q in r.index];r["pc"]=[cl.get(prv.get(q),np.nan) for q in r.index];r["t"]=t;r["el"]=[(prv.get(q),t) in E for q in r.index];rows.append(r.reset_index(names="d"))
X=pd.concat(rows,ignore_index=True).dropna(subset=["o","c1","b"]);X["up"]=X.c1/X.o-1;X["x"]=X.no/X.b-1;X["day"]=X.cl/X.b-1;X=X[X.up.abs()<.31]
X["mk"]=X.d.map(X[X.el].groupby("d").up.mean());X=X[X.el&(X.x.abs()<.31)&((X.b/X.c1-1).abs()<.05)];X["rng"]=(X.c1-X.lo)/(X.hi-X.lo).replace(0,np.nan);X["yr"]=X.d.str[:4]
ds=sorted(X.d.unique());print("기간",ds[0],ds[-1],len(ds),"일",len(X),"건")
def acc(g,m="x",n=5,cost=.0043,key="up"):
    e=np.array([(g[g.d==q].sort_values(key,ascending=False).head(n)[m]-cost).sum()/n for q in ds]);c=np.cumprod(1+e);return (c[-1]**(245/len(ds))-1)*100,(c/np.maximum.accumulate(c)-1).min()*100
def show(nm,g):
    dm=g.groupby("d").x.mean();y=g.groupby("yr").x.mean()*100;print("%-34s 건%5d 날%4d 다음시가 %+.2f%% t%.1f 승%2.0f 당일종가 %+.2f | 비용뒤 %+.2f | 연%+6.1f 낙%4.0f | %s"%(nm,len(g),len(dm),g.x.mean()*100,dm.mean()/dm.std()*len(dm)**.5,(g.x>.0043).mean()*100,g.day.mean()*100,(g.x.mean()-.0043)*100,*acc(g)," ".join(f"{a[2:]}:{b:+.2f}" for a,b in y.items())))
show("전체",X)
for a,b in((-1,-.01),(-.01,0),(0,.01),(.01,.02),(.02,1)):show(f"시장 {a:+.0%}~{b:+.0%}",X[(X.mk>a)&(X.mk<=b)])
U=X[X.mk>.01]
for a,b in((-1,0),(0,.02),(.02,.05),(.05,.10),(.10,1)):show(f"시장+1%↑ 종목 {a:+.0%}~{b:+.0%}",U[(U.up>a)&(U.up<=b)])
S=U[(U.up>.02)&(U.up<=.10)];show("시장+1%↑ 종목+2~10% (핵심)",S);show(" └고점서 20~50% 눌림",S[(S.rng>=.5)&(S.rng<=.8)]);show(" └고점 근처",S[S.rng>.8])
T=S[S.d>="20261007"];show(" └최근 석 달만",T);show(" └그 이전만",S[S.d<"20261007"])
q=S.groupby(S.d.str[:6]).x.agg(["size","mean"]);q["mean"]*=100;print(q.round(2).T.to_string())
