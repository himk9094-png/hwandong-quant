import numpy as np,pandas as pd,itertools,sys
sys.path.insert(0,"../..")
from backtest import smallcap as S
E=pd.read_pickle("sang.pkl");Z=np.load("bk.npz",allow_pickle=True);d=[str(x) for x in Z["d"]];DT=pd.to_datetime(d);T=len(d);ret=Z["ret"]
X=.295;q=E[(E.hi>=X+.002)&(E.gap<.25)].copy();q["r"]=(1+q.ret)*(1+q.g1)/1.3-1;q["lock"]=q.ret>=.29;q=q[q.r.notna()]
tch=np.zeros(ret.shape,bool);e=E[E.hi>=.29];tch[e.i,e.k]=True
P=np.cumprod(1+np.nan_to_num(ret),0);i,k=q.i.values,q.k.values
q["r5"]=P[i-1,k]/P[i-6,k]-1;q["r60"]=P[i-1,k]/P[np.maximum(i-61,0),k]-1;q["h250"]=[P[max(a-250,0):a,b].max() for a,b in zip(i,k)];q["newhi"]=P[i-1,k]*1.3>q.h250
q["prevlim"]=ret[i-1,k]>=.29;q["cnt"]=q.groupby("i").k.transform("size");mk=pd.Series(np.nanmean(np.where(Z["uni"],np.clip(ret,-.3,.3),np.nan),axis=1)).fillna(0).values;q["mkt1"]=mk[i-1]
q["cal"]=np.where(q.y2,"21~","~20")
print("전체 건당(비용 전) %+.2f / %+.2f, 잠김 %.0f%%"%(q.r[~q.y2].mean()*100,q.r[q.y2].mean()*100,q.lock.mean()*100))
C={"전체":q.k>=0,"갭 2%미만":q.gap<.02,"갭 2~10%":q.gap.between(.02,.1),"갭 10%↑":q.gap>=.1,"시총 500억미만":q.mc<5e10,"시총 500~1500억":q.mc.between(5e10,1.5e11),"시총 1500억~5천억":q.mc.between(1.5e11,5e11),"시총 5천억↑":q.mc>=5e11,"평소대금 5억미만":q.v20<5e8,"평소대금 5~30억":q.v20.between(5e8,3e9),"평소대금 30억↑":q.v20>=3e9,"전날도 상한가":q.prevlim,"전날 +5~29%":q.pr.between(.05,.29),"전날 ±3%":q.pr.abs()<.03,"전날 -3%↓":q.pr<-.03,"52주 신고가":q.newhi,"신고가 아님":~q.newhi,"3개월 -20%↓":q.r60<-.2,"3개월 +50%↑":q.r60>.5,"코스피":q.kp,"코스닥":~q.kp,"상한가 3개이하 날":q.cnt<=3,"상한가 8개이상 날":q.cnt>=8,"전날 시장상승":q.mkt1>0,"전날 시장-1%↓":q.mkt1<-.01,"주가 2천원미만":q.px<2000,"주가 1만원↑":q.px>=10000}
print("%-18s 건수  잠김%%  건당~20  건당21~  | 잠기면 / 풀리면"%"조건")
for n,m in C.items():
    z=q[m];print("%-18s %5d  %3.0f  %+6.2f  %+6.2f  | %+.1f / %+.1f"%(n,len(z),z.lock.mean()*100,z.r[~z.y2].mean()*100,z.r[z.y2].mean()*100,z.r[z.lock].mean()*100,z.r[~z.lock].mean()*100))
R=[]
ks=[x for x in C if x not in("전체","상한가 3개이하 날","상한가 8개이상 날")]
for r in(1,2,3):
    for c in itertools.combinations(ks,r):
        m=np.logical_and.reduce([C[x].values for x in c]);z=q[m]
        if (~z.y2).sum()>=150 and z.y2.sum()>=100:R.append((" + ".join(c),len(z),z.lock.mean()*100,z.r[~z.y2].mean()*100,z.r[z.y2].mean()*100))
R=pd.DataFrame(R,columns="조건 건수 잠김 전 후".split());pd.set_option("display.width",200);pd.set_option("display.max_colwidth",80)
print("\n조합",len(R),"| 비용 0.45%% 넘김: 전 %d, 후 %d, 둘 다 %d"%((R.전>.45).sum(),(R.후>.45).sum(),((R.전>.45)&(R.후>.45)).sum()))
print("2020까지 상위 12 → 이후");print(R.sort_values("전",ascending=False).head(12).round(2).to_string(index=False));print("상위50 이후 중앙 %.2f"%R.sort_values("전",ascending=False).head(50).후.median())
print("\n손익분기: 잠김확률별 건당 기대(잠기면 %.1f, 풀리면 %.1f)"%(q.r[q.lock].mean()*100,q.r[~q.lock].mean()*100));a,b=q.r[q.lock].mean()*100,q.r[~q.lock].mean()*100
for p in(.5,.6,.65,.7,.75,.8):print("%.0f%%: %+.2f%% | 풀릴때 -3%%에서 자르면 %+.2f%%"%(p*100,p*a+(1-p)*b,p*a+(1-p)*-3))
q.to_pickle("sang_q.pkl")
z=q[q.i>=T-60];print("최근 60일 사건",len(z),"종목",z.k.nunique())
