import warnings;warnings.filterwarnings("ignore")
s=open("trade.py").read();exec(s[:s.index("M=S.reb_days")])
import glob,gc
M=S.reb_days(d,"M");cs=list(m["codes"]);T=len(d);al=m["alive"].values;ls=np.asarray(m["listing_state"])[:T]>0;good=~ls&al
def build(lo,hi,sts,top=20):
    S.CAP_LO,S.SMALL_Q=lo,hi;rk=A.rank_days(m,F,sts,M,True);o=np.zeros((T,len(cs)),np.int16);ks=sorted(i for i,q in rk if q==1)
    for a,b in zip(ks,ks[1:]+[T+1]):
        for s_ in sts:o[a-1:b-1,[col[c] for c in rk[a,1][s_][:top]]]|=(1<<sts.index(s_))
    return np.where(good,o,0).astype(np.int16)
U={"소형":build(0.,.2,[3,2,5,4,6,7,1,24]),"중형":build(.4,.8,[3,2,5,4,6,7,1,24]),"대형":build(.8,1.,[26,27,28,22,23,24])}
k=np.flatnonzero(np.any([u.any(0) for u in U.values()],axis=0));print("종목",len(k),{a:int((u>0)[M[0]:].sum(1).mean()) for a,u in U.items()})
f=lambda a:np.nan_to_num(np.asarray(a,dtype=np.float32)[:,k]);O=dict(ret=f(m["ret"]),gap=f(m["gap"]),intra=f(m["intra"]),val=f(m["val"]),v20=f(m["val20"]),mcap=f(m["mcap"]),al=al[:,k],tr=np.asarray(m["tradable"])[:,k],ls=ls[:,k],M=np.array(M),d=np.array(d),c=np.array(cs)[k])
del m,F;gc.collect();kc=[cs[i] for i in k];h=[];l=[]
for g in sorted(glob.glob(str(S.STORE)+"/krx/*.parquet")):
    K=pd.read_parquet(g,columns=["date","code","close","high","low"]);K=K[K.code.isin(kc)];K["h"]=(K.high/K.close).astype("float32");K["l"]=(K.low/K.close).astype("float32");h.append(K[["date","code","h","l"]])
K=pd.concat(h);pv=lambda c:K.pivot_table(index="date",columns="code",values=c,aggfunc="last").reindex(index=d,columns=kc).fillna(1).values.astype(np.float32)
np.savez("liqm.npz",hr=pv("h"),lr=pv("l"),**{"U_"+a:u[:,k] for a,u in U.items()},**O);print("저장")
