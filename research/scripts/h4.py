from secbt import *
import pickle
Hd=pickle.load(open("kr60/d.pkl","rb"));tag={}
for s,a,b in PK:
    if a:tag[nm[a]]=("중상",a)
    if b:tag[nm[b]]=("중하",b)
def fr(x,h):
    if h=="1h":return x[["open","high","low","close"]].copy()
    k=x.index.normalize()+pd.to_timedelta(np.where(x.index.hour<13,9,13) if h=="4h" else 9,unit="h")
    return x.groupby(k).agg(open=("open","first"),high=("high","max"),low=("low","min"),close=("close","last"))
def adj(x,c):   # 거래소 수정수익률과 하루수익률이 3%p 넘게 다르면 그날 앞 가격을 보정
    dc=x.groupby(x.index.strftime("%Y%m%d")).close.last();r=dc.pct_change();k=ix[c];kr=pd.Series(ret[:,k],d).reindex(r.index);b=((1+kr)/(1+r));b=b[(b-1).abs()>.4].dropna();x=x.copy();n=0
    for q,f in b.items():
        x.loc[x.index.strftime("%Y%m%d")<q,["open","high","low","close"]]/=f;n+=1
    return x,n
def ut(x,key,per=20):
    h,l,c=x.high.values,x.low.values,x.close.values;p=np.zeros(len(c));ts=0.;pc=c[0];atr=None;tr=[];cur=0
    for i in range(1,len(c)):
        t=max(h[i]-l[i],abs(h[i]-pc),abs(l[i]-pc))
        if atr is None:
            tr.append(t)
            if len(tr)==per:atr=np.mean(tr)
        else:atr=(atr*(per-1)+t)/per
        if atr is not None:
            L_=key*atr;v=c[i]
            if v>ts and pc>ts:n=max(ts,v-L_)
            elif v<ts and pc<ts:n=min(ts,v+L_)
            else:n=v-L_ if v>ts else v+L_
            if pc<ts and v>n:cur=1
            elif pc>ts and v<n:cur=-1
            ts=n
        p[i]=cur;pc=c[i]
    return p
def sigs(x):
    c=x.close;m_=lambda n:c.rolling(n).mean();g=c.diff();u=g.clip(lower=0).ewm(alpha=1/14,adjust=False).mean();q=(-g.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean();r=100*u/(u+q);U=lambda n:(r>n)&(r.shift()<=n)
    gc=(m_(20)>m_(60))&(m_(20).shift()<=m_(60).shift());dc=m_(20)<m_(60)
    o={"보유":(None,None),"20/60골든":(gc,dc),"120선":(c>m_(120),c<m_(120)),"RSI30→70":(U(30),r>=70),"200선+RSI35→55":((c>m_(200))&(r<35),r>55),"RSI50↑+20>60":(U(50)&(m_(20)>m_(60)),dc)}
    for k in(3,5,7,11):z=ut(x,k);o[f"UT{k}"]=(z==1,z==-1)
    return {a:(None,None) if b is None else (np.asarray(b),np.asarray(e)) for a,(b,e) in o.items()}
def sim(x,b,s,st,cost=S.COMM+.001):
    o,c=x.open.values,x.close.values;i0_=x.index.searchsorted(st);e=1.;h=b is None;w=h;eq=[];n=0;pc=c[i0_-1]
    tx=[S.sell_tax(z) for z in x.index.strftime("%Y%m%d")]
    if h:e*=1-cost
    elif b[i0_-1]:w=True
    for i in range(i0_,len(c)):
        if h:e*=o[i]/pc
        if w!=h:
            if w:e*=1-cost;n+=1
            else:e*=1-cost-tx[i]
            h=w
        if h:e*=c[i]/o[i]
        if b is not None:
            if h and s[i]:w=False
            elif not h and b[i]:w=True
        eq.append(e);pc=c[i]
    return pd.Series(eq,x.index[i0_:]),n
def ss(e):
    y=(e.index[-1]-e.index[0]).days/365.25;return (e.iloc[-1]**(1/y)-1)*100,(e/e.cummax()-1).min()*100
if __name__=="__main__":
    ST=pd.Timestamp("2024-06-03");A={c:adj(x,c) if c in ix else (x,0) for c,x in Hd.items()};print("보정",{tag[c][1]:n for c,(x,n) in A.items() if n and c in tag})
    chk=[]
    for c in tag:
        k=ix[c];j=dt.searchsorted(ST);e,_=sim(fr(A[c][0],"1d"),None,None,ST);chk.append((tag[c][1],e.iloc[-1],np.prod(1+np.nan_to_num(ret[j:,k]))))
    q=pd.DataFrame(chk);print("KRX와 차이 큰 것",q[(q[1]/q[2]-1).abs()>.08].to_string())
    for h in("1d","4h","1h"):
        R={}
        for c in list(tag)+["069500"]:
            x=fr(A[c][0],h)
            for r,(b,s) in sigs(x).items():R[c,r]=sim(x,b,s,ST)
        for lab,ks in(("중상",[c for c in tag if tag[c][0]=="중상"]),("중하",[c for c in tag if tag[c][0]=="중하"]),("KODEX200",["069500"])):
            print("==",h,lab)
            for r in [r for (c,r) in R if c==ks[0]]:
                E=pd.concat([R[c,r][0] for c in ks],axis=1).ffill().fillna(1);z=[ss(E[a])[0] for a in E] if 0 else [ss(R[c,r][0]) for c in ks];Hh=[ss(R[c,"보유"][0])[0] for c in ks];a,b=ss(E.mean(axis=1));cc=np.array([v[0] for v in z])
                print("  %-14s 합산 연%6.1f 낙폭%4.0f | 중앙 연%6.1f 낙폭%4.0f 플러스%3.0f%% 보유이김%3.0f%% 매매%3.1f/년"%(r,a,b,np.median(cc),np.median([v[1] for v in z]),(cc>0).mean()*100,(cc>np.array(Hh)+1e-9).mean()*100,np.mean([R[c,r][1] for c in ks])/2.57))
        pickle.dump(R,open(f"kr60/R{h}.pkl","wb"))
