import numpy as np,pandas as pd,sys,gc,warnings;warnings.filterwarnings("ignore")
import lightgbm as lgb
sys.path.insert(0,"../..")
from backtest import smallcap as S
Z=np.load("bk.npz",allow_pickle=True);H=np.load("hl.npz");d=[str(x) for x in Z["d"]];T=len(d);DT=pd.to_datetime(d);K=np.flatnonzero(Z["uni"].any(0));g=lambda k,z=Z:z[k][:,K]
ret,gap,intra,v20,val,mc=[g(k) for k in("ret","gap","intra","v20","val","mcap")];uni=g("uni");tr=g("tr");kp=g("kp");hro,lro,cl=g("hro",H)-1,g("lro",H)-1,g("close",H)
hi=(1+gap)*(1+hro)-1;lo=(1+gap)*(1+lro)-1
def sh(a,n=1):return np.vstack([np.full((n,a.shape[1]),np.nan,a.dtype),a[:-n]])
def fw(a):return np.vstack([a[1:],np.full((1,a.shape[1]),np.nan,np.float32)])
r0=np.nan_to_num(ret);lp=np.log1p(np.clip(r0,-.95,None)).cumsum(0).astype(np.float32);mom=lambda n:lp-sh(lp,n)
D=lambda a:pd.DataFrame(a);roll=lambda a,n,f:getattr(D(a).rolling(n,max(2,n//2)),f)().values.astype(np.float32)
rng=(hi-lo).astype(np.float32);lv=np.log(np.maximum(val,1e5)).astype(np.float32);l20=np.log(np.maximum(v20,1e5)).astype(np.float32)
mkt=np.nanmean(np.where(uni,np.clip(ret,-.3,.3),np.nan),axis=1);mkt=np.nan_to_num(mkt).astype(np.float32);br=lambda a:np.repeat(a[:,None],len(K),1).astype(np.float32)
F={"오늘등락":ret,"갭":gap,"시가후":intra,"종가위치":((ret-lo)/np.maximum(hi-lo,1e-4)).astype(np.float32),"고가대비":((1+ret)/(1+hi)-1).astype(np.float32),"고저폭":rng,"고저폭20":roll(rng,20,"mean"),"변동20":roll(ret,20,"std"),"5일":mom(5),"20일":mom(20),"60일":mom(60),"250일":mom(250),
 "대금급증":lv-sh(l20),"대금어제비":lv-sh(lv),"평소대금":l20,"회전율":np.log(np.maximum(val,1)/np.maximum(mc,1)).astype(np.float32),"시총":np.log(np.maximum(mc,1)).astype(np.float32),"주가":np.log(np.maximum(cl,1)).astype(np.float32),"코스피":kp.astype(np.float32),
 "250고점비":(lp-roll(lp,250,"max")).astype(np.float32),"60저점비":(lp-roll(lp,60,"min")).astype(np.float32),"20일최고등락":roll(ret,20,"max"),"20일급등횟수":roll((hi>=.1).astype(np.float32),20,"sum"),"60일상한가":roll((hi>=.29).astype(np.float32),60,"sum"),"어제등락":sh(ret),"그제등락":sh(ret,2),"시장오늘":br(mkt),"시장5일":br(pd.Series(mkt).rolling(5).sum().values),"급등종목수":br((np.where(uni,hi,0)>=.2).sum(1)),"요일":br(DT.dayofweek.values.astype(np.float32))}
N={k:g("F_"+k) for k in("ni","op","equity","rev")};F["순익/시총"]=np.clip(N["ni"]/np.maximum(mc,1),-2,2);F["자본/시총"]=np.clip(N["equity"]/np.maximum(mc,1),-5,20);F["매출/시총"]=np.clip(N["rev"]/np.maximum(mc,1),0,50)
trn=np.vstack([tr[1:],np.zeros((1,len(K)),bool)]);M=uni&trn&(ret<.29)&np.isfinite(fw(gap))&(np.abs(np.nan_to_num(fw(gap)))<=.301);M[:260]=False
ii,kk=np.nonzero(M);n1=lambda a:fw(a.astype(np.float32))[ii,kk]
X=np.column_stack([F[k][ii,kk].astype(np.float32) for k in F]);names=list(F);Y=pd.DataFrame(dict(i=ii,k=kk,g1=n1(gap),h1=n1(hi),l1=n1(lo),r1=n1(ret),v1=n1(lv)-lv[ii,kk],v20=v20[ii,kk],mc=mc[ii,kk]));del F,Z,H,N;gc.collect()
Y["yr"]=DT.year.values[Y.i];print("행",len(Y),"지표",len(names),"| 내일 고가 +10%% 이상 비율 %.2f%%, +20%% %.2f%%"%((Y.h1>=.1).mean()*100,(Y.h1>=.2).mean()*100),flush=True)
rs=np.random.default_rng(0);P={k:np.full(len(Y),np.nan,np.float32) for k in("급등","밤","하루")};imp=0
pr=dict(num_leaves=63,learning_rate=.05,min_data_in_leaf=400,feature_fraction=.6,bagging_fraction=.6,bagging_freq=1,lambda_l2=5,num_threads=2,verbose=-1,max_bin=127)
for y in range(2019,2027):
    a=np.flatnonzero((Y.yr.values<y)&(Y.i.values<np.flatnonzero(DT.year==y)[0]-1));a=np.sort(rs.choice(a,min(len(a),1500000),replace=False));b=np.flatnonzero(Y.yr.values==y);Xa,Xb=X[a],X[b]
    m=lgb.train({**pr,"objective":"binary"},lgb.Dataset(Xa,(Y.h1.values[a]>=.1).astype(int),free_raw_data=True),200);P["급등"][b]=m.predict(Xb);imp=imp+m.feature_importance("gain")
    P["밤"][b]=lgb.train({**pr,"objective":"regression"},lgb.Dataset(Xa,np.clip(Y.g1.values[a],-.1,.15)),200).predict(Xb)
    P["하루"][b]=lgb.train({**pr,"objective":"regression"},lgb.Dataset(Xa,np.clip(Y.r1.values[a],-.15,.2)),200).predict(Xb);print(y,"완료",flush=True)
for k in P:Y["p_"+k]=P[k]
Y=Y[Y.yr>=2019];Y.to_pickle("pred.pkl");print("중요 지표",[(names[j],round(imp[j]/imp.sum()*100)) for j in np.argsort(-imp)[:10]])
