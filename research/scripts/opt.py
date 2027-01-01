import warnings;warnings.filterwarnings("ignore")
from fs import *
import numba as nb,itertools,time

def pools(s_,top):
    S.CAP_LO,S.SMALL_Q=0.,.2;rk=RKK;ma_=np.zeros(P.shape,bool);p={i:[col[c] for c in v[s_][:top]] for (i,q),v in rk.items() if q==1};ks=sorted(p)
    for a,b in zip(ks,ks[1:]+[T+1]):ma_[a-1:b-1,p[a]]=True
    return ma_&good
RKK=A.rank_days(m,F,[3,2,6],M,True);print("최대순위",max(len(v[3]) for v in RKK.values()));m=F=None;gc.collect()
PO_={(s_,t):pools(s_,t) for s_ in(3,2,6) for t in(10,20,30)}
keep=np.flatnonzero(np.any([x.any(0) for x in PO_.values()],axis=0));z=lambda a:np.ascontiguousarray(a[:,keep]);PO_={k:z(v) for k,v in PO_.items()}
Gp,In,Al,Tr,Ls=z(gap),z(intra),z(al),z(tr),z(ls[:T]>0);p_=z(P);UTZ={k:(lambda q:z((q==1)&(prev(q)!=1)))(ut(k)) for k in(1,2,3,4,5,6,8,10)};UTL={k:z(ut(k)==1) for k in(3,5)}
gone=np.array([[not Al[i:i+250,k].any() for k in range(len(keep))] for i in range(0)],bool)
last=np.array([np.flatnonzero(Al[:,k])[-1] if Al[:,k].any() else -1 for k in range(len(keep))])
Q={n:z(rs(n)) for n in(2,3,5,14)};MA={n:z(D.rolling(n).mean().values) for n in(60,120,200)};MA[0]=np.full(p_.shape,-1.)
OR=[-z(V)]+[np.random.default_rng(s).random(p_.shape) for s in range(5)]
TX=np.array([S.sell_tax(x) for x in d]);Y21=next(i for i,x in enumerate(d) if x>="2021")
del Hi,Lw,P,ret,V,D,SG,ma,sd,h20,h60,r5,vr,gap,intra,al,tr;gc.collect()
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
if __name__=="__main__":
    b=PO_[3,20]&(Q[2]<10)&(p_>MA[120]);print("기준 확인",np.round(ev(b)[0],1),"순서 무작위",np.round([x[0] for x in ev(b)],1));t0=time.time()
    SI={f"RSI{a}<{t}":(Q[a]<t) for a,ts in((2,(3,5,10,15,20,30)),(3,(10,20,30)),(5,(20,30)),(14,(35,45))) for t in ts};SI["신호없음"]=np.ones(p_.shape,bool)
    R=[]
    for (s_,t),pm in PO_.items():
        for (a,q),mm in itertools.product(SI.items(),(0,60,120,200)):
            sg=pm&q&(p_>MA[mm])
            for tp,mx,n in itertools.product((.15,.2,.25,.3,.4),(60,90,120,180,250),(10,20)):
                r=np.mean(ev(sg,n,tp,mx,ords=4),axis=0);R.append([s_,t,a,mm,tp,mx,n,*r])
        for k,u in UTZ.items():
            for tp,mx,n in itertools.product((.15,.2,.25,.3,.4),(60,90,120,180,250),(10,20)):r=np.mean(ev(pm&u,n,tp,mx,ords=4),axis=0);R.append([s_,t,f"UT{k}",0,tp,mx,n,*r])
        print(s_,t,len(R),round(time.time()-t0),flush=True)
    pd.DataFrame(R,columns="점수 순위 신호 MA 익절 보유 종목 연 낙폭 전 후 후낙폭 승률 건당 건수".split()).to_pickle("opt.pkl")
