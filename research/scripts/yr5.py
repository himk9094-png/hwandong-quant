import pandas as pd,numpy as np
X=pd.read_pickle("m5kr/x.pkl");Y=pd.read_pickle("m5kr/c.pkl");dx=sorted(X.d.unique());dy=sorted(Y.d.unique())
def acc(g,m,ds,cost,n=5):
    e=[];w=[];k=0
    for q in ds:
        z=g[g.d==q].sort_values(["i","t"]).drop_duplicates("t").head(n)[m].dropna()-cost;e.append(1+z.sum()/n);w+=list(z>0);k+=len(z)
    e=np.cumprod(e);yr=len(ds)/245;return (e[-1]-1)*100,(e[-1]**(1/yr)-1)*100,(e/np.maximum.accumulate(np.r_[1,e])[1:]-1).min()*100,np.mean(w)*100 if w else 0,k/len(ds)
print("거래일",len(dx),len(dy));C={"비용0":0,"세금+수수료 .23":.0023,"+슬립 .1씩 =.43":.0043}
for m in("종가까지","손익비2","+5%"):
    print("==",m)
    for p,g in [("전체 패턴",X)]+list(X.groupby("패턴")):print("%-18s"%p," | ".join("%s 기간%+6.1f 연%+6.1f 낙폭%4.0f 승%2.0f 하루%.1f"%(a,*acc(g,m,dx,c)) for a,c in C.items()))
Y=Y[Y["다음시가"].abs()<.31];q=Y["패턴"].str.startswith("깃발")&(Y["시각"].astype(int)<=1000)&(Y["시장"]>.01)
for m in("손익비2","무손절종가","다음시가"):print("깃발·10시전·시장+1%",m,[tuple(np.round(acc(Y[q],m,dy,c),1)) for c in C.values()])
import pickle
R=pickle.load(open("m5kr/d.pkl","rb"))[0];k=pd.read_parquet("../../store/krx/2026.parquet");k["date"]=k.date.astype(str)
k=k[(k.mkt.astype(str)=="P")&k.date.between(dx[0],dx[-1])];s=k.groupby("date").mcap.sum();print("코스피 시총 변화",(s.iloc[-1]/s.iloc[0]-1)*100,s.index[0],s.index[-1])
