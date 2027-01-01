import re,glob
src=open("pred2.py").read();head=src[:src.index("M=uni&tr&(val>0)")];exec(head)
e=np.clip(rs.normal(0,1,ret.shape)*NR*rng_,-.08,.08).astype(np.float32)*0;vf=np.ones(ret.shape,np.float32)
U2=g("al")&tr&(val>0)&(v20>=1e8)&(ret<.29);U2[:260]=False;U2[T-42:]=False;ii,kk=np.nonzero(U2);take=lambda a:np.asarray(a)[ii,kk].astype(np.float32)
F0=feats(e,vf);cols=[];names=[]
for k in list(F0):cols.append(take(F0.pop(k)));names.append(k)
def add(n,a):cols.append(take(a));names.append(n)
vv=np.nan_to_num(val);V=vv/np.exp(lp);av=sh(roll(V.astype(np.float32),20,"mean"));vr=np.where(av>0,V/np.maximum(av,1e-9),0);flat=((vr>=3)&(np.abs(r0)<=.03)).astype(np.float32)
add("거래량3배+주가멈춤 20일",roll(flat,20,"sum"));add("거래량3배+주가멈춤 60일",roll(flat,60,"sum"))
sg=np.sign(r0).astype(np.float32);c20=roll((sg*vv).astype(np.float32),20,"sum")/np.maximum(roll(vv.astype(np.float32),20,"sum"),1);add("OBV 20일",c20);add("OBV 60일",roll((sg*vv).astype(np.float32),60,"sum")/np.maximum(roll(vv.astype(np.float32),60,"sum"),1))
clv=np.where(hi>lo,(2*r0-lo-hi)/np.maximum(hi-lo,1e-4),0).astype(np.float32);add("매집(종가위치×거래량) 20일",roll((clv*vv).astype(np.float32),20,"sum")/np.maximum(roll(vv.astype(np.float32),20,"sum"),1))
add("60일 박스폭",roll(lp,60,"max")-roll(lp,60,"min"));add("120일 박스폭",roll(lp,120,"max")-roll(lp,120,"min"));add("거래대금 5/60",roll(vv.astype(np.float32),5,"mean")/np.maximum(roll(vv.astype(np.float32),60,"mean"),1));add("거래대금 20/120",roll(vv.astype(np.float32),20,"mean")/np.maximum(roll(vv.astype(np.float32),120,"mean"),1));add("60일 회전율",roll((vv/np.maximum(mc,1)).astype(np.float32),60,"sum"))
P_=np.exp(lp);m5,m20,m60,m120=[roll(P_.astype(np.float32),n,"mean") for n in(5,20,60,120)];add("정배열",((m5>m20)&(m20>m60)&(m60>m120)).astype(np.float32));add("볼린저 폭",roll(P_.astype(np.float32),20,"std")/m20);add("볼린저 위치",(P_-m20)/np.maximum(roll(P_.astype(np.float32),20,"std"),1e-9))
up=D(np.clip(r0,0,None)).ewm(alpha=1/14).mean().values;dn=D(np.clip(-r0,0,None)).ewm(alpha=1/14).mean().values;add("RSI",up/np.maximum(up+dn,1e-9));E_=lambda n:D(P_).ewm(span=n).mean().values;mc_=E_(12)-E_(26);add("MACD",(mc_-D(mc_).ewm(span=9).mean().values)/P_);del up,dn,mc_,clv;gc.collect()
big=(hi>=.2);ls_=np.full(big.shape,250,np.float32);c_=np.full(big.shape[1],250.)
for i in range(T):c_=np.where(big[i],0,np.minimum(c_+1,250));ls_[i]=c_
add("마지막 +20% 이후 일수",ls_)
x=pd.concat([pd.read_parquet(p) for p in sorted(glob.glob("../../store/disc/*.parquet"))]);x["r"]=x.report.str.replace(" ","");x=x[~x.r.str.contains("정정")];code={str(c):j for j,c in enumerate(Z["c"][K])};da=np.array(d)
for n,pat in(("전환사채·BW","전환사채|신주인수권부사채"),("유상증자","유상증자"),("최대주주변경·양수도","최대주주변경|주식양수도"),("조회공시·투자유의","조회공시|투자유의")):
    q=x[x.r.str.contains(pat)&x.stock.isin(code)];M_=np.zeros(ret.shape,np.float32);i=np.searchsorted(da,q.date.astype(str).values);k=q.stock.map(code).values;o=i<T;np.add.at(M_,(i[o],k[o]),1);cs=np.cumsum(M_,0);add(n+" 60일",cs-sh(cs.astype(np.float32),60).clip(0) if 1 else 0);print(n,int(o.sum()),end=" ")
X=np.column_stack(cols).astype(np.float32);del cols;gc.collect()
# 목표: 다음날 시가 대비 N일 안 최고가
al_=g("al");O1=np.vstack([np.exp(lp[:-1])*(1+np.nan_to_num(gap[1:])),np.full((1,len(K)),np.nan)]);HI=np.vstack([np.ones((1,len(K))),np.exp(lp[:-1])])*(1+np.nan_to_num(hi))
def fmax(n):
    r=np.full(ret.shape,-9.,np.float64)
    for h in range(1,n+1):r[:T-h]=np.maximum(r[:T-h],HI[h:])
    return r/O1-1
f20,f40=fmax(20),fmax(40);A=(take(f20)>=.5);B=(take(f40)>=1.0);r20=np.full(ret.shape,np.nan);r20[:T-20]=np.where(al_[20:],np.exp(lp[20:])/O1[:T-20]-1,-1);R20=take(r20);r1=take(np.vstack([np.nan_to_num(gap[1:]),np.zeros((1,len(K)))]))
yr=DT.year.values[ii];print("\n행",len(ii),"| 20일 안 +50%% 폭등 %.2f%% | 40일 안 +100%% 폭등 %.2f%%"%(A.mean()*100,B.mean()*100),"종목 수",len(np.unique(kk[B])),"/",len(K),flush=True)
print("\n[흔적 하나씩] 상위10%에 들면 40일 안 2배 폭등 확률이 평소의 몇 배, 그리고 20일 뒤 평균수익(전체 평균 대비 %p)");L=[];base=B.mean();rb=np.nanmean(R20)
for j,n in enumerate(names):
    v=X[:,j];ok=np.isfinite(v);u=np.unique(v[ok][:200000])
    for s,w in(("높음",1),("낮음",-1)):
        t=np.quantile(v[ok]*w,.9);m=ok&(v*w>=t)&((v*w>np.median(v[ok]*w)) )
        if m.sum()<2000 or m.mean()>.35:continue
        L.append((n+" "+s,B[m].mean()/base,B[m].mean()*100,(np.nanmean(R20[m])-rb)*100,np.nanmedian(R20[m])*100))
L=pd.DataFrame(L,columns="흔적 배수 폭등확률 평균차 중앙20일".split()).sort_values("배수",ascending=False);print(L.head(22).round(2).to_string(index=False))
first={y:np.flatnonzero(DT.year==y)[0] for y in range(2018,2027)};pr=dict(num_leaves=63,learning_rate=.05,min_data_in_leaf=400,feature_fraction=.6,bagging_fraction=.6,bagging_freq=1,lambda_l2=5,num_threads=2,verbose=-1,max_bin=127,objective="binary");pp=np.full(len(ii),np.nan,np.float32);imp=0
for y in range(2018,2027):
    a=np.flatnonzero(ii<first[y]-42);a=np.sort(rs.choice(a,min(len(a),1000000),replace=False));b=np.flatnonzero(yr==y);m=lgb.train(pr,lgb.Dataset(X[a],B[a].astype(int)),150);pp[b]=m.predict(X[b]);imp=imp+m.feature_importance("gain");print(y,end=" ",flush=True)
print("\n중요",[(names[j],round(imp[j]/imp.sum()*100)) for j in np.argsort(-imp)[:12]])
out=pd.DataFrame(dict(i=ii,k=kk,p=pp,A=A,B=B,r20=R20,f40=take(f40),uni=take(uni)>0,yr=yr));out=out[out.yr>=2018];out.to_pickle("sr.pkl")
for nm,W in(("전체",out),("위험공시 제외",out[out.uni])):
    rk=W.groupby("i").p.rank(ascending=False,method="first");print("\n%s: 아무거나 40일내 2배 %.2f%%, 20일 평균 %+.2f 중앙 %+.2f"%(nm,W.B.mean()*100,W.r20.mean()*100,W.r20.median()*100))
    for n in(1,5,10,30):z=W[rk<=n];print("  예측 상위 %2d개: 40일내 2배 %.1f%% (%.0f배), 20일내 +50%% %.1f%%, 20일뒤 평균 %+.2f 중앙 %+.2f, 승률 %.0f%%, -20%%↓ %.0f%% | 18~21 %+.2f 22~26 %+.2f"%(n,z.B.mean()*100,z.B.mean()/W.B.mean(),z.A.mean()*100,z.r20.mean()*100,z.r20.median()*100,(z.r20>0).mean()*100,(z.r20<=-.2).mean()*100,z.r20[z.yr<=2021].mean()*100,z.r20[z.yr>2021].mean()*100))
# 폭등 뒤
pk=take(np.where(True,np.exp(lp)/np.exp(sh(lp,20))-1,0));f60=np.full(ret.shape,np.nan);f60[:T-60]=np.where(al_[60:],np.exp(lp[60:])/O1[:T-60]-1,-1);q=take(f60);m=pk>=1;print("\n이미 20일 새 2배 오른 종목을 샀다면 60일 뒤 평균 %+.1f%% 중앙 %+.1f%%, 승률 %.0f%% (%d건)"%(np.nanmean(q[m])*100,np.nanmedian(q[m])*100,(q[m]>0).mean()*100,m.sum()))
