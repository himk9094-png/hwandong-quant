from liqb import *
hr,lr=Z["hr"].astype(float),Z["lr"].astype(float)
_r=pd.DataFrame((1+Gp)*(1+In)-1);VOL=np.clip(np.nan_to_num(_r.rolling(20).std().values,nan=.03),.005,.15);del _r
IH=(1+In)*hr-1       # 시가 대비 고가
@nb.njit(cache=True)
def sx(sig,o,Gp,In,IH,VOL,Al,Tr,Ls,last,TX,st,fee,n,tp,sl,act,trl,mx,atr,lim):
    # tp/sl/act/trl: atr=True면 진입 때 20일 변동성의 배수, 아니면 비율. lim=True면 익절을 장중 지정가로 체결
    T,K=sig.shape;w=np.zeros(K);g=np.ones(K);pk=np.ones(K);u=np.ones(K);age=np.zeros(K,np.int64);pend=np.zeros(K,np.bool_);H=[0 for _ in range(0)];cash=1.;eq=np.empty(T-st);nt=0;nw=0;sr=0.;ag=0.
    for i in range(st,T):
        N=[0 for _ in range(0)]
        for k in H:
            if Al[i,k]:w[k]*=1+Gp[i,k];g[k]*=1+Gp[i,k]
            elif last[k]<i:w[k]=0.;pend[k]=False;nt+=1;sr-=1;continue
            hit=lim and tp>0 and g[k]>=1+tp*u[k] and Tr[i,k]
            if (pend[k] or hit) and Tr[i,k] and Gp[i,k]>-.29:
                cash+=w[k]*(1-fee-TX[i]);r=g[k]*(1-fee-TX[i])/(1+fee)-1;nt+=1;nw+=r>0;sr+=r;ag+=age[k];w[k]=0.;pend[k]=False
            else:N.append(k)
        H=N
        if len(H)<n:
            tot=cash
            for k in H:tot+=w[k]
            c=[(0.,0) for _ in range(0)]
            for k in range(K):
                if sig[i-1,k] and w[k]==0. and Tr[i,k] and not Ls[i,k] and Gp[i,k]<.28:c.append((o[i-1,k],k))
            c.sort()
            for q in range(min(len(c),n-len(H))):
                k=c[q][1];a=min(tot/n,cash/(1+fee))
                if a<=tot*.02:break
                cash-=a*(1+fee);w[k]=a;g[k]=1.;pk[k]=1.;age[k]=0;u[k]=VOL[i-1,k] if atr else 1.;H.append(k)
        t=cash;N=[0 for _ in range(0)]
        for k in H:
            if Al[i,k]:
                if lim and tp>0 and Tr[i,k] and g[k]*(1+IH[i,k])>=(1+tp*u[k])*1.001:    # 지정가는 0.1% 넘게 지나가야 체결로 봄, 슬리피지 없음
                    f=S_COMM+TX[i];z=(1+tp*u[k])/g[k];cash+=w[k]*z*(1-f);t+=w[k]*z*(1-f);r=(1+tp*u[k])*(1-f)/(1+fee)-1;nt+=1;nw+=r>0;sr+=r;ag+=age[k];w[k]=0.;pend[k]=False;continue
                w[k]*=1+In[i,k];g[k]*=1+In[i,k]
            pk[k]=max(pk[k],g[k]);age[k]+=1
            if Ls[i,k] or (tp>0 and g[k]>=1+tp*u[k]) or (sl>0 and g[k]<=1-sl*u[k]) or (act>0 and pk[k]>=1+act*u[k] and g[k]<=pk[k]*(1-trl*u[k])) or age[k]>=mx:pend[k]=True
            t+=w[k];N.append(k)
        H=N;eq[i-st]=t
    return eq,nt,nw,sr,ag
S_COMM=S.COMM
RK=lambda p,x,a:p&(pd.DataFrame(np.where(p,x,np.nan)).rank(axis=1,pct=True,ascending=False).values<=a)
SLP={"소형":.005,"중형":.0025,"대형":.001}
EX={}
for tp in(.05,.10,.15,.20):
    for mx in(20,60,120):EX[f"+{tp:.0%} 최대{mx}일"]=(tp,0,0,0,mx,False,False)
for tp in(.05,.10,.15):EX[f"+{tp:.0%} 지정가 최대60일"]=(tp,0,0,0,60,False,True)
EX["+5%/-5% 20일"]=(.05,.05,0,0,20,False,False);EX["+10%/-10% 60일"]=(.10,.10,0,0,60,False,False)
for a in(2.,4.,6.):EX[f"변동성x{a:.0f} 익절 최대60일"]=(a,0,0,0,60,True,False)
EX["변동성x4 익절/x4 손절 60일"]=(4.,4.,0,0,60,True,False)
for a,t,mx in((.05,.03,60),(.05,.05,120),(.10,.05,120),(.10,.10,120),(.15,.10,250)):EX[f"+{a:.0%}부터 고점-{t:.0%} 최대{mx}일"]=(0,0,a,t,mx,False,False)
EX["변동성x4부터 고점-x2 최대120일"]=(0,0,4.,2.,120,True,False)
one_=np.ones(p_.shape,bool)
SI={"신호없음":one_,"눌림목":(Q[2]<10)&(p_>M120),"RSI2<20":Q[2]<20,"RSI14 30상향":X(Q[14],30),"볼린저상단":BBU,"신고가+대금2배":H60&(SURG>2),"골든5/20":GCR,"MACD":MAC,"UT3":UT3,"눌림반등":NB}
if __name__=="__main__":
    from liqb import met
    R=[]
    for b in("소형","중형","대형"):
        for ln,pm in (("전부",PO_[b]),("유동성 상위40%",RK(PO_[b],V20,.4)),("2개+ 겹침",CNT[b]>=2),("3개+ 겹침",CNT[b]>=3)):
            for a,q in SI.items():
                sg=pm&q
                for x,(tp,sl,act,trl,mx,at,li) in EX.items():
                    z=[]
                    for o in OR[:3]:e,nt,nw,sr,ag=sx(sg,o,Gp,In,IH,VOL,Al,Tr,Ls,last,TX,M[0],S.COMM+SLP[b],10,float(tp),float(sl),float(act),float(trl),mx,at,li);z.append([*met(e),nw/max(nt,1)*100,sr/max(nt,1)*100,nt/10.7,ag/max(nt,1)])
                    R.append([b,ln,a,x,*np.mean(z,axis=0)])
        print(b,len(R),flush=True)
    pd.DataFrame(R,columns="크기 후보 신호 매도 연 낙폭 전 후 후낙폭 승률 건당 건수 보유".split()).to_pickle("flex.pkl")
