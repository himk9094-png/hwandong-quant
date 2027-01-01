from dt import *
rnd=np.random.default_rng(0).random(V.shape)
print("== 뽑는 방법 바꾸기(하루 5종목 이하)")
D=B&(ret<=-.10)&(ret>-.29);Bp=ok&sh(B);G=Bp&(gap<-.10)&(gap>=-.28)
for n,r in(("거래대금 작은순",-V),("더 많이 빠진순",-ret),("무작위",rnd)):one("급락 종가매수→시가, "+n,D,r,nxt)
for n,r in(("거래대금 작은순",-sh(V)),("더 많이 빠진순",-gap),("무작위",rnd)):one("갭-10%↓ 시가매수→종가, "+n,G,r,intra)
for n,r in(("거래대금 작은순",-V),("무작위",rnd)):one("+5~20% 고가마감 종가→시가, "+n,B&(ret>=.05)&(ret<.2)&(pos>=.8)&(vr>=2),r,nxt)
# 며칠 보유: j일 종가 신호 → 다음 시가 매수. 종가 기준 익절/손절/기한 → 다음 시가 매도
def hold(nm,sig,rk,tp,sl,mx,n=10,slip=SL):
    cash=1.;w={};eq=[];TR=[];pend=set()
    for i in range(i0,T):
        for k in w:
            if ok[i,k]:w[k][0]*=1+gap[i,k];w[k][1]*=1+gap[i,k]
            elif not al[i:i+250,k].any():w[k][0]=0;w[k][1]=0
        for k in list(pend):
            if ok[i,k]:
                a,g,_=w.pop(k);f=S.COMM+slip+tax[i];cash+=a*(1-f);TR.append(g*(1-f)*(1-S.COMM-slip)-1);pend.discard(k)
        if len(w)<n:
            c=[k for k in np.flatnonzero(sig[i-1]&ok[i]) if k not in w and gap[i,k]<.28];c.sort(key=lambda k:-rk[i-1,k]);E=cash+sum(x[0] for x in w.values())
            for k in c[:n-len(w)]:
                a=min(E/n,cash)
                if a<E*.01:break
                cash-=a;w[k]=[a*(1-S.COMM-slip),1.,0]
        for k,x in w.items():
            if ok[i,k]:x[0]*=1+intra[i,k];x[1]*=1+intra[i,k]
            x[2]+=1
            if x[1]>=1+tp or x[1]<=1-sl or x[2]>=mx or ls[i,k]>0:pend.add(k)
        eq.append(cash+sum(x[0] for x in w.values()))
    s=stat(eq);t=np.array(TR);print("%-40s 연%6.1f 낙폭%5.0f [~20 %6.1f 21~24 %6.1f 25 %6.1f 26 %6.1f] 승률%3.0f 건당%+.2f%% 건/년%4.0f"%(nm,*s,(t>0).mean()*100,t.mean()*100,len(t)/10.2),flush=True)
m5,m20,m60=ma(5),ma(20),ma(60);surge=(ret>=.15)&(vr>=5)
def rec(x,a,b):
    z=np.zeros_like(x)
    for k in range(a,b+1):z|=sh(x,k)
    return z
v5=V/pd.DataFrame(V).rolling(5).max().values
print("== 급등 후 눌림목")
base=B&rec(surge,2,7)
for nm,s in(("5일선 아래·20일선 위, 거래량 감소",base&(P<m5)&(P>m20)&(v5<.4)),("20일선 근처(±3%)",base&(np.abs(P/m20-1)<.03)),("3일 연속 하락",base&(ret<0)&(sh(ret)<0)&(sh(ret,2)<0))):
    for tp,sl,mx in((.05,.05,5),(.10,.07,10),(.20,.10,20)):hold(f"{nm} +{tp:.0%}/-{sl:.0%}/{mx}일",s,V,tp,sl,mx)
print("== 상승추세 속 과매도(국내판)")
g=pd.DataFrame(ret).fillna(0);u=g.clip(lower=0).ewm(alpha=.5).mean();q=(-g.clip(upper=0)).ewm(alpha=.5).mean();rsi=(100*u/(u+q)).values;big60=pd.DataFrame(np.where(B,m["mcap"].values.astype(float),np.nan)).rank(axis=1,ascending=False).values
for lab,un in(("시총 상위100",big60<=100),("시총 101~400",(big60>100)&(big60<=400))):
    for tp,sl,mx in((.05,.99,5),(.05,.99,10)):hold(f"{lab} RSI2<10+120일선위 +5%/{mx}일",B&un&(rsi<10)&(P>ma(120)),-rsi,tp,sl,mx)
