import re
s=open("pred.py").read()
head=s[:s.index("F={")];exec(head)
import os
rs=np.random.default_rng(7);NR=float(sys.argv[1]) if len(sys.argv)>1 else .12
trn=np.vstack([tr[1:],np.zeros((1,len(K)),bool)])
# 다음 거래 가능일의 시가까지 수익(거래정지면 재개일 시가, 120일 넘으면 전액 손실)
gg=np.nan_to_num(gap);nx=np.full(ret.shape,np.nan,np.float32);wait=np.zeros(ret.shape,np.int16)
acc=np.full(len(K),np.nan);w=np.zeros(len(K))
for i in range(T-2,-1,-1):
    t=tr[i+1];acc=np.where(t,gg[i+1],(1+r0[i+1])*(1+acc)-1);w=np.where(t,1,w+1);nx[i]=np.where(w>250,-1,acc);wait[i]=np.minimum(w,999)
rng_=np.maximum(hi-lo,.005)
def feats(e,vf):   # e=신호를 낼 때 가격/실제 종가-1, vf=그때까지 거래량 비율
    r_=((1+ret)*(1+e)-1).astype(np.float32);l_=lp+np.log1p(e).astype(np.float32);h_,o_=np.maximum(hi,r_),np.minimum(lo,r_);v_=val*vf;lv_=np.log(np.maximum(v_,1e5)).astype(np.float32);lvt=np.log(np.maximum(val,1e5)).astype(np.float32);l20p=sh(np.log(np.maximum(v20,1e5)).astype(np.float32));m_=np.nan_to_num(np.nanmean(np.where(uni,np.clip(r_,-.3,.3),np.nan),axis=1)).astype(np.float32);mom=lambda n:l_-sh(lp,n);mt=pd.Series(mkt)
    ry=sh(ret);R=(h_-o_).astype(np.float32);ry5=sh((hi-lo).astype(np.float32))
    F={"오늘등락":r_,"갭":gap,"시가후":((1+r_)/(1+gap)-1).astype(np.float32),"종가위치":((r_-o_)/np.maximum(h_-o_,1e-4)).astype(np.float32),"고가대비":((1+r_)/(1+h_)-1).astype(np.float32),"고저폭":R,"고저폭20":(roll(ry5,19,"mean")*19+R)/20,"변동20":roll(ry,20,"std"),"5일":mom(5),"20일":mom(20),"60일":mom(60),"250일":mom(250),
     "대금급증":lv_-l20p,"대금어제비":lv_-sh(lvt),"평소대금":l20p,"회전율":np.log(np.maximum(v_,1)/np.maximum(mc,1)).astype(np.float32),"시총":np.log(np.maximum(mc*(1+e),1)).astype(np.float32),"주가":np.log(np.maximum(cl*(1+e),1)).astype(np.float32),"코스피":kp.astype(np.float32),
     "250고점비":(l_-np.maximum(roll(sh(lp),250,"max"),l_)).astype(np.float32),"60저점비":(l_-np.minimum(roll(sh(lp),60,"min"),l_)).astype(np.float32),"20일최고등락":np.fmax(roll(ry,20,"max"),r_),"20일급등횟수":roll(sh((hi>=.1).astype(np.float32)),20,"sum")+(h_>=.1),"60일상한가":roll(sh((hi>=.29).astype(np.float32)),60,"sum"),"어제등락":ry,"그제등락":sh(ret,2),"시장오늘":br(m_),"시장5일":br(mt.shift(1).rolling(4).sum().values+m_),"급등종목수":br((np.where(uni,h_,0)>=.2).sum(1)),"요일":br(DT.dayofweek.values.astype(np.float32))}
    return F
FN={k:g("F_"+k) for k in("ni","equity","rev")}
M=uni&tr&(val>0)&(ret<.28);M[:260]=False;M[T-3:]=False;ii,kk=np.nonzero(M);print("행",len(ii),"| 다음날 거래정지",round((wait[ii,kk]>1).mean()*100,3),"%",flush=True)
def mat(F):return np.column_stack([np.asarray(F[k])[ii,kk].astype(np.float32) for k in F]+[np.clip(FN["ni"][ii,kk]/np.maximum(mc[ii,kk],1),-2,2),np.clip(FN["equity"][ii,kk]/np.maximum(mc[ii,kk],1),-5,20),np.clip(FN["rev"][ii,kk]/np.maximum(mc[ii,kk],1),0,50)]).astype(np.float32)
e=np.clip(rs.normal(0,1,ret.shape)*NR*rng_,-.08,.08).astype(np.float32);vf=np.clip(rs.normal(.92,.03,ret.shape),.75,1).astype(np.float32)
X=mat(feats(e,vf));gc.collect()
yr=DT.year.values[ii];y1=np.clip(np.nan_to_num(nx[ii,kk]),-.1,.15);p=np.full(len(ii),np.nan,np.float32);first={y:np.flatnonzero(DT.year==y)[0] for y in range(2018,2027)}
pr=dict(num_leaves=63,learning_rate=.05,min_data_in_leaf=400,feature_fraction=.6,bagging_fraction=.6,bagging_freq=1,lambda_l2=5,num_threads=2,verbose=-1,max_bin=127,objective="regression")
os.makedirs("mdl",exist_ok=True)
for y in range(2018,2027):
    a=np.flatnonzero(ii<first[y]-2);a=np.sort(rs.choice(a,min(len(a),1500000),replace=False));b=np.flatnonzero(yr==y);m=lgb.train(pr,lgb.Dataset(X[a],y1[a]),200);p[b]=m.predict(X[b]);m.save_model(f"mdl/on_{y}.txt");print(y,end=" ",flush=True)
Y=pd.DataFrame(dict(i=ii,k=kk,p=p,r=nx[ii,kk],w=wait[ii,kk],yr=yr,v20=v20[ii,kk],mc=mc[ii,kk],kp=kp[ii,kk],ret=ret[ii,kk],e=e[ii,kk],px=cl[ii,kk]));Y["code"]=np.array([str(x) for x in Z["c"]])[K][kk];Y=Y[Y.yr>=2018];Y.to_pickle(f"pred2_{NR}.pkl");print("저장")
