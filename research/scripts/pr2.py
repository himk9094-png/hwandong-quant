import numpy as np,pandas as pd,sys,warnings;warnings.filterwarnings("ignore")
sys.path.insert(0,"../..")
from backtest import smallcap as S
Y=pd.read_pickle(sys.argv[1]);Z=np.load("bk.npz",allow_pickle=True);d=[str(x) for x in Z["d"]];tx=np.array([S.sell_tax(x) for x in d]);Y["tax"]=tx[np.minimum(Y.i+Y.w.clip(1,5),len(d)-1)];DT=pd.to_datetime(d);days=np.sort(Y.i.unique());yrs=(DT[days[-1]]-DT[days[0]]).days/365.25
def sim(z,slot,slip,ret=False):
    e=(z.r-z.tax-.0003-2*slip).groupby(z.i).sum()/slot;e=e.reindex(days).fillna(0);v=np.cumprod(1+np.maximum(e.values,-.99));q=((v[-1]**(1/yrs)-1)*100,(v/np.maximum.accumulate(v)-1).min()*100);return (q,e) if ret else q
print("기간",d[days[0]],d[days[-1]],"| 전체 평균 밤 %+.2f%%"%(Y.r.mean()*100))
Y["rk"]=Y.groupby("i").p.rank(ascending=False,method="first")
for nm,m in(("전체",Y.v20>0),("평소대금 10억↑",Y.v20>=1e9),("평소대금 50억↑",Y.v20>=5e9),("평소대금 200억↑",Y.v20>=2e10),("코스피",Y.kp),("코스닥",~Y.kp)):
    W=Y[m];rk=W.groupby("i").p.rank(ascending=False,method="first")
    for n in(5,10,20):
        z=W[rk<=n];print("%-14s %2d개 건당총 %+.2f (18~21 %+.2f, 22~26 %+.2f) 승률 %.0f 예측 %+.2f | 밀림0 %.0f/%.0f · 0.05%% %.0f/%.0f · 0.1%% %.0f/%.0f · 0.15%% %.0f/%.0f · 0.25%% %.0f/%.0f"%(nm,n,z.r.mean()*100,z.r[z.yr<=2021].mean()*100,z.r[z.yr>2021].mean()*100,(z.r>0).mean()*100,z.p.mean()*100,*sim(z,n,0),*sim(z,n,.0005),*sim(z,n,.001),*sim(z,n,.0015),*sim(z,n,.0025)))
print("\n예측값이 문턱을 넘을 때만(최대 10칸, 못 채우면 현금)")
for t in(.004,.006,.008,.01,.015):
    z=Y[(Y.p>=t)&(Y.rk<=10)];print("예측 %.1f%%↑ 연 %4.0f건 매매일 %.0f%% 건당총 %+.2f (18~21 %+.2f, 22~26 %+.2f) | 0.1%% %.0f/%.0f · 0.15%% %.0f/%.0f · 0.25%% %.0f/%.0f"%(t*100,len(z)/yrs,z.i.nunique()/len(days)*100,z.r.mean()*100,z.r[z.yr<=2021].mean()*100,z.r[z.yr>2021].mean()*100,*sim(z,10,.001),*sim(z,10,.0015),*sim(z,10,.0025)))
z=Y[Y.rk<=10];(q,e)=sim(z,10,.001,True);yy=DT.year.values[days];print("\n10개·0.1%% 연도별",{int(y):round((np.prod(1+e.values[yy==y])-1)*100) for y in np.unique(yy)});b=np.sort(e.values)[::-1];e2=e.values.copy();e2[e2>=b[9]]=0;print("최고 10일 빼면 연 %.0f%%, 최고 30일 빼면 %.0f%%"%((np.prod(1+e2)**(1/yrs)-1)*100,(np.prod(1+np.where(e.values>=b[29],0,e.values))**(1/yrs)-1)*100));print("최악의 날",[(d[i],round(v*100,1)) for i,v in e.sort_values().head(5).items()],"최고",[(d[i],round(v*100,1)) for i,v in e.sort_values().tail(5).items()])
print("고른 종목 성격: 그날 등락 중앙 %+.1f%%, 평소대금 중앙 %.0f억, 시총 중앙 %.0f억, 코스피 %.0f%%, 다음날 정지 %.2f%%"%(z.ret.median()*100,z.v20.median()/1e8,z.mc.median()/1e8,z.kp.mean()*100,(z.w>1).mean()*100));g=pd.cut(z.ret,[-.31,-.1,-.05,0,.05,.1,.2,.29]);print(z.groupby(g).r.agg(["size",lambda s:round(s.mean()*100,2)]).to_string())
print("\n문턱×칸수: 0.05% / 0.1% / 0.15% / 0.25% 밀림 (연/낙폭), 앞(18~21)·뒤(22~26)는 0.1% 기준")
half=days[yy>2021][0]
def seg(e,a):
    v=np.cumprod(1+np.maximum(e.values[a],-.99));return (v[-1]**(1/(a.sum()/245.5))-1)*100
for t in(0,.006,.008,.01,.012,.015):
    for sl in(3,5,10):
        z=Y[(Y.p>=t)&(Y.rk<=sl)];(q,e)=sim(z,sl,.001,True);print("예측%.1f%%↑ %2d칸 연%4.0f건 건당총 %+.2f | "%(t*100,sl,len(z)/yrs,z.r.mean()*100)," · ".join("%.0f/%.0f"%sim(z,sl,s) for s in(.0005,.001,.0015,.0025)),"| 앞 %.0f 뒤 %.0f"%(seg(e,days<half),seg(e,days>=half)))
