from dayt import *
q=prev(PO_["소형"]);q[0]=False;rk=prev(np.nan_to_num(V20)).astype(float);al1=np.ones(Gp.shape,bool);hi,lo=Hh/C1-1,Ll/C1-1
def ts(tp,sl,In=In):o=np.where(hi>=tp,tp,In);return np.where(lo<=-sl,-sl,o)
for g in(-.02,-.03,-.04,-.05):
    for nm,r in(("종가",In),("+10/-3",ts(.10,.03)),("+10/-5",ts(.10,.05))):
        print(g,nm,[(sp,*np.round(port(q&valid&(Gp<g),r,al1,2*S.COMM+2*sp,5,rk)[:4],1)) for sp in(.0015,.0025,.005)])
w=q&valid&(Gp<-.03);w[:M[0]]=0;c=w.sum(1);x=np.where(w,In,0).sum(1);t=np.argsort(-c)[:15];print("건",w.sum(),"가장 많은 15일 비중 %.0f%%"%(c[t].sum()/c.sum()*100),"그 15일 평균 %.2f%%"%(x[t].sum()/c[t].sum()*100),"나머지 평균 %.2f%%"%((x.sum()-x[t].sum())/(c.sum()-c[t].sum())*100))
b=PO_["대형"];qq=prev(top(b,V20,.2));qq[0]=False;t=C1+.5*rg;r=Cc*(1+nx)/t-1;f=(Hh>=t)&(rg>0)&nxok&(t<1.28)
print("대형",[(sp,*np.round(port(qq&valid&(Gp>.02)&(Gp<.08),r,f,2*S.COMM+2*sp,5,rk)[:4],1)) for sp in(.0005,.001,.0015,.0025)])
