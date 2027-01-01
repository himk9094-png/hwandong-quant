import warnings;warnings.filterwarnings("ignore")
import numpy as np,pandas as pd,numba as nb,gc,sys
sys.path.insert(0,"../..")
from backtest import smallcap as S
Z=np.load("liq.npz",allow_pickle=True);d=[str(x) for x in Z["d"]];M=list(Z["M"]);T=len(d);ret=Z["ret"].astype(float);Gp,In,Al,Tr,Ls=Z["gap"].astype(float),Z["intra"].astype(float),Z["al"].astype(bool),Z["tr"].astype(bool),Z["ls"].astype(bool)
V=Z["val"];V20=Z["v20"];mc=Z["mcap"];p_=np.cumprod(1+ret,axis=0);D=pd.DataFrame(p_);prev=lambda a:np.vstack([a[:1],a[:-1]])
X=lambda a,b:(a>b)&~(prev(a)>prev(b)) if isinstance(b,np.ndarray) else (a>b)&(prev(a)<=b)
def rs(n):g=pd.DataFrame(ret);u=g.clip(lower=0).ewm(alpha=1/n,adjust=False).mean();q=(-g.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean();return (100*u/(u+q)).values.astype(np.float32)
Q={2:rs(2),14:rs(14)};ma={n:D.rolling(n).mean().values for n in(5,20,60,120)};up_=ma[20]+2*D.rolling(20).std().values
SURG=(V/pd.DataFrame(V).shift(1).rolling(20).mean().replace(0,np.nan).values).astype(np.float32);TO=np.where(mc>0,V20/np.where(mc>0,mc,1),np.nan).astype(np.float32)
H20=p_>D.shift(1).rolling(20).max().values;H60=p_>D.shift(1).rolling(60).max().values;BBU=X(p_,up_);GCR=X(ma[5],ma[20]);NB=(ma[20]>ma[60])&(ma[60]>ma[120])&X(p_,ma[20]);R20=D.pct_change(20).values.astype(np.float32)
a_=D.ewm(span=12,adjust=False).mean()-D.ewm(span=26,adjust=False).mean();MAC=X(a_.values,a_.ewm(span=9,adjust=False).mean().values)
def ut(key,per=20):
    Hi,Lw=p_*Z["hr"],p_*Z["lr"];pc=prev(p_);at=pd.DataFrame(np.maximum(Hi-Lw,np.maximum(abs(Hi-pc),abs(Lw-pc)))).ewm(alpha=1/per,adjust=False).mean().values;st=p_[0].copy();cur=np.zeros(p_.shape[1]);o=np.zeros(p_.shape,np.int8)
    for i in range(1,T):
        L_=key*at[i];v,p0=p_[i],p_[i-1];n=np.where((v>st)&(p0>st),np.maximum(st,v-L_),np.where((v<st)&(p0<st),np.minimum(st,v+L_),np.where(v>st,v-L_,v+L_)));cur=np.where((p0<st)&(v>n),1,np.where((p0>st)&(v<n),-1,cur));st=n;o[i]=cur
    return o
u_=ut(3);UT3=(u_==1)&(prev(u_)!=1);M120=ma[120].copy();del D,ma,up_,a_,ret,u_
last=np.array([np.flatnonzero(Al[:,k])[-1] if Al[:,k].any() else -1 for k in range(Al.shape[1])]);OR=[(-V).astype(float)]+[np.random.default_rng(s).random(p_.shape) for s in range(3)]
TX=np.array([S.sell_tax(x) for x in d]);Y21=next(i for i,x in enumerate(d) if x>="2021");CNT={k:Z["U_"+k] for k in("소형","중형","대형")};PO_={k:v>0 for k,v in CNT.items()};PO_["전체"]=PO_["소형"]|PO_["중형"]|PO_["대형"];gc.collect()
@nb.njit(cache=True)
def sim(sig,o,Gp,In,Al,Tr,Ls,last,TX,st,fee,n,tp,mx,win):
    T,K=sig.shape;w=np.zeros(K);g=np.ones(K);age=np.zeros(K,np.int64);pend=np.zeros(K,np.bool_);H=[0 for _ in range(0)];cash=1.;eq=np.empty(T-st);nt=0;nw=0;sr=0.
    for i in range(st,T):
        N=[0 for _ in range(0)]
        for k in H:
            if Al[i,k]:w[k]*=1+Gp[i,k];g[k]*=1+Gp[i,k]
            elif last[k]<i:w[k]=0.;pend[k]=False;nt+=1;sr-=1;continue
            if pend[k] and Tr[i,k] and Gp[i,k]>-.29:
                cash+=w[k]*(1-fee-TX[i]);r=g[k]*(1-fee-TX[i])/(1+fee)-1;nt+=1;nw+=r>0;sr+=r;w[k]=0.;pend[k]=False
            else:N.append(k)
        H=N
        if len(H)<n and win[i-1]:
            tot=cash
            for k in H:tot+=w[k]
            c=[(0.,0) for _ in range(0)]
            for k in range(K):
                if sig[i-1,k] and w[k]==0. and Tr[i,k] and not Ls[i,k] and Gp[i,k]<.28:c.append((o[i-1,k],k))
            c.sort()
            for q in range(min(len(c),n-len(H))):
                k=c[q][1];a=min(tot/n,cash/(1+fee))
                if a<=tot*.02:break
                cash-=a*(1+fee);w[k]=a;g[k]=1.;age[k]=0;H.append(k)
        t=cash
        for k in H:
            if Al[i,k]:w[k]*=1+In[i,k];g[k]*=1+In[i,k]
            age[k]+=1
            if Ls[i,k] or g[k]>=1+tp or age[k]>=mx:pend[k]=True
            t+=w[k]
        eq[i-st]=t
    return eq,nt,nw,sr
st=M[0];DT=pd.to_datetime(d);yy=lambda a,b:(DT[b]-DT[a]).days/365.25
def met(e):
    j=Y21-1-st;c=lambda a,b:(e[b]/e[a])**(1/yy(a+st,b+st))*100-100;dd=lambda x:(x/np.maximum.accumulate(x)-1).min()*100;L=len(e)-1
    return c(0,L),dd(e),c(0,j),c(j,L),dd(e[j:])
ALLW=np.ones(T,bool);WI=np.array([not "05"<=x[4:6]<="10" for x in d])
def ev(sig,n=10,tp=.2,mx=120,win=ALLW,slip=.005,ords=6):
    r=[]
    for o in OR[:ords]:
        e,nt,nw,sr=sim(sig,o,Gp,In,Al,Tr,Ls,last,TX,st,S.COMM+slip,n,tp,mx,win);r.append([*met(e),nw/max(nt,1)*100,sr/max(nt,1)*100,nt/10.7])
    return r
