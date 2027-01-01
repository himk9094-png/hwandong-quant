import pandas as pd,numpy as np
q=pd.read_pickle("sang_q.pkl");Z=np.load("bk.npz",allow_pickle=True);d=[str(x) for x in Z["d"]];T=len(d);st=next(i for i,x in enumerate(d) if x>="20160401");Y21=next(i for i,x in enumerate(d) if x>="2021")
TAX=q.tax;yrs=(pd.Timestamp(d[-1])-pd.Timestamp(d[st])).days/365.25;y1=(pd.Timestamp("2021-01-01")-pd.Timestamp(d[st])).days/365.25
def port(m,slot=5,slip=.001,cap=None):
    z=q[m].copy();z["n"]=z.r-z.tax-.0003-2*slip;e=np.zeros(T);g=z.groupby("i").n.agg(["sum","size"])
    for i,(s,n) in g.iterrows():e[int(i)]=s/max(slot,n)
    c=np.cumprod(1+e[st:]);j=Y21-st;f=lambda v,y:(max(v,1e-9)**(1/y)-1)*100
    return "연 %.1f 낙폭 %.0f (전 %.1f 후 %.1f) 연 %.0f건 건당순 %+.2f"%(f(c[-1],yrs),(c/np.maximum.accumulate(c)-1).min()*100,f(c[j-1],y1),f(c[-1]/c[j-1],yrs-y1),len(z)/yrs,z.n.mean()*100)
F={"전체":q.k>=0,"코스피+3개월50%↑":q.kp&(q.r60>.5),"코스피+신고가+3개월50%↑":q.kp&q.newhi&(q.r60>.5),"코스피+신고가+대금30억↑":q.kp&q.newhi&(q.v20>=3e9),"3개월50%↑+대금30억↑":(q.r60>.5)&(q.v20>=3e9),"코스피":q.kp,"시총5천억↑":q.mc>=5e11}
for n,m in F.items():
    print("%-24s"%n,"5칸:",port(m),"| 2칸:",port(m,2))
print("연도별 건당총 (코스피+신고가+대금30억↑)",q[F["코스피+신고가+대금30억↑"]].groupby("yr").r.agg(lambda s:round(s.mean()*100,1)).to_dict())
R=pd.read_pickle("sang5.pkl");z=R[R.ent=="상한가"];a=z[~z["풀림"].astype(bool)];b=z[z["풀림"].astype(bool)]
print("\n5분봉: 닿고 한 번도 안 풀림 %d건 다음시가 %+.2f | 풀린 적 있음 %d건 종가청산 %+.2f 손절1%% %+.2f 손절2%% %+.2f"%(len(a),a["다음시가"].mean()*100,len(b),b["종가청산"].mean()*100,b["손절1%"].mean()*100,b["손절2%"].mean()*100))
al,bl=q.r[q.lock].mean(),q.r[~q.lock].mean();print("비용 0.35%% 넣은 손익분기 잠김확률 %.1f%% (지금 %.1f%%)"%((.0035-bl)/(al-bl)*100,q.lock.mean()*100));
for p in(.63,.66,.70,.75,.80):print(p,"%+.2f%%"%((p*al+(1-p)*bl-.0035)*100))
rng=np.random.default_rng(0);x=(z["손절2%"].values-.0035);x=x[np.isfinite(x)];W=np.zeros(100000)
for s in range(0,100000,10000):W[s:s+10000]=np.log1p(np.clip(rng.choice(x,(10000,490)),-.95,None)).sum(1)
W=np.exp(W);print("\n실력 없이 하루 2번 전액 상따(손절2%%) 1년 10만 명: 중앙 %.2f배, 원금 넘김 %.1f%%, 상위1%% %.1f배, 1등 %.0f배"%(np.median(W),(W>1).mean()*100,np.percentile(W,99),W.max()))
for e in(.002,.005,.01):
    W2=np.zeros(20000)
    for s in range(0,20000,10000):W2[s:s+10000]=np.log1p(np.clip(rng.choice(x-x.mean()+e,(10000,490)),-.95,None)).sum(1)
    W2=np.exp(W2);print("건당 순 +%.1f%% 실력: 1년 중앙 %.1f배, 손실확률 %.0f%%, 상위1%% %.0f배"%(e*100,np.median(W2),(W2<1).mean()*100,np.percentile(W2,99)))
print("23만→10억 = %.0f배, 245일이면 하루 %+.1f%%"%(1e9/2.3e5,((1e9/2.3e5)**(1/245)-1)*100))
