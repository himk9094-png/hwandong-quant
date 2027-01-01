s=open("opt.py").read();s=s[:s.index('if __name__=="__main__":')]
a=s.index("def pools(");b=s.index("keep=np.flatnonzero")
new='''SM=[3,2,5,4,6,7,1,24];RKS={}
U={};mcap=m["mcap"].values.copy();v20=m["val20"].values.copy()
def build(lo,hi,sts,top):
    S.CAP_LO,S.SMALL_Q=lo,hi;rk=A.rank_days(m,F,sts,M,True);o=np.zeros(P.shape,np.int8);ks=sorted(i for i,q in rk if q==1)
    for a_,b_ in zip(ks,ks[1:]+[T+1]):
        for s_ in sts:
            j=[col[c] for c in rk[a_,1][s_][:top]];o[a_-1:b_-1,j]+=1
    return np.where(good,o,0).astype(np.int8)
U["소형"]=build(0.,.2,SM,20);U["중형"]=build(.4,.8,[3,2,4,6,7,24],20);U["대형"]=build(.8,1.,[26,27,28,22,23],20);S.CAP_LO,S.SMALL_Q=0.,.2
PO_={k:v>0 for k,v in U.items()};PO_["전체"]=PO_["소형"]|PO_["중형"]|PO_["대형"];m=F=None;gc.collect()
'''
s=s[:a]+new+s[b:]
s=s.replace("del Hi,Lw,P,ret",'''CNT={k:z(v) for k,v in U.items()};V20=z(v20);TO=z(v20/np.where(mcap>0,mcap,np.nan));SURG=z(vr)
BBU=z(X(P,up_));H20=z(P>h20);H60=z(P>h60);GCR=z(X(ma[5],ma[20]));MAC=z(X(mc_,ms));NB=z((ma[20]>ma[60])&(ma[60]>ma[120])&X(P,ma[20]));HI_=z(Hi);R20=z(D.pct_change(20).values)
del mcap,v20,mc_,ms,U
del Hi,Lw,P,ret''')
open("liqb.py","w").write(s)
