import io,contextlib,itertools
with contextlib.redirect_stdout(io.StringIO()):
    import vid
import numpy as np,pandas as pd
import cut as C
vr,ret=vid.vr,vid.ret;sig=(vr>=3)&(np.abs(ret)<=.03)&vid.ok;sig[:vid.st]=False;T=vid.T;n=30;c=np.full((T,n),-1,np.int32)
for i in range(vid.st,T):
    k=np.flatnonzero(sig[i]);k=k[np.argsort(-vr[i,k])[:n]];c[i,:len(k)]=k
i0,i1=vid.st,T-4;DT=vid.DT;y=(DT[i1]-DT[i0]).days/365.25;h=vid.Y21;R=[]
for stop,tl,H,slots in itertools.product((.03,.05,.08,.12,1.),(1.,.1,.2),(1,5,10,20,40,60),(10,20)):
    e,r=C.sim(c,C.gap,C.hi,C.lo,C.ret,C.tr,C.al,C.tax,i0,i1,slots,stop,tl,H,1,.001,.003,.00015);f=lambda v,t:(max(v,1e-9)**(1/t)-1)*100
    R.append((stop,tl,H,slots,f(e[-1],y),(e/np.maximum.accumulate(e)-1).min()*100,f(e[h-i0],(DT[h]-DT[i0]).days/365.25),f(e[-1]/e[h-i0],(DT[i1]-DT[h]).days/365.25),r[:,1].mean()*100,(r[:,1]>0).mean()*100))
R=pd.DataFrame(R,columns="손절 추적 보유 칸 연 낙폭 앞 뒤 건당순 승률".split());print("규칙",len(R),"플러스",(R.연>0).sum(),"앞뒤 모두 플러스",((R.앞>0)&(R.뒤>0)).sum(),"14%% 초과 %d"%(R.연>14.1).sum(),"중앙 %.1f"%R.연.median());print(R.sort_values("연",ascending=False).head(6).round(2).to_string(index=False))
