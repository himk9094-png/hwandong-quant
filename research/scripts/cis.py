from dt import *
def mx(n,b=0):return pd.DataFrame(P).shift(b).rolling(n).max().values
def mn(n):return pd.DataFrame(P).shift(1).rolling(n).min().values
h20,h60,h250,l10,l20=mx(20,1),mx(60,1),mx(250,1),mn(10),mn(20);mc=m["mcap"].values.astype(float)
rk=pd.DataFrame(np.where(ok&clean&(v20>=3e9),mc,np.nan)).rank(axis=1,ascending=False).values
kr=pd.read_pickle("etf/069500.pkl").c.reindex(d).ffill();bull=(kr>kr.rolling(120).mean()).values
def go(nm,sig,ex,sl,n=10,rank=V,slip=.001,tp=None,start=i0,mkt=False):
    cash=1.;w={};eq=[];TR=[];pend=set();inv=[]
    for i in range(start,T):
        for k in w:
            if ok[i,k]:w[k][0]*=1+gap[i,k];w[k][1]*=1+gap[i,k]
            elif not al[i:i+250,k].any():w[k][0]=w[k][1]=0;
        for k in list(w):
            if w[k][0]==0:TR.append((-1,w[k][3]));w.pop(k);pend.discard(k)
        for k in list(pend):
            if ok[i,k] and gap[i,k]>-.29:
                a,g,_,t0=w.pop(k);f=S.COMM+slip+tax[i];cash+=a*(1-f);TR.append((g*(1-f)*(1-S.COMM-slip)-1,i-t0));pend.discard(k)
        if len(w)<n and (not mkt or bull[i-1]):
            c=[k for k in np.flatnonzero(sig[i-1]&ok[i]) if k not in w and gap[i,k]<.28];c.sort(key=lambda k:-rank[i-1,k]);E=cash+sum(x[0] for x in w.values())
            for k in c[:n-len(w)]:
                a=min(E/n,cash)
                if a<E*.02:break
                cash-=a;w[k]=[a*(1-S.COMM-slip),1.,1.,i]
        for k,x in w.items():
            if ok[i,k]:x[0]*=1+intra[i,k];x[1]*=1+intra[i,k];x[2]=max(x[2],x[1])
            if (sl and x[1]<=1-sl) or (tp and x[1]>=1+tp) or ls[i,k]>0 or (P[i,k]<ex[i,k] if isinstance(ex,np.ndarray) else x[1]<x[2]*(1-ex)):pend.add(k)
        t=cash+sum(x[0] for x in w.values());eq.append(t);inv.append(1-cash/t)
    s=stat(eq) if start==i0 else (0,)*6;t=np.array([a for a,_ in TR]);W=t[t>0];Z=t[t<=0]
    print("%-38s 연%6.1f 낙폭%5.0f [~20 %5.1f 21~24 %5.1f 25 %5.1f 26 %5.1f] 승률%3.0f 이익%+.0f%% 손실%+.1f%% 건/년%4.0f 투자%2.0f%%"%(nm,*s,(t>0).mean()*100,W.mean()*100,Z.mean()*100,len(t)/10.2,np.mean(inv)*100),flush=True)
C0=ok&clean
U={"시총 상위50":rk<=50,"시총 51~200":(rk>50)&(rk<=200),"거래대금 활발 전체":C0&(v20>=5e9),"소형주(하위20%)":C0&(pd.DataFrame(np.where(al,mc,np.nan)).rank(axis=1,pct=True).values<=.2)&(v20>=1e8)}
for u,q in U.items():
    print("==",u);sp=.005 if "소형" in u else .001;B0=C0&q
    go("20일신고가/10일신저가 손절-5%",B0&(P>h20),l10,.05,slip=sp);go("20일신고가/10일신저가 손절-10%",B0&(P>h20),l10,.10,slip=sp);go("20일신고가/10일신저가 손절없음",B0&(P>h20),l10,None,slip=sp)
    go("60일신고가/20일신저가 손절-5%",B0&(P>h60),l20,.05,slip=sp);go("250일신고가/20일신저가 손절-10%",B0&(P>h250),l20,.10,slip=sp);go("250일신고가/고점-20% 손절-10%",B0&(P>h250),.2,.10,slip=sp)
    go("20일신고가+대금3배 손절-5%",B0&(P>h20)&(vr>=3),l10,.05,slip=sp);go("20일신고가 손절-5% +코스피120일선위",B0&(P>h20),l10,.05,slip=sp,mkt=True);go("250일신고가/고점-20% +코스피120일선위",B0&(P>h250),.2,.10,slip=sp,mkt=True)
