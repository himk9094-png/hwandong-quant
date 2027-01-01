s=open("trade.py").read();exec(s[:s.index("M=S.reb_days")])
import glob,pickle,gc
M=S.reb_days(d,"M");cs=m["codes"];T=len(d);NMS={6:"슈퍼퀄리티",3:"슈퍼가치",4:"신마법공식",2:"파마LSV",7:"짬뽕(가치+질+모멘텀)",24:"모멘텀",26:"모멘텀(12개월)",27:"종합",28:"마법공식",22:"밸류",23:"퀄리티"}
POOL={}
for band,lo,hi,sts in(("소형",0.,.2,[6,3,4,2,7,24]),("대형",.8,1.,[26,27,28,22,23])):
    S.CAP_LO,S.SMALL_Q=lo,hi;rk=A.rank_days(m,F,sts,M,True)
    for s_ in sts:POOL[band+" "+NMS[s_]]={i:[col[c] for c in v[s_][:20]] for (i,q),v in rk.items() if q==1}
A.band_cfg("S")
ret=m["ret"].fillna(0).values;gap=m["gap"].fillna(0).values;intra=m["intra"].fillna(0).values;al=m["alive"].values;tr=m["tradable"];ls=np.asarray(m["listing_state"]);V=m["val"].fillna(0).values
P=np.cumprod(1+ret,axis=0);D=pd.DataFrame(P)
K=pd.concat([pd.read_parquet(f,columns=["date","code","close","high","low"]) for f in sorted(glob.glob(str(S.STORE)+"/krx/*.parquet"))])
pv=lambda c:K.pivot_table(index="date",columns="code",values=c,aggfunc="last").reindex(index=d,columns=cs).astype(float).values
C=pv("close");Hi=P*np.nan_to_num(pv("high")/C,nan=1.);Lw=P*np.nan_to_num(pv("low")/C,nan=1.);del K,C;gc.collect()
prev=lambda a:np.vstack([a[:1],a[:-1]]);ma={n:D.rolling(n).mean().values for n in(5,20,60,120)};sd=D.rolling(20).std().values
def rs(n):g=pd.DataFrame(ret);u=g.clip(lower=0).ewm(alpha=1/n,adjust=False).mean();q=(-g.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean();return (100*u/(u+q)).values
r2,r14=rs(2),rs(14);vr=V/pd.DataFrame(V).shift(1).rolling(20).mean().values;h20=D.shift(1).rolling(20).max().values;h60=D.shift(1).rolling(60).max().values;r5=D.pct_change(5).values
e12,e26=[D.ewm(span=n,adjust=False).mean() for n in(12,26)];mc_=(e12-e26);ms=mc_.ewm(span=9,adjust=False).mean().values;mc_=mc_.values
def ut(key,per=20):
    pc=prev(P);TR=np.maximum(Hi-Lw,np.maximum(abs(Hi-pc),abs(Lw-pc)));at=pd.DataFrame(TR).ewm(alpha=1/per,adjust=False).mean().values;st=P[0].copy();cur=np.zeros(P.shape[1]);o=np.zeros(P.shape,np.int8)
    for i in range(1,T):
        L_=key*at[i];v,p0=P[i],P[i-1];n=np.where((v>st)&(p0>st),np.maximum(st,v-L_),np.where((v<st)&(p0<st),np.minimum(st,v+L_),np.where(v>st,v-L_,v+L_)))
        cur=np.where((p0<st)&(v>n),1,np.where((p0>st)&(v<n),-1,cur));st=n;o[i]=cur
    return o
lo_,up_=ma[20]-2*sd,ma[20]+2*sd;X=lambda a,b:(a>b)&~(prev(a)>prev(b)) if isinstance(b,np.ndarray) else (a>b)&(prev(a)<=b)
SG={"골든크로스 5/20":X(ma[5],ma[20]),"골든크로스 20/60":X(ma[20],ma[60]),"RSI14 30상향":X(r14,30),"RSI14 50상향":X(r14,50),"RSI2<10 눌림(120선위)":(r2<10)&(P>ma[120]),"볼린저하단 복귀":(P>lo_)&(prev(P)<=prev(lo_)),"볼린저상단 돌파":X(P,up_),"볼린저상단+대금2배":X(P,up_)&(vr>2),"20일신고가+대금2배":(P>h20)&(vr>2),"60일신고가+대금2배":(P>h60)&(vr>2),"5일 -10% 급락":r5<-.10,"MACD 상향":X(mc_,ms),"정배열+20선눌림반등":(ma[20]>ma[60])&(ma[60]>ma[120])&X(P,ma[20])}
for k in(3,5):z=ut(k);SG[f"UT{k} 매수전환"]=(z==1)&(prev(z)!=1)
mask={n:np.zeros(P.shape,bool) for n in POOL}
for n,p in POOL.items():
    ks=sorted(p)
    for a,b in zip(ks,ks[1:]+[T+1]):mask[n][a-1:b-1,p[a]]=True   # a-1일 종가 신호부터 유효
good=~(ls[:T]>0)&al
def run(sig,slip,n=5,tp=None,sl=None,mx=5):
    fee=S.COMM+slip;cash=1.;w={};g={};age={};pend=set();eq=[];TT=[];inv=[];st=M[0]
    for i in range(st,T):
        for k in list(w):
            if al[i,k]:w[k]*=1+gap[i,k];g[k]*=1+gap[i,k]
            elif not al[i:i+250,k].any():TT.append(-1.);w.pop(k);pend.discard(k)
        tx=S.sell_tax(d[i])
        for k in list(pend):
            if k in w and tr[i,k] and gap[i,k]>-.29:v=w.pop(k);cash+=v*(1-fee-tx);TT.append(g[k]*(1-fee-tx)/(1+fee)-1);pend.discard(k)
        if len(w)<n:
            c=[k for k in np.flatnonzero(sig[i-1]) if k not in w and tr[i,k] and not ls[i,k] and gap[i,k]<.28];tot=cash+sum(w.values());c.sort(key=lambda k:-V[i-1,k])
            for k in c[:n-len(w)]:
                a=min(tot/n,cash/(1+fee))
                if a<=1e-6:break
                cash-=a*(1+fee);w[k]=a;g[k]=1.;age[k]=0
        for k in w:
            if al[i,k]:w[k]*=1+intra[i,k];g[k]*=1+intra[i,k]
            age[k]+=1
            if ls[i,k] or (tp and g[k]>=1+tp) or (sl and g[k]<=1-sl) or age[k]>=mx:pend.add(k)
        t=cash+sum(w.values());eq.append(t);inv.append(1-cash/t)
    e=pd.Series(eq,pd.to_datetime(d[st:]));f=lambda x:(x.iloc[-1]/x.iloc[0])**(365.25/(x.index[-1]-x.index[0]).days)*100-100
    t=np.array(TT) if TT else np.zeros(1);return [f(e),(e/e.cummax()-1).min()*100,f(e[:"2020"]),f(e["2021":]),(e["2021":]/e["2021":].cummax()-1).min()*100,(t>0).mean()*100,t.mean()*100,len(TT)/10.7,np.mean(inv)*100]
if __name__=="__main__":
    PO=prev(P)*(1+gap);YR=np.array([x>="2021" for x in d]);rows=[]
    for h in(5,10):
        fw=np.full(P.shape,np.nan);fw[:T-h-1]=PO[1+h:]/PO[1:T-h]-1;fw[:-1][~tr[1:]]=np.nan
        print("== 신호 뒤 %d일 수익(비용 전), 같은 날 같은 풀 평균 대비"%h)
        for band in("소형","대형"):
            Z=np.zeros(P.shape,bool)
            for n in mask:
                if n.startswith(band):Z|=mask[n]
            Z&=good;Z[:M[0]]=0;base=np.nanmean(np.where(Z,fw,np.nan),axis=1);print(band,"풀 평균 %.2f%%"%(np.nanmean(fw[Z])*100))
            for a,q in SG.items():
                y=Z&q&np.isfinite(fw);i,k=np.nonzero(y);x=fw[y];ex=x-base[i];dd=pd.Series(ex).groupby(i).mean();print("  %-22s 건%6d 평균%+.2f%% 초과%+.2f%% (t%.1f) ~20 %+.2f 21~ %+.2f 승률%.0f"%(a,len(x),x.mean()*100,ex.mean()*100,dd.mean()/dd.std()*len(dd)**.5/(h**.5 if h>1 else 1),ex[~YR[i]].mean()*100,ex[YR[i]].mean()*100,(x>0).mean()*100))
    EX={"5일":dict(mx=5),"+10/-5/10일":dict(tp=.10,sl=.05,mx=10),"+10/20일":dict(tp=.10,mx=20)};R=[]
    SG2={"신호없음(풀 아무거나)":np.ones(P.shape,bool),**SG}
    for n in mask:
        for a,q in SG2.items():
            sg=mask[n]&good&q
            for x,kw in EX.items():R.append([n,a,x,*run(sg,.005 if n.startswith("소") else .001,**kw)])
    R=pd.DataFrame(R,columns="풀 신호 청산 연 낙폭 ~20 21~ 낙폭21 승률 건당 건/년 투자".split());R.to_pickle("fs.pkl");pd.set_option("display.width",220)
    print(R.sort_values("연",ascending=False).head(25).round(1).to_string());print("연 플러스 비율",(R["연"]>0).mean(),"14.1 초과",(R["연"]>14.1).sum(),len(R))
    for b in("소형","대형"):
        q=R[R["풀"].str.startswith(b)];print(b);print(q.pivot_table(index="신호",columns="청산",values="연",aggfunc="median").round(1).to_string());t=q.sort_values("~20",ascending=False).head(10);print("20년까지 상위10 →21~ 평균",t["21~"].mean().round(1));print(t.round(1).to_string())
