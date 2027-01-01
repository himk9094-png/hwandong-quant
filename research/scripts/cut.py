import numpy as np,pandas as pd,sys,itertools,warnings;warnings.filterwarnings("ignore")
from numba import njit
sys.path.insert(0,"../..")
from backtest import smallcap as S
for _ in range(1):
    Y=pd.read_pickle("pred3.pkl")
W=np.load("path.npz");gap,hi,lo,ret,tr,al,v20=[W[k] for k in("gap","hi","lo","ret","tr","al","v20")];gap,hi,lo,ret=[np.nan_to_num(a).astype(np.float64) for a in(gap,hi,lo,ret)]
Z=np.load("bk.npz",allow_pickle=True);d=[str(x) for x in Z["d"]];T=len(d);DT=pd.to_datetime(d);tax=np.array([S.sell_tax(x) for x in d]);i0=int(Y.i.min());i1=int(Y.i.max());yrs=(DT[i1]-DT[i0]).days/365.25;h0=next(i for i,x in enumerate(d) if x>="2022")
def cand(col,n,liq=1e9):
    z=Y[v20[Y.i,Y.k]>=liq];z=z[z.groupby("i")[col].rank(ascending=False,method="first")<=n].sort_values(["i",col],ascending=[True,False]);C=np.full((T,n),-1,np.int32)
    r=z.groupby("i").cumcount().values;C[z.i.values,r]=z.k.values;return C
@njit(cache=True)
def sim(C,gap,hi,lo,ret,tr,al,tax,i0,i1,slots,stop,trail,H,entry,slip,sslip,comm):
    # entry 0: 신호일 종가, 1: 다음 날 시가. 칸이 비면 그날 순위대로 채움
    cash=1.;K=np.full(slots,-1,np.int64);V=np.zeros(slots);L=np.zeros(slots);PK=np.zeros(slots);A=np.zeros(slots,np.int64);E0=np.zeros(slots);eq=np.ones(i1-i0+1);R=np.zeros((200000,3));nR=0
    for i in range(i0,i1+1):
        if entry==1 and i>i0:       # 오늘 시가에 어제 신호 매수
            tot=cash+V.sum()
            for c in C[i-1]:
                if c<0 or not tr[i,c] or gap[i,c]>.25:continue
                if (K==c).any():continue
                f=-1
                for s in range(slots):
                    if K[s]<0:f=s;break
                if f<0:break
                a=min(tot/slots,cash)
                if a<=1e-9:break
                cash-=a;K[f]=c;V[f]=a*(1-comm-slip);E0[f]=a;L[f]=1./(1+gap[i,c]);PK[f]=1.;A[f]=-1   # L: 전일 종가 수준(진입가=1)
        for s in range(slots):
            c=K[s]
            if c<0:continue
            if not al[i,c]:
                R[nR,0]=i;R[nR,1]=-1.;R[nR,2]=A[s];nR+=1;V[s]=0;K[s]=-1;continue
            fresh=A[s]==-1;l0=L[s];u=V[s]/l0 if not fresh else V[s];st=max(1-stop,PK[s]*(1-trail));O=l0*(1+gap[i,c]);lw=l0*(1+lo[i,c]);Cc=l0*(1+ret[i,c]);out=0.
            A[s]=1 if fresh else A[s]+1
            if tr[i,c]:
                if (not fresh) and O<=st:out=O*(1-slip)
                elif lw<=st:out=st*(1-sslip)
                elif A[s]>=H:out=Cc*(1-slip)
            if out>0:
                g=u*out*(1-comm-tax[i]);cash+=g;R[nR,0]=i;R[nR,1]=g/E0[s]-1;R[nR,2]=A[s];nR+=1;V[s]=0;K[s]=-1
            else:
                L[s]=Cc;V[s]=u*Cc;PK[s]=max(PK[s],l0*(1+hi[i,c]))
        if entry==0:
            tot=cash+V.sum()
            for c in C[i]:
                if c<0:continue
                if (K==c).any():continue
                f=-1
                for s in range(slots):
                    if K[s]<0:f=s;break
                if f<0:break
                a=min(tot/slots,cash)
                if a<=1e-9:break
                cash-=a;K[f]=c;V[f]=a*(1-comm-slip);E0[f]=a;L[f]=1.;PK[f]=1.;A[f]=0
        eq[i-i0]=cash+V.sum()
    return eq,R[:nR]
def st(eq,a=None,b=None):
    return (max(eq[-1],1e-9)**(1/yrs)-1)*100,(eq/np.maximum.accumulate(eq)-1).min()*100,(eq[h0-i0]**(1/((DT[h0]-DT[i0]).days/365.25))-1)*100,((eq[-1]/max(eq[h0-i0],1e-12))**(1/((DT[i1]-DT[h0]).days/365.25))-1)*100
if __name__=="__main__":
    print("기간",d[i0],d[i1]);cols=[c for c in Y if c.startswith("p_")];R=[]
    for col in cols:
        C=cand(col,30)
        for slots,stop,trail,H,en in itertools.product((10,),(.01,.02,.03,.05,.08),(9.,.05,.10,.20),(1,3,5,10,20,60),(0,1)):
            if H==1 and trail<9:continue
            tl=trail if trail<9 else 1.
            for slip,ss in((.001,.003),):
                eq,r=sim(C,gap,hi,lo,ret,tr,al,tax,i0,i1,slots,stop,tl,H,en,slip,ss,.00015);w=r[:,1];g=w[w>0];b=w[w<=0]
                R.append((col[2:],stop*100,trail*100 if trail<9 else np.nan,H,"종가" if en==0 else "다음시가",*st(eq),len(w)/yrs,w.mean()*100,(w>0).mean()*100,g.mean()*100 if len(g) else 0,b.mean()*100))
    R=pd.DataFrame(R,columns="예측 손절 추적 최대일 진입 연 낙폭 앞 뒤 연건수 건당순 승률 이긴평균 진평균".split());R.to_pickle("cut.pkl");pd.set_option("display.width",220);pd.set_option("display.unicode.east_asian_width",True)
    print("규칙",len(R),"| 플러스",(R.연>0).sum(),"앞뒤 모두 플러스",((R.앞>0)&(R.뒤>0)).sum(),"14%↑",(R.연>14).sum())
    print(R.groupby("예측").agg(개수=("연","size"),플러스=("연",lambda s:(s>0).sum()),중앙=("연","median"),최고=("연","max"),건당=("건당순","mean")).round(2).to_string())
    z=R[R.예측=="급등"];print("\n[급등 예측 그대로] 손절폭×최대보유 (추적 없음, 종가 진입) 연수익");print(z[z.추적.isna()&(z.진입=="종가")].pivot_table(index="손절",columns="최대일",values="연").round(0).to_string());print("건당순");print(z[z.추적.isna()&(z.진입=="종가")].pivot_table(index="손절",columns="최대일",values="건당순").round(2).to_string());print("승률");print(z[z.추적.isna()&(z.진입=="종가")].pivot_table(index="손절",columns="최대일",values="승률").round(0).to_string())
    print("\n급등 예측 최고 8");print(z.sort_values("연",ascending=False).head(8).round(2).to_string(index=False));print("\n전체 최고 12");print(R.sort_values("연",ascending=False).head(12).round(2).to_string(index=False));print("\n2021까지 상위 10");print(R.sort_values("앞",ascending=False).head(10).round(2).to_string(index=False))
