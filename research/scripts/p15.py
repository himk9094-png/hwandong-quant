import warnings;warnings.filterwarnings("ignore")
import pickle,numpy as np,pandas as pd
src=open("pat5.py").read();exec(src[src.index("def play("):src.index("MD=[")])
R,S,D=pickle.load(open("m5kr/d.pkl","rb"));days=sorted({x.strftime("%Y%m%d") for z in list(R.values())[:30] for x in z.index.normalize().unique()});prv=dict(zip(days[1:],days))
def pats(o,h,l,c,v,s0,orb):
    n=len(c);out=[];done=set();tp_=(h+l+c)/3*v;pv=np.full(n,np.nan);pv[s0:]=np.cumsum(tp_[s0:])/np.maximum(np.cumsum(v[s0:]),1);av=np.array([v[max(0,i-12):i].mean() if i else 0 for i in range(n)])
    def add(k,i,s):
        if k not in done and s<c[i]*.998:done.add(k);out.append((k,i,s))
    for i in range(max(s0+1,14),n-2):
        d0=i-s0;dl=l[s0:i+1].min();dh=h[s0:i].max()
        if d0>=orb:
            t=h[s0:s0+orb].max()
            if c[i-1]<=t<c[i] and v[i]>av[i]*1.5:add("시초 30분 고점 돌파",i,max(l[s0:s0+orb].min(),c[i]*.97))
        if d0>=4 and c[i]>pv[i] and (c[i-3:i]<pv[i-3:i]).all() and v[i]>av[i]:add("VWAP 회복",i,l[i-3:i+1].min())
        a=h[i-12:i].max();b=l[i-12:i].min()
        if a/b-1<.03 and c[i]>a and v[i]>av[i]*2:add("박스권 돌파",i,b)
        for m in range(3,9):
            j=i-m
            if j<4:break
            q=max(0,j-10);t=h[j];b=l[q:j+1].min()
            if t<h[q:i].max() or t/b-1<.05:continue
            low=l[j+1:i].min();re=(t-low)/(t-b);top=h[j+1:i].max()
            if .2<=re<=.5 and v[j+1:i].mean()<v[q:j+1].mean() and c[i]>top and c[i-1]<=top:add("깃발형",i,low);break
        P=[k for k in range(2,i-1) if l[k]==l[k-2:k+3].min()];H=[k for k in range(2,i-1) if h[k]==h[k-2:k+3].max()]
        if len(P)>=2:
            b=P[-1]
            for a in P[-6:-1]:
                if b-a>=5 and abs(l[a]/l[b]-1)<.01:
                    nk=h[a:b+1].max();mn=min(l[a],l[b])
                    if nk/mn-1>=.025 and mn<=l[:b+1].min()*1.01 and c[i]>nk and c[i-1]<=nk:add("쌍바닥",i,mn);break
        if len(P)>=3:
            a,b,e=P[-3:]
            if l[b]<l[a]*.993 and l[b]<l[e]*.993 and abs(l[a]/l[e]-1)<.02:
                nk=max(h[a:b+1].max(),h[b:e+1].max())
                if c[i]>nk and c[i-1]<=nk:add("역헤드앤숄더",i,l[e])
        if len(H)>=2 and len(P)>=2:
            x,y=H[-2],H[-1];a,b=P[-2],P[-1];t=max(h[x],h[y])
            if abs(h[x]/h[y]-1)<.007 and l[b]>l[a]*1.005 and c[i]>t and c[i-1]<=t:add("상승삼각형",i,l[b])
        dn=c[i]/o[s0]-1<-.02
        if l[i]<=dl*1.001 and dn:
            r=h[i]-l[i]
            if r>0 and min(c[i],o[i])-l[i]>2*abs(c[i]-o[i]) and h[i]-max(c[i],o[i])<r*.25 and r/c[i]>.008:add("바닥 망치형",i,l[i])
        if c[i]>o[i] and c[i-1]<o[i-1] and c[i]>=o[i-1] and o[i]<=c[i-1] and min(l[i],l[i-1])<=dl*1.001 and c[i-1]/o[s0]-1<-.02 and v[i]>v[i-1] and d0>=1:add("바닥 상승장악형",i,min(l[i],l[i-1]))
        if d0>=6 and c[i]>dh and v[i]>av[i]*3:add("당일 신고가+거래량 3배",i,l[i-2:i+1].min())
    return out
def build(mins):
    rows=[];orb=max(1,30//mins)
    G={}
    for t,z in R.items():
        z=z[z.index.hour<15]
        if mins>5:z=z.groupby(z.index.floor(f"{mins}min")).agg(open=("open","first"),high=("high","max"),low=("low","min"),close=("close","last"),volume=("volume","sum"))
        G[t]={k:g for k,g in z.groupby(z.index.strftime("%Y%m%d")) if len(g)>=300//mins}
    mk={}
    for t,q in G.items():
        for dy,g in q.items():mk.setdefault(dy,[]).append(pd.Series(g.close.values/g.open.values[0]-1,g.index.strftime("%H%M")))
    mk={a:pd.concat(b,axis=1).mean(axis=1) for a,b in mk.items()}
    for t,q in G.items():
        ds=sorted(q)
        for n_,dy in enumerate(ds):
            if n_<2 or not any((prv.get(dy),t) in s for s in S.values()):continue
            g=pd.concat([q[ds[n_-2]],q[ds[n_-1]],q[dy]]);s0=len(g)-len(q[dy]);o,h,l,c,v=[g[k].values for k in("open","high","low","close","volume")];tm=g.index.strftime("%H%M")
            nd=q.get(ds[n_+1]) if n_+1<len(ds) else None
            for k,i,s in pats(o,h,l,c,v,s0,orb):
                x=nd.open.values[0]/o[i+1]-1 if nd is not None else np.nan
                rows.append([t,dy,k,i-s0,int(tm[i]),*[play(o,h,l,c,i,s,m) for m in("종가까지","손익비2","+5%")],x if abs(x)<.31 else np.nan,mk[dy].get(tm[i],np.nan)])
    return pd.DataFrame(rows,columns="t d 패턴 i 시각 종가까지 손익비2 +5% 다음시가 시장".split())
def acc(g,m,ds,cost,n=5):
    e=[];w=[]
    for q in ds:
        z=g[g.d==q].sort_values(["i","t"]).drop_duplicates("t").head(n)[m].dropna()-cost;e.append(1+z.sum()/n);w+=list(z>0)
    e=np.cumprod(e);return (e[-1]-1)*100,(e[-1]**(245/len(ds))-1)*100,(e/np.maximum.accumulate(np.r_[1,e])[1:]-1).min()*100,np.mean(w)*100 if w else 0,len(w)
if __name__=="__main__":
    for mins in(5,15,30):
        X=build(mins);X.to_pickle(f"m5kr/p{mins}.pkl");ds=sorted(X.d.unique());h=ds[len(ds)//2];print("########",mins,"분봉",len(X),"신호",len(ds),"일",ds[0],ds[-1])
        for p,g in [("전체",X)]+list(X.groupby("패턴")):
            print("%-14s 건%5d 건당 R2 %+.2f 종가 %+.2f 다음시가 %+.2f (전%+.2f 후%+.2f)"%(p,len(g),g["손익비2"].mean()*100,g["종가까지"].mean()*100,g["다음시가"].mean()*100,g[g.d<h]["손익비2"].mean()*100,g[g.d>=h]["손익비2"].mean()*100)," | ".join("%s 기간%+6.1f 연%+6.1f 낙%4.0f 승%2.0f"%(a,*acc(g,"손익비2",ds,c)[:4]) for a,c in(("비용0",0),("비용.43",.0043))),"| 종가.43 연%+.0f 다음시가.43 기간%+.0f"%(acc(g,"종가까지",ds,.0043)[1],acc(g,"다음시가",ds,.0043)[0]))
        up=X["시장"]>.01;print("시장+1%↑")
        for p,g in [("전체",X[up])]+list(X[up].groupby("패턴")):
            tp=g.groupby("d")["손익비2"].sum().nlargest(3).index;print("  %-14s 건%4d R2 %+.2f (전%+.2f 후%+.2f, 상위3일뺀 %+.2f) 종가 %+.2f 다음시가 %+.2f | 비용.43 기간%+.1f 연%+.1f"%(p,len(g),g["손익비2"].mean()*100,g[g.d<h]["손익비2"].mean()*100,g[g.d>=h]["손익비2"].mean()*100,g[~g.d.isin(tp)]["손익비2"].mean()*100,g["종가까지"].mean()*100,g["다음시가"].mean()*100,*acc(g,"손익비2",ds,.0043)[:2]))
