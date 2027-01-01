s=open("kfilt.py").read();exec(s[:s.index('if __name__=="__main__":')])
import numba as nb
TX=np.array([S.sell_tax(x) for x in d]);last=np.array([np.flatnonzero(Al[:,k])[-1] if Al[:,k].any() else -1 for k in range(Al.shape[1])])
@nb.njit(cache=True)
def sim(tg,cond,Gp,In,Al,Tr,Ls,last,TX,st,fee,n,tp,dead):
    # tg[i,j]: i일이 교체일이면 명단(-1 채움), 아니면 첫 칸 -2. cond[i-1]이 참이면 i일 시가 매수. dead: 이 일수 안에 신호가 없으면 그냥 삼(0=안 삼)
    T,K=Gp.shape;w=np.zeros(K);g=np.ones(K);pend=np.zeros(K,np.bool_);want=np.zeros(K,np.bool_);cash=1.;eq=np.empty(T-st);cur=np.zeros(K,np.bool_);nt=0;nw=0;inv=0.;since=0
    for i in range(st,T):
        for k in range(K):
            if w[k]>0:
                if Al[i,k]:w[k]*=1+Gp[i,k];g[k]*=1+Gp[i,k]
                elif last[k]<i:w[k]=0.;nt+=1
        if tg[i,0]!=-2:
            cur[:]=False;since=0
            for j in range(tg.shape[1]):
                if tg[i,j]>=0:cur[tg[i,j]]=True
            for k in range(K):
                want[k]=cur[k] and w[k]==0
                if w[k]>0 and not cur[k]:pend[k]=True
        for k in range(K):
            if pend[k] and w[k]>0 and Tr[i,k]:
                cash+=w[k]*(1-fee-TX[i]);r=g[k]*(1-fee-TX[i])/(1+fee)-1;nt+=1;nw+=r>0;w[k]=0.;pend[k]=False
        tot=cash
        for k in range(K):tot+=w[k]
        for j in range(K):
            if want[j] and Tr[i,j] and not Ls[i,j] and (cond[i-1,j] or (dead>0 and since>=dead)):
                a=min(tot/n,cash/(1+fee))
                if a>tot*.01:cash-=a*(1+fee);w[j]=a;g[j]=1.;want[j]=False
        since+=1;t=cash
        for k in range(K):
            if w[k]>0:
                if Al[i,k]:w[k]*=1+In[i,k];g[k]*=1+In[i,k]
                if (tp>0 and g[k]>=1+tp) or Ls[i,k]:pend[k]=True
                t+=w[k]
        eq[i-st]=t;inv+=1-cash/t
    return eq,nt,nw,inv/(T-st)
DT=pd.to_datetime(d);Y21=next(i for i,x in enumerate(d) if x>="2021");rk_={i:{s_:[ci[c] for c in RK[i,1][s_]] for s_ in(0,12)} for i in days}
def ev(s_,n,tp,cond,dead=0,pick=None):
    o=[]
    for k0 in range(5):
        D_=[i+k0 for i in Mo if i+k0<T];tg=np.full((T,n),-2)
        for i in D_:
            q=rk_[i][s_]
            if pick is not None:q=[c for c in q if pick[i-1,c]]
            q=q[:n];tg[i]=-1;tg[i,:len(q)]=q
        st=D_[0];e,nt,nw,iv=sim(tg,cond,Gp,In,Al,Tr,Ls,last,TX,st,S.COMM+S.SLIP,n,tp,dead);y=lambda a,b:(DT[b]-DT[a]).days/365.25;j=Y21-1-st;o.append([(e[-1]**(1/y(st,T-1))-1)*100,(e/np.maximum.accumulate(e)-1).min()*100,((e[-1]/e[j])**(1/y(Y21-1,T-1))-1)*100,nw/max(nt,1)*100,iv*100])
    o=np.array(o);return np.r_[o[0,:3],o.mean(0)]
al1=np.ones(P.shape,bool);bull=lambda w:np.repeat((I>I.rolling(w).mean()).values[:,None],P.shape[1],1)
CD={"바로 사기(지금 방식)":al1,"RSI2<10":R2<10,"RSI2<20":R2<20,"RSI2<30":R2<30,"하루 -2%↓":ret<-.02,"5일선 아래":P<ma[5],"20일선 아래":P<ma[20],"5일 -5%↓":r(5)<-.05,"RSI14<40":R14<40,"RSI14<50":R14<50,"5/20 골든크로스":(ma[5]>ma[20])&~(sh(ma[5])>sh(ma[20])),"20일선 돌파":(P>ma[20])&~(sh(P)>sh(ma[20])),"60일 전고점 돌파":h60,"양봉+대금2배":(P>O)&(SG>2),"소형주 시장 60일선 위":bull(60),"소형주 시장 120일선 위":bull(120),"시장 5일선 아래":~bull(5),"시장60일선 위+RSI2<30":bull(60)&(R2<30)}
if __name__=="__main__":
    out=[];N={0:"초소형",12:"초소형+흑자"}
    for s_ in(0,12):
        for n,tp in((10,0.),(10,.20),(20,0.),(20,.20)):
            for nm,c in CD.items():
                for dd in ((0,) if nm.startswith("바로") else (0,5,10)):out.append(["기다리기",N[s_],n,tp,nm,dd,*ev(s_,n,tp,c,dd)])
            for nm,b in {"120일선 아래만":P<ma[120],"60일선 아래만":P<ma[60],"20일선 아래만":P<ma[20],"RSI14<50만":R14<50,"20일 상승폭 0~-15%":(r(20)<0)&(r(20)>-.15),"회전율 3%↓":TO<.03,"회전율 1%↓":TO<.01,"회전율 0.5%↓":TO<.005,"변동성 낮은 쪽":roll(ret,60,"std")<.03}.items():out.append(["고르기",N[s_],n,tp,nm,0,*ev(s_,n,tp,al1,0,b)])
    X=pd.DataFrame(out,columns="종류 전략 종목 익절 규칙 최대대기 첫연 첫낙 첫21 연 낙폭 21~ 승률 투자".split());X.to_pickle("kwait.pkl");pd.set_option("display.width",220)
    b=X[X["규칙"].str.startswith("바로")].set_index(["전략","종목","익절"]);print(b.drop(columns=["종류","규칙","최대대기"]).round(1).to_string());X=X.join(b[["연","낙폭","21~","첫연"]],on=["전략","종목","익절"],rsuffix="_b");X["d"]=X["연"]-X["연_b"];X["d21"]=X["21~"]-X["21~_b"];X["dm"]=X["낙폭"]-X["낙폭_b"];X["d첫"]=X["첫연"]-X["첫연_b"]
    print(X.groupby(["종류","규칙","최대대기"]).agg(연개선=("d","mean"),최소=("d","min"),좋아진수=("d",lambda v:(v>0).sum()),낙폭개선=("dm","mean"),개선21=("d21","mean"),첫날개선=("d첫","mean"),투자=("투자","mean")).sort_values("연개선",ascending=False).round(1).to_string())
    for s_,g in X.groupby("전략"):print(s_);print(g.nlargest(10,"연")[["종목","익절","규칙","최대대기","첫연","첫낙","첫21","연","낙폭","21~","투자"]].round(1).to_string(index=False))
