s=open("pred2.py").read();s=s[s.index("s=open"):] if s.startswith("s=open") else s
src=open("pred2.py").read();head=src[:src.index("yr=DT.year.values[ii]")];exec(head)
# head: X(신호 시점 잡음 넣은 지표), ii,kk, 행렬들
np.savez("path.npz",gap=gap,hi=hi.astype(np.float32),lo=lo.astype(np.float32),ret=ret,tr=tr,al=g("al"),v20=v20,mc=mc,kp=kp,cl=cl)
def payoff(stop,trail,H):
    # 종가 매수(1.0). 손절선은 하루 시작 전에 확정(전날까지 최고가 기준) → 일봉만으로 정확히 계산됨
    n=len(ii);lvl=np.ones(n,np.float32);pk=np.ones(n,np.float32);out=np.full(n,np.nan,np.float32);op=np.ones(n,bool)
    for h in range(1,H+1):
        j=ii+h;ok=op&(j<T);q=np.flatnonzero(ok);a,b=j[q],kk[q];t=tr[a,b];L=lvl[q];st=np.maximum(1-stop,pk[q]*(1-trail)) if trail else np.full(len(q),1-stop,np.float32)
        O=L*(1+np.nan_to_num(gap[a,b]));lw=L*(1+np.nan_to_num(lo[a,b]));C=L*(1+np.nan_to_num(ret[a,b]));Hh=L*(1+np.nan_to_num(hi[a,b]))
        e1=t&(O<=st);e2=t&~e1&(lw<=st);out[q[e1]]=O[e1]-1;out[q[e2]]=st[e2]*.998-1;x=e1|e2
        if h==H:out[q[~x]]=C[~x]-1
        op[q[x]]=False;lvl[q]=C;pk[q]=np.maximum(pk[q],Hh)
    return out
n1=lambda a:np.vstack([a[1:],np.full((1,a.shape[1]),np.nan,np.float32)])[ii,kk]
h1,l1=n1(hi.astype(np.float32)),n1(lo.astype(np.float32))
TG={"급등":(h1>=.1).astype(np.float32),"오르고안빠짐":((h1>=.07)&(l1>-.02)).astype(np.float32),"1일손절3":np.clip(np.nan_to_num(payoff(.03,None,1)),-.05,.2),"5일추적":np.clip(np.nan_to_num(payoff(.03,.07,5)),-.05,.3),"10일추적":np.clip(np.nan_to_num(payoff(.05,.10,10)),-.07,.4)}
yr=DT.year.values[ii];first={y:np.flatnonzero(DT.year==y)[0] for y in range(2018,2027)};out=pd.DataFrame(dict(i=ii,k=kk,yr=yr))
pr=dict(num_leaves=63,learning_rate=.05,min_data_in_leaf=400,feature_fraction=.6,bagging_fraction=.6,bagging_freq=1,lambda_l2=5,num_threads=2,verbose=-1,max_bin=127)
P={k:np.full(len(ii),np.nan,np.float32) for k in TG}
for y in range(2018,2027):
    a=np.flatnonzero(ii<first[y]-12);a=np.sort(rs.choice(a,min(len(a),1200000),replace=False));b=np.flatnonzero(yr==y);ds=lgb.Dataset(X[a],TG["급등"][a],free_raw_data=False,params=dict(max_bin=127));ds.construct()
    for k,t in TG.items():
        ds.set_label(t[a]);P[k][b]=lgb.train({**pr,"objective":"binary" if k in("급등","오르고안빠짐") else "regression"},ds,160).predict(X[b])
    print(y,end=" ",flush=True)
for k in P:out["p_"+k]=P[k]
out=out[out.yr>=2018].reset_index(drop=True);out.to_pickle("pred3.pkl");print("저장",len(out))
