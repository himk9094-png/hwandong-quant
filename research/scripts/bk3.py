from bk2 import *
spy=pd.read_pickle("etf/SPY.pkl").c;spy.index=pd.to_datetime(spy.index).normalize();v=DT.values;j1=np.searchsorted(spy.index.values,v,side="left")-1;j0=np.searchsorted(spy.index.values,np.r_[v[0],v[:-1]],side="left")-1;u=np.where(j1>j0,spy.values[j1]/spy.values[j0]-1,0.)
Pd={k:sh(q) for k,q in Pk.items()};Pd["갭-2~-5%"]=(gap<-.02)&(gap>-.05);Pd["갭-5%↓"]=gap<=-.05;Pd["갭-2%↓+흑자"]=(gap<-.02)&BO["흑자(순이익)"];Pd["갭-2%↓+소형"]=(gap<-.02)&(RK["소형"]>.7);Pd["갭-2%↓+대형"]=(gap<-.02)&(RK["소형"]<.2);Pd["갭-2%↓+고ROE"]=(gap<-.02)&(RK["고ROE"]>.8);Pd["갭-2%↓+급락주"]=(gap<-.02)&(sh(RK["단기상승1일"])<.1);Pd["갭-3%↓+저PBR"]=(gap<-.03)&(RK["저PBR"]>.7);Pd["갭+2~5%"]=(gap>.02)&(gap<.05);Pd["전체"]=np.ones(ret.shape,bool)
UU=sh(U);UU[0]=False;UU&=tr
print("낮 매매 건당 총수익 %(비용 전) ~20 / 21~ | 세금·수수료·0.1%씩 슬립이면 약 0.45% 필요")
C={"미국-0.5%↓":u<-.005,"미국-1%↓":u<-.01,"미국-2%↓":u<-.02,"미국+0.5%↑":u>.005,"매일":np.ones(T,bool)}
R=[]
for p,q in Pd.items():
    o=[]
    for c,dy in C.items():
        w=UU&q&dy[:,None];z=lambda s:np.nanmean(ID[s][w[s]])*100 if w[s].any() else np.nan
        o.append("%s %+.2f/%+.2f"%(c,z(slice(0,Y21)),z(slice(Y21,T))))
        for b,m in(("전체",True),("코스피",kp),("코스닥",~kp)):
            for sl in(0.,.0005,.001,.0025):R.append([b,p,c,sl,*port(w&m,ID,dy,20,sl,sh(od))])
    print("%-16s"%p," | ".join(o))
R=pd.DataFrame(R,columns="시장 종목 미국 슬립 연 낙폭 전 후 건당총 날수 종목수".split());pd.set_option("display.width",220);pd.set_option("display.unicode.east_asian_width",True)
for sl in(0.,.001,.0025):
    x=R[R.슬립==sl];print("\n편도슬립",sl,len(x),"플러스",(x.연>0).sum(),"전후 둘다+",((x.전>0)&(x.후>0)).sum());print(x.sort_values("연",ascending=False).head(12).round(2).to_string(index=False))
