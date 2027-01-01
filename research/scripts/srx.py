import numpy as np,pandas as pd,itertools,cut as C
Y=pd.read_pickle("sr.pkl");T=C.T;DT=C.DT;i0=int(Y.i.min());i1=int(Y.i.max());C.i0,C.i1=i0,i1;y=(DT[i1]-DT[i0]).days/365.25;h=next(i for i,x in enumerate(C.d) if x>="2022")
for nm,W in(("전체",Y),("위험공시 제외",Y[Y.uni])):
    n=30;z=W[W.groupby("i").p.rank(ascending=False,method="first")<=n].sort_values(["i","p"],ascending=[True,False]);c=np.full((T,n),-1,np.int32);c[z.i.values,z.groupby("i").cumcount().values]=z.k.values;R=[]
    for stop,tl,H in itertools.product((.03,.05,.08,.12,.2,1.),(1.,.1,.2,.3),(5,10,20,40,60)):
        e,r=C.sim(c,C.gap,C.hi,C.lo,C.ret,C.tr,C.al,C.tax,i0,i1,10,stop,tl,H,1,.001,.003,.00015);f=lambda v,t:(max(v,1e-9)**(1/t)-1)*100
        R.append((stop,tl,H,f(e[-1],y),(e/np.maximum.accumulate(e)-1).min()*100,f(e[h-i0],(DT[h]-DT[i0]).days/365.25),f(e[-1]/max(e[h-i0],1e-9),(DT[i1]-DT[h]).days/365.25),(r[:,1]>0).mean()*100,r[r[:,1]>0,1].mean()*100,r[r[:,1]<=0,1].mean()*100))
    R=pd.DataFrame(R,columns="손절 추적 보유 연 낙폭 앞 뒤 승률 이긴 진".split());print("\n",nm,"규칙",len(R),"플러스",(R.연>0).sum(),"앞뒤 모두",((R.앞>0)&(R.뒤>0)).sum(),"중앙 %.0f"%R.연.median());print(R.sort_values("연",ascending=False).head(4).round(1).to_string(index=False))
