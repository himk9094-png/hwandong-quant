src=open("cis.py").read();src=src[:src.index("C0=ok&clean")];exec(src)
import pickle
def rs(n):
    g=pd.DataFrame(np.nan_to_num(ret));u=g.clip(lower=0).ewm(alpha=1/n,adjust=False).mean();q=(-g.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean();return (100*u/(u+q)).values
R=rs(14);M={n:ma(n) for n in(5,20,60,120,200)};R1=sh(R)
up=lambda a,b:(a>b)&~(sh(a)>sh(b))
C0=ok&clean&np.isfinite(M[200])
OUT=[]
def go2(nm,sig,ex,sl=None,n=10,rank=V,slip=.001,tp=None,verbose=True):
    # ex: 종가 판정 매도 신호(bool) → 다음날 시가 매도
    cash=1.;w={};eq=[];TR=[];pend=set();inv=[]
    for i in range(i0,T):
        for k in w:
            if ok[i,k]:w[k][0]*=1+gap[i,k];w[k][1]*=1+gap[i,k]
            elif not al[i:i+250,k].any():w[k][0]=w[k][1]=0
        for k in list(w):
            if w[k][0]==0:TR.append((-1,0));w.pop(k);pend.discard(k)
        for k in list(pend):
            if ok[i,k] and gap[i,k]>-.29:
                a,g,_,t0=w.pop(k);f=S.COMM+slip+tax[i];cash+=a*(1-f);TR.append((g*(1-f)*(1-S.COMM-slip)-1,i-t0));pend.discard(k)
        if len(w)<n:
            c=[k for k in np.flatnonzero(sig[i-1]&ok[i]) if k not in w and gap[i,k]<.28];c.sort(key=lambda k:-rank[i-1,k]);E=cash+sum(x[0] for x in w.values())
            for k in c[:n-len(w)]:
                a=min(E/n,cash)
                if a<E*.02:break
                cash-=a;w[k]=[a*(1-S.COMM-slip),1.,1.,i]
        for k,x in w.items():
            if ok[i,k]:x[0]*=1+intra[i,k];x[1]*=1+intra[i,k]
            if (sl and x[1]<=1-sl) or (tp and x[1]>=1+tp) or ls[i,k]>0 or ex[i,k]:pend.add(k)
        t=cash+sum(x[0] for x in w.values());eq.append(t);inv.append(1-cash/t)
    s=stat(eq);t=np.array([a for a,_ in TR]);h=np.mean([b for _,b in TR])
    print("%-40s 연%6.1f 낙폭%5.0f [~20 %5.1f 21~24 %5.1f 25 %6.1f 26 %6.1f] 승률%3.0f 평균%+.1f%% 보유%3.0f일 건/년%4.0f 투자%2.0f%%"%(nm,*s,(t>0).mean()*100,t.mean()*100,h,len(t)/10.2,np.mean(inv)*100),flush=True);return s
no=np.zeros_like(ok)
GC=lambda a,b:(up(M[a],M[b]),M[a]<M[b])
RULES={
 "5/20 골든크로스→데드":GC(5,20),"20/60 골든크로스→데드":GC(20,60),"20/120 골든크로스→데드":GC(20,120),
 "RSI30 상향돌파→70":(up(R,30+0*R),R>=70),"RSI30 상향돌파→50":(up(R,30+0*R),R>=50),
 "120선위+RSI40 상향→70/60선이탈":((P>M[120])&up(R,40+0*R),(R>=70)|(P<M[60])),
 "120선위+RSI40 상향→70/120선이탈":((P>M[120])&up(R,40+0*R),(R>=70)|(P<M[120])),
 "200선위+RSI35이하→RSI55":((P>M[200])&(R<35),R>55),
 "20/60 골든+RSI50~70→데드":(GC(20,60)[0]&(R>50)&(R<70),M[20]<M[60]),
 "20/60 골든+RSI50~70→데드/RSI80":(GC(20,60)[0]&(R>50)&(R<70),(M[20]<M[60])|(R>80)),
 "정배열+RSI50 상향→60선이탈":((M[20]>M[60])&(M[60]>M[120])&up(R,50+0*R),P<M[60]),
 "정배열+RSI70 상향→RSI50이탈":((M[20]>M[60])&(M[60]>M[120])&up(R,70+0*R),R<50),
 "정배열+RSI70 상향→60선이탈":((M[20]>M[60])&(M[60]>M[120])&up(R,70+0*R),P<M[60]),
}
if __name__=="__main__":
    U={"시총상위50":rk<=50,"시총51~200":(rk>50)&(rk<=200),"거래대금50억+":v20>=5e9,"소형주(하위20%)":(pd.DataFrame(np.where(al,mc,np.nan)).rank(axis=1,pct=True).values<=.2)&(v20>=1e8)}
    k=pd.read_pickle("etf/069500.pkl").c.reindex(d).ffill().values[i0:];print("KODEX200 보유",stat(k))
    for u,q in U.items():
        x=np.where(sh(q&C0)&ok,ret,np.nan);e=np.nancumprod(1+np.nan_to_num(np.nanmean(x[i0:],axis=1)));print("==",u,"| 그냥 전부 보유(비용0)",np.round(stat(e),1))
        for nm,(a,b) in RULES.items():go2(nm,C0&q&a,b,slip=.005 if "소형" in u else .001)
