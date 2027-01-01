import warnings;warnings.filterwarnings("ignore")
from patd import *
from sklearn.ensemble import HistGradientBoostingRegressor as G
Zm=np.load("liqm.npz",allow_pickle=True);BM={"소형":Zm["U_소형"],"대형":Zm["U_대형"],"중형":Zm["U_중형"]};FN={"소형":["슈퍼가치","파마LSV","F스코어","신마법","슈퍼퀄리티","짬뽕","저PBR","모멘텀"],"중형":["슈퍼가치","파마LSV","F스코어","신마법","슈퍼퀄리티","짬뽕","저PBR","모멘텀"],"대형":["모멘텀12","종합","마법공식","밸류","퀄리티","모멘텀"]}
O,H,L,C_=O_,H_,L_,p_;sh=lambda a,n=1:np.vstack([a[:n],a[:-n]]);r1=C_/sh(C_)-1;AL=PO_["전체"]
DD=det(O,H,L,C_,VV,AL,M[0]-1);PT={n:DD[i] for i,n in enumerate(NM)}
hi=lambda n:pd.DataFrame(H).shift(1).rolling(n).max().values;lo=lambda n:pd.DataFrame(L).shift(1).rolling(n).min().values
g=C_>O;PT["적삼병"]=g&sh(g)&sh(g,2)&(C_>sh(C_))&(sh(C_)>sh(C_,2))&(C_/sh(O,2)-1>.03)
PT["샛별형"]=(sh(C_,2)/sh(O,2)-1<-.02)&(abs(sh(C_)/sh(O)-1)<.01)&g&(C_>(sh(O,2)+sh(C_,2))/2)
PT["잉태형 돌파"]=(sh(H)<sh(H,2))&(sh(L)>sh(L,2))&(C_>sh(H,2))
PT["60일 전고점 돌파"]=(C_>hi(60))&(sh(C_)<=sh(hi(60)));PT["250일 신고가"]=(C_>hi(250))&(sh(C_)<=sh(hi(250)))
PT["거래량 장대양봉"]=(C_/O-1>.05)&(SURG>3)&((H-C_)<(H-L)*.25)
PT["갭상승 유지"]=(Gp>.02)&(L>sh(C_))&g&(SURG>1.5);PT["갭하락 메우기"]=(Gp<-.02)&(C_>sh(C_))
l20=lo(20);PT["V자 반등"]=(sh(C_,1)/sh(C_,6)-1<-.10)&(C_/pd.DataFrame(L).rolling(5).min().values-1>.06)&g
PT["하락쐐기 돌파"]=(pd.DataFrame(H).shift(1).rolling(10).max().values<pd.DataFrame(H).shift(11).rolling(10).max().values*.97)&(pd.DataFrame(L).shift(1).rolling(10).min().values<pd.DataFrame(L).shift(11).rolling(10).min().values)&((hi(10)/lo(10))<(sh(hi(10),10)/sh(lo(10),10))*.95)&(C_>pd.DataFrame(H).shift(1).rolling(5).max().values)
PT["전저점 지지"]=(L<=lo(60)*1.02)&(L>=lo(60)*.98)&g&(C_/L-1>.03)
D_=pd.DataFrame(C_);mk=np.nanmean(np.where(AL,r1,np.nan),axis=1);mk=np.nan_to_num(mk);I=pd.Series((1+mk).cumprod());n=T
F={}
for h in(1,5,20,60,120):x=np.full(C_.shape,np.nan,np.float32);x[:n-h-1]=O[1+h:]/O[1:n-h]-1;x[:-1][~Tr[1:]]=np.nan;x[np.abs(x)>5]=np.nan;F[h]=x
base=AL&~Ls;base[:M[0]-1]=False
if __name__=="__main__":
    # 1) 퀀트 종목 안에서 패턴 전체 평가. 비교 = 같은 날 같은 크기 후보 평균
    rows=[];bd=(I>I.rolling(60).mean()).values
    for b in("소형","대형"):
        Q_=PO_[b]&base;B={h:np.nanmean(np.where(Q_,F[h],np.nan),axis=1) for h in F}
        for nm,q in PT.items():
            i,k=np.nonzero(q&Q_);r=[b,nm,len(i)]
            for h in F:x=F[h][i,k];r+=[np.nanmean(x)*100,np.nanmean(x-B[h][i])*100]
            e=F[20][i,k]-B[20][i];e6=F[60][i,k]-B[60][i];a=i<Y21;r+=[np.nanmean(e[a])*100,np.nanmean(e[~a])*100,np.nanmean(e6[a])*100,np.nanmean(e6[~a])*100];rows.append(r)
        print(b,"후보 평균",{h:round(np.nanmean(F[h][Q_])*100,2) for h in F})
    c=["크기","패턴","건"]+[f"{h}일{s}" for h in F for s in("","초과")]+["20전","20후","60전","60후"];X=pd.DataFrame(rows,columns=c);pd.set_option("display.width",250);print(X.round(2).to_string(index=False))
    for b,q in X.groupby("크기"):print(b,"초과 플러스 패턴 수 /",len(q),{h:int((q[f"{h}일초과"]>0).sum()) for h in F},"20일 전후 모두+",int(((q["20전"]>0)&(q["20후"]>0)).sum()),"60일",int(((q["60전"]>0)&(q["60후"]>0)).sum()),"패턴평균 초과",{h:round(np.average(q[f"{h}일초과"],weights=q["건"]),2) for h in F})
    # 2) 전부 결합, 해마다 과거로만 학습
    i,k=np.nonzero(base);yr=np.array([int(x[:4]) for x in d]);f={}
    rec={nm:(q|sh(q)|sh(q,2)) for nm,q in PT.items()};pat=np.column_stack([q[i,k] for q in rec.values()]+[sum(q.astype(np.int8) for q in rec.values())[i,k]]).astype(np.float32)
    qf=[PO_[b][i,k] for b in BM]
    for b in BM:
        for j in range(len(FN[b])):qf.append((BM[b][i,k]>>j)&1)
    qf+=[CNT[b][i,k] for b in BM];qf+=[np.log(np.maximum(mc[i,k],1))];qf=np.column_stack(qf).astype(np.float32)
    ta=np.column_stack([Q[2][i,k],Q[14][i,k]]+[(C_/D_.rolling(w).mean().values-1)[i,k] for w in(5,20,60,120)]+[(C_/sh(C_,w)-1)[i,k] for w in(5,20,60,120,250)]+[VOL[i,k],np.log(np.maximum(V20[i,k],1)),np.nan_to_num(TO[i,k]),SURG[i,k],(C_/hi(250))[i,k],(C_/lo(60))[i,k]]).astype(np.float32)
    ms=np.column_stack([(I/I.rolling(w).mean()-1).values[i] for w in(20,60,120)]+[I.pct_change(w).values[i] for w in(1,5,20,60)]+[pd.Series(mk).rolling(20).std().values[i],np.array([int(x[4:6]) for x in d])[i]]).astype(np.float32)
    S_={"퀀트만":[qf],"패턴만":[pat],"퀀트+패턴":[qf,pat],"퀀트+지표·거래량":[qf,ta],"퀀트+지표+시장":[qf,ta,ms],"전부(퀀트+패턴+지표+시장)":[qf,pat,ta,ms]}
    EXX={20:(0,0,0,0,20),60:(0,0,0,0,60)};res=[]
    def port(P_,th,h,slot=10):
        z=[]
        o=-P_;sg=np.isfinite(P_)&(P_>=th[:,None])
        fee=np.where(True,.004,0)
        for a in (EXX[h],(0,0,.15,.10,250)):
            e,nt,nw,sr,ag=sx(sg,np.nan_to_num(o,nan=9e9),Gp,In,IH,VOL,Al,Tr,Ls,last,TX,next(q for q in range(n) if yr[q]>=2019),S.COMM+.004,slot,*[float(v) for v in a[:4]],a[4],False,False);st0=next(q for q in range(n) if yr[q]>=2019);j=Y21-1-st0;N=(DT_[-1]-DT_[st0]).days/365.25;N2=(DT_[-1]-DT_[Y21]).days/365.25;z+=[(e[-1]**(1/N)-1)*100,(e/np.maximum.accumulate(e)-1).min()*100,((e[-1]/e[j])**(1/N2)-1)*100,nw/max(nt,1)*100]
        return z
    DT_=pd.to_datetime(d)
    for h in(20,60):
        y=F[h][i,k];ok=np.isfinite(y);day=pd.Series(y).groupby(i).transform("mean").values;yc=np.clip(y,-.5,1.)
        for nm,fs in S_.items():
            A_=np.column_stack(fs);P_=np.full(C_.shape,np.nan)
            for Y in range(2019,2027):
                s0=np.flatnonzero(yr==Y)[0];tr=ok&(i<s0-h-2)&(i%3==0);te=yr[i]==Y;mod=G(max_depth=4,max_iter=120,learning_rate=.05,min_samples_leaf=500,l2_regularization=1.).fit(A_[tr],yc[tr]);P_[i[te],k[te]]=mod.predict(A_[te])
            v=P_[i,k];t=np.isfinite(v)&ok;R_=pd.DataFrame({"i":i[t],"p":v[t],"y":y[t]});ic=R_.groupby("i")[["p","y"]].corr(method="spearman").iloc[0::2,1];R_["q"]=R_.groupby("i").p.rank(pct=True);top=R_[R_.q>.9].groupby("i").y.mean();al_=R_.groupby("i").y.mean()
            th=np.full(n,np.inf);
            for q in range(n):
                w=P_[q][np.isfinite(P_[q])]
                if len(w)>20:th[q]=np.quantile(w,.95)
            res.append([h,nm,ic.mean(),top.mean()*100,al_.mean()*100,(top-al_).mean()*100,*port(P_,th,h)]);print(h,nm,np.round(res[-1][2:],2),flush=True)
    Rr=pd.DataFrame(res,columns="예측일 재료 순위상관 상위10% 후보평균 초과 고정연 고정낙폭 고정21~ 고정승률 추적연 추적낙폭 추적21~ 추적승률".split());print(Rr.round(2).to_string(index=False));Rr.to_pickle("allin.pkl")
