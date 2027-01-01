import warnings;warnings.filterwarnings("ignore")
import pickle,numpy as np,pandas as pd,sys
R,S,D=pickle.load(open("m5kr/d2.pkl","rb"));R0=set(pickle.load(open("m5kr/d.pkl","rb"))[0])
days=sorted({x.strftime("%Y%m%d") for z in list(R.values())[:30] for x in z.index.normalize().unique()});prv=dict(zip(days[1:],days));G={}
for t,z in R.items():
    z=z[z.index.hour<15]
    for dy,g in z.groupby(z.index.strftime("%Y%m%d")):
        if len(g)>=60:G[t,dy]=g
def mkt(ns):
    m={}
    for (t,dy),g in G.items():
        if t in ns:m.setdefault(dy,[]).append(pd.Series(g.close.values/g.open.values[0]-1,g.index.strftime("%H%M")))
    return {a:pd.concat(b,axis=1).mean(axis=1) for a,b in m.items()}
MA=mkt(set(R));by={}
for t,dy in G:by.setdefault(t,[]).append(dy)
el={dy:{y for s in S.values() for a,y in s if a==prv.get(dy)} for dy in days}
def sig(pole=.04,rlo=.2,rhi=.5,mmin=3,mmax=8,volc=True,tmax=1000,names=None,flagon=True,brk=0.):
    rows=[]
    for t,ds in by.items():
        if names is not None and t not in names:continue
        ds=sorted(ds)
        for n_,dy in enumerate(ds[:-1]):
            if t not in el[dy]:continue
            g=G[t,dy];o,h,l,c,v=[g[k].values for k in("open","high","low","close","volume")];tm=g.index.strftime("%H%M").astype(int);nd=G[t,ds[n_+1]]
            if days.index(ds[n_+1])!=days.index(dy)+1:continue
            for i in range(6,len(c)-6):
                if tm[i]>tmax:break
                hit=False
                for m in range(mmin,mmax+1):
                    j=i-m
                    if j<4 and flagon:break
                    if j<1:break
                    q=max(0,j-10);tp=h[j];b=l[q:j+1].min()
                    if tp<h[q:i].max() or tp/b-1<pole:continue
                    re=(tp-l[j+1:i].min())/(tp-b);top=h[j+1:i].max()
                    if rlo<=re<=rhi and (not volc or v[j+1:i].mean()<v[q:j+1].mean()) and c[i]>top and c[i-1]<=top:hit=True;break
                if hit:
                    e=o[i+1];x=nd.open.values[0]/e-1
                    if abs(x)<.31:rows.append([t,dy,i,tm[i],MA[dy].get(g.index[i].strftime("%H%M"),np.nan),c[i]/o[0]-1,x,c[-1]/e-1,nd.close.values[-1]/e-1])
                    break
    return pd.DataFrame(rows,columns="t d i 시각 시장 시가대비 x 당일 다음종가".split())
ND=len(days)-1
def acc(g,cost=.0043,n=5,m="x",order="i"):
    e=[]
    for q in days[:-1]:z=(g[g.d==q].sort_values([order,"t"]).head(n)[m]-cost);e.append(z.sum()/n)
    e=np.array(e);T=np.prod(1+e)-1;top=np.sort(e)[::-1];return T*100,((1+T)**(245/ND)-1)*100,(np.prod(1+top[3:])-1)*100
def show(nm,g,mk=.01):
    g=g[g["시장"]>mk];d=g.groupby("d").x.mean();print("%-26s 건%4d 날%3d 평균%+.2f%% 중앙%+.2f 승률%2.0f | 기간%+6.1f 연%+6.0f | 3일뺀 기간%+6.1f"%(nm,len(g),len(d),g.x.mean()*100,g.x.median()*100,(g.x>.0043).mean()*100,*acc(g)))
if __name__=="__main__":
    print("거래일",ND,"종목",len(R));b=sig();show("전체 종목 552",b);show("원래 414",b[b.t.isin(R0)]);show("추가된 138(처음 보는 자료)",b[~b.t.isin(R0)])
    for a in(0.,.003,.005,.0075,.015,.02):show(f"시장>{a:.2%}",b,a)
    bb=sig(tmax=1430)
    for a in(935,940,950,1010,1020,1030,1100,1200):show(f"~{a}",bb[bb["시각"]<=a])
    for a,z in((1000,1030),(1030,1100),(1100,1200),(1200,1430)):show(f"{a}~{z}",bb[(bb["시각"]>a)&(bb["시각"]<=z)])
    for nm,k in(("급등3%",dict(pole=.03)),("급등5%",dict(pole=.05)),("급등6%",dict(pole=.06)),("되돌림10~50",dict(rlo=.1)),("되돌림20~38",dict(rhi=.38)),("되돌림20~62",dict(rhi=.62)),("되돌림38~62",dict(rlo=.38,rhi=.62)),("눌림2~8봉",dict(mmin=2)),("눌림3~5봉",dict(mmax=5)),("거래량조건X",dict(volc=False))):show(nm,sig(**k))
    pickle.dump(b,open("m5kr/wb.pkl","wb"))
    # 비교: 같은 날 10시 전후 시장+1%일 때, 깃발 없이 +2~10% 오른 종목 아무거나
    r=[]
    for (t,dy),g in G.items():
        if t not in el[dy] or dy==days[-1]:continue
        nd=G.get((t,days[days.index(dy)+1]));
        if nd is None:continue
        o,c=g.open.values,g.close.values;tm=g.index.strftime("%H%M")
        for i in(6,8,10,12):
            if MA[dy].get(tm[i],0)>.01:x=nd.open.values[0]/o[i+1]-1;r.append([t,dy,i,int(tm[i]),MA[dy][tm[i]],c[i]/o[0]-1,x])
    r=pd.DataFrame(r,columns="t d i 시각 시장 시가대비 x".split());r=r[r.x.abs()<.31];f=b[b["시장"]>.01];print("비교군(패턴 없이)")
    for lo,hi in((-1,0),(0,.02),(.02,.05),(.05,.10),(.10,1)):
        a=r[(r["시가대비"]>lo)&(r["시가대비"]<=hi)];q=f[(f["시가대비"]>lo)&(f["시가대비"]<=hi)];print("  시가대비 %+.0f~%+.0f%%: 아무 종목 %d건 %+.2f%% | 깃발 %d건 %+.2f%%"%(lo*100,hi*100,len(a),a.x.mean()*100,len(q),q.x.mean()*100 if len(q) else 0))
    # 날짜 맞춘 비교
    bd=r[r["시가대비"]>.02].groupby("d").x.mean();fd=f.groupby("d").x.mean();j=pd.concat([fd,bd],axis=1,keys=["f","b"]).dropna();e=j.f-j.b;print("같은 날 강한 종목 대비 깃발 초과 %+.2f%% t%.1f 날%d"%(e.mean()*100,e.mean()/e.std()*len(e)**.5,len(e)));print((j*100).round(2).T.to_string())
