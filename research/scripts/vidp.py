import warnings;warnings.filterwarnings("ignore")
s=open("trade.py").read();exec(s[:s.index("M=S.reb_days")]);import inspect
V=(m["val"]/P_).values if "P_" in globals() else None
P=(1+m["ret"].fillna(0)).cumprod().values;V=np.nan_to_num(m["val"].values)/P;av=pd.DataFrame(V).shift(1).rolling(20,min_periods=15).mean().values;vr=np.where(av>0,V/np.maximum(av,1e-9),0);rt=m["ret"].fillna(0).values;sig=(vr>=3)&(np.abs(rt)<=.03)&np.asarray(m["tradable"])
best=pd.DataFrame(np.where(sig,vr,0)).rolling(20,1).max().values;cnt=pd.DataFrame(sig.astype(float)).rolling(20,1).sum().values
T=len(d);al=m["alive"].values;ls=np.asarray(m["listing_state"])[:T]>0;g=np.asarray(m["guard"])[:T]>0;st=np.asarray(m["static_ok"]);fl=np.asarray(m["flags"]);v20=np.nan_to_num(m["val20"].values);uni=al&~ls&~g&~fl.astype(bool)&(v20>=1e8)&(st if st.ndim==2 else st[None,:]);M=[i for i in S.reb_days(d,"M") if d[i]>="20161001"]
codes=np.array(m["codes"]);rs=np.random.default_rng(0);C=S.COMM;SL=S.SLIP;gap=m["gap"].fillna(0).values;it=m["intra"].fillna(0).values;tr=np.asarray(m["tradable"])
def sim(pick,slip):
    # 매월 첫 거래일 시가 교체, 동일 비중(차액만 매매), 앱과 같은 비용 구조
    cash=1.;w={};eq=[]
    for i in range(M[0],T):
        for k in list(w):
            if al[i,k]:w[k]*=1+gap[i,k]
            elif not al[i:i+250,k].any():w.pop(k)
        if i in Ms:
            t=pick(i-1);tx=S.sell_tax(d[i]);tot=cash+sum(w.values());n=len(t)
            for k in list(w):
                if tr[i,k]:
                    tg=tot/n if k in t else 0
                    if w[k]>tg:q=w[k]-tg;cash+=q*(1-C-slip-tx);w[k]=tg
                    if w[k]<=1e-12:w.pop(k)
            need=[(k,tot/n-w.get(k,0)) for k in t if tr[i,k] and tot/n>w.get(k,0)];ns=sum(q for _,q in need);sc=min(1,cash/(ns*(1+C+slip))) if ns>0 else 0
            for k,q in need:w[k]=w.get(k,0)+q*sc;cash-=q*sc*(1+C+slip)
        for k in w:
            if al[i,k]:w[k]*=1+it[i,k]
        eq.append(cash+sum(w.values()))
    e=np.array(eq);dt_=pd.to_datetime(d[M[0]:]);y=(dt_[-1]-dt_[0]).days/365.25;h=np.flatnonzero(dt_>="2021")[0];f=lambda v,y:(max(v,1e-9)**(1/y)-1)*100
    return "연 %5.1f 낙폭 %4.0f (~20 %5.1f, 21~ %5.1f)"%(f(e[-1],y),(e/np.maximum.accumulate(e)-1).min()*100,f(e[h],(dt_[h]-dt_[0]).days/365.25),f(e[-1]/e[h],(dt_[-1]-dt_[h]).days/365.25))
Ms=set(M)
def P1(n,flt=None):
    def p(j):
        k=np.flatnonzero(uni[j]&(best[j]>=3)&(flt[j] if flt is not None else True));return list(k[np.argsort(-best[j,k])[:n]])
    return p
def All(j):return list(np.flatnonzero(uni[j]&(best[j]>=3)))
def Un(j):return list(np.flatnonzero(uni[j]))
def No(j):return list(np.flatnonzero(uni[j]&(best[j]<3)))
print("기간",d[M[0]],d[-1],"| 매월 첫 거래일 교체, 직전 한 달 안에 신호가 있던 종목")
for n in(10,20,50):print("거래량 배수 높은 순 %d개"%n,"| 밀림0.5%%(앱):"%(),sim(P1(n),SL),"| 0.1%:",sim(P1(n),.001))
ni=F["ni"];ni=np.asarray(ni);kp=np.asarray(m["kospi"]).astype(bool);kp=kp if kp.ndim==2 else np.repeat(kp[None],T,0)
print("흑자만 20개",sim(P1(20,ni>0),SL),"| 코스피만 20개",sim(P1(20,kp),SL),"| 한달 2번↑ 20개",sim(P1(20,cnt>=2),SL))
print("신호 종목 전부",sim(All,SL),"| 0.1%",sim(All,.001));print("신호 없던 종목 전부",sim(No,SL),"| 0.1%",sim(No,.001));print("전 종목",sim(Un,SL),"| 0.1%",sim(Un,.001))
k2=pd.read_pickle("etf/069500.pkl");k2.index=pd.to_datetime(k2.index);b=k2.c.reindex(pd.to_datetime(d[M[0]:])).ffill().values;b=b/b[0];y=(pd.Timestamp(d[-1])-pd.Timestamp(d[M[0]])).days/365.25;print("KODEX200 연 %.1f 낙폭 %.0f"%((b[-1]**(1/y)-1)*100,(b/np.maximum.accumulate(b)-1).min()*100))
