import warnings;warnings.filterwarnings("ignore")
s=open("trade.py").read();exec(s[:s.index("M=S.reb_days")])
import glob,gc
S.MKT="P";A.NS=[60];Mo=S.reb_days(d,"M");T=len(d);days=sorted({i+k for i in Mo for k in range(5) if i+k<T});RK=A.rank_days(m,F,[0,12],days,True)
cs=list(m["codes"]);keep=sorted({col[c] for v in RK.values() for s_ in(0,12) for c in v[s_]});kc=[cs[k] for k in keep];ci={c:j for j,c in enumerate(kc)};print("종목",len(kc))
z=lambda a:np.asarray(a,dtype=np.float64)[:,keep]
ret=np.nan_to_num(z(m["ret"]));V=np.nan_to_num(z(m["val"]));Gp=np.nan_to_num(z(m["gap"]));In=np.nan_to_num(z(m["intra"]));Al=np.asarray(m["alive"])[:,keep].astype(bool);Tr=np.asarray(m["tradable"])[:,keep].astype(bool);Ls=np.asarray(m["listing_state"])[:T][:,keep]>0;MC=np.nan_to_num(z(m["mcap"]))
sm=(m["mcap"].rank(axis=1,pct=True)<=.2).values&np.asarray(m["alive"]);mk=np.nan_to_num(np.nanmean(np.where(sm,np.clip(m["ret"].values,-.3,.3),np.nan),axis=1));I=pd.Series((1+mk).cumprod())
h=[]
for g in sorted(glob.glob(str(S.STORE)+"/krx/*.parquet")):
    K=pd.read_parquet(g,columns=["date","code","close","high","low"]);K=K[K.code.astype(str).isin(kc)].astype({"date":str,"code":str});K["h"]=K.high/K.close;K["l"]=K.low/K.close;h.append(K[["date","code","h","l"]])
K=pd.concat(h);pv=lambda c:K.pivot_table(index="date",columns="code",values=c,aggfunc="last").reindex(index=d,columns=kc).fillna(1).values
P=np.cumprod(1+ret,axis=0);sh=lambda a,n=1:np.vstack([a[:n],a[:-n]]);O=sh(P)*(1+Gp);H=np.maximum(P*pv("h"),np.maximum(O,P));L=np.minimum(P*pv("l"),np.minimum(O,P));del K,h;gc.collect()
D=pd.DataFrame(P);roll=lambda a,n,f:getattr(pd.DataFrame(a).rolling(n),f)().values;ma={n:roll(P,n,"mean") for n in(5,20,60,120)}
def rs(n):g=pd.DataFrame(ret);u=g.clip(lower=0).ewm(alpha=1/n,adjust=False).mean();q=(-g.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean();return (100*u/(u+q)).values
R2,R14=rs(2),rs(14);v20=roll(V,20,"mean");SG=V/np.maximum(sh(v20),1);TO=v20/np.maximum(MC,1);hi=lambda n:sh(roll(H,n,"max"))
big=(P/O-1>.05)&(SG>3)&((H-P)<(H-L)*.25);nh=P>hi(250);h60=P>hi(60);gu=(Gp>.02)&(L>sh(P))&(P>O)&(SG>1.5);up1=ret>.10
rec=lambda q,n:roll(q.astype(float),n,"max")>0;r=lambda n:P/sh(P,n)-1
BAD={"장대양봉(거래량3배) 10일내":rec(big,10),"신고가(250일) 10일내":rec(nh,10),"60일 전고점돌파 10일내":rec(h60,10),"급등신호 4종 5일내":rec(big|nh|gu|h60,5),"급등신호 4종 10일내":rec(big|nh|gu|h60,10),"급등신호 4종 20일내":rec(big|nh|gu|h60,20),"하루+10%↑ 10일내":rec(up1,10),"10일 +15%↑":r(10)>.15,"20일 +20%↑":r(20)>.20,"20일 +30%↑":r(20)>.30,"RSI14 70↑":R14>70,"거래대금 2배↑(5일평균)":roll(V,5,"mean")/np.maximum(v20,1)>2,"회전율 과열(하루 3%↑)":TO>.03,"회전율 과열(하루 1.5%↑)":TO>.015,"20일선 이탈":P<ma[20],"120일선 아래":P<ma[120],"20일 -15%↓":r(20)<-.15}
def sub(e,a):e=e[e.index>=a];return (e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100
def app(s_,n,tp,bad,k):
    D_=[i+k for i in Mo if i+k<T];t={}
    for i in D_:
        L_=RK[i,1][s_];t[i]=[c for c in L_ if bad is None or not bad[i-1,ci[c]]][:n]
    x=S.simulate(m,F,s_,"M",n,rebalance_days=D_,close_tp=tp,targets=t,red=True);return x["cagr"]*100,x["mdd"]*100,sub(x["curve"],"2021-01-01"),np.mean([len(v) for v in t.values()])
if __name__=="__main__":
    N={0:"초소형",12:"초소형+흑자"};out=[]
    for s_ in(0,12):
        for n,tp in((10,.0),(10,.20),(20,.0),(20,.20)):
            for nm,b in [("거름망 없음",None)]+list(BAD.items()):
                a=np.array([app(s_,n,tp,b,k) for k in range(5)]);out.append([N[s_],n,tp,nm,*a[0,:3],*a.mean(0)]);
            print(N[s_],n,tp,"완료",flush=True)
    X=pd.DataFrame(out,columns="전략 종목 익절 거름망 첫날연 첫날낙폭 첫날21 평균연 평균낙폭 평균21 채운수".split());X.to_pickle("kfilt.pkl")
