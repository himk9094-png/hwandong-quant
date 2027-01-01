import sys;sys.path.insert(0,"../..")
import numpy as np,pandas as pd
from backtest import smallcap as S,smallcap_app as A,listing_risk as L
S.SLIP=.005
m=S.load();d=m["dates"];col={c:k for k,c in enumerate(m["codes"])}
if "052670" in col and "20260209" in d:
    q=d.index("20260209");k=col["052670"]
    for x,v in(("ret",-.7997),("gap",-.7147)):
        if m[x].iat[q,k]>3:m[x].iat[q,k]=v
m["cumidx"]=(1+m["ret"]).cumprod();F=S.fundamentals(m);m["risk"]=S.risk_matrix(m)
m["listing_state"]=L.build(S.STORE,d,m["codes"],d[-1],traded=((m["val"]>0)&m["alive"]).to_numpy())
m["tradable"]=(m["intra"].notna()&m["gap"].notna()&(m["val"]>0)).to_numpy()
m["guard"],_=L.rank_guard(m,"20261228");A.band_cfg("S")
M=S.reb_days(d,"M");rk=A.rank_days(m,F,[6],M,True);R1={i:v[6] for (i,q),v in rk.items() if q==1}
# rank_days는 상위 일부만 주므로 풀 크기 확인
print("풀 크기",np.median([len(v) for v in R1.values()]))
P=(1+m["ret"].fillna(0)).cumprod();V=m["val"].fillna(0);ma=lambda n:P.rolling(n).mean()
r=P.pct_change();up=r.clip(lower=0).ewm(alpha=.5).mean();dn=(-r.clip(upper=0)).ewm(alpha=.5).mean();rsi=(100*up/(up+dn)).values
p=P.values;m5,m20,m60,m120=[ma(n).values for n in(5,20,60,120)];hi60=P.shift(1).rolling(60).max().values;vr=(V/V.shift(1).rolling(20).mean()).values
r5=P.pct_change(5).values;r120=P.pct_change(120).values;al=m["alive"].values;tr=m["tradable"];ls=m["listing_state"];gap=m["gap"].fillna(0).values;intra=m["intra"].fillna(0).values
sm=(m["mcap"].rank(axis=1,pct=True)<=.2).values&al;idx=pd.Series(np.nanmean(np.where(sm,np.clip(m["ret"].values,-.3,.3),np.nan),axis=1),d).fillna(0);I=(1+idx).cumprod()
bull={0:np.ones(len(d),bool),60:(I>I.rolling(60).mean()).values,120:(I>I.rolling(120).mean()).values}
FEE=S.COMM+S.SLIP
def run(entry,score,exit_,n=10,tp=None,sl=None,mx=None,bl=0,npool=30,slip=None):
    fee=S.COMM+(S.SLIP if slip is None else slip);cash=1.;w={};g={};age={};pend=set();cur=[];eq=[];T=[];inv=[];st=M[0];B=bull[bl]
    for i in range(st,len(d)):
        if i in R1:cur=[col[c] for c in R1[i][:npool]]
        for k in list(w):
            if al[i,k]:w[k]*=1+gap[i,k];g[k]*=1+gap[i,k]
            elif not al[i:i+250,k].any():T.append((i,-1.,age[k]));w.pop(k);g.pop(k);pend.discard(k)
        tax=S.sell_tax(d[i])
        for k in list(pend):
            if k in w and tr[i,k]:
                v=w.pop(k);cash+=v*(1-fee-tax);T.append((i,g.pop(k)*(1-fee-tax)/(1+fee)-1,age[k]));pend.discard(k)
        if B[i-1] and len(w)<n:
            c=[k for k in cur if k not in w and tr[i,k] and not ls[i,k] and entry(i-1,k)]
            c.sort(key=lambda k:score(i-1,k));tot=cash+sum(w.values())
            for k in c[:n-len(w)]:
                a=min(tot/n,cash/(1+fee))
                if a<=1e-6:break
                cash-=a*(1+fee);w[k]=a;g[k]=1.;age[k]=0
        for k in w:
            if al[i,k]:w[k]*=1+intra[i,k];g[k]*=1+intra[i,k]
            age[k]+=1
            if ls[i,k] or (tp and g[k]>=1+tp) or (sl and g[k]<=1-sl) or (mx and age[k]>=mx) or exit_(i,k) or not B[i]:pend.add(k)
        t=cash+sum(w.values());eq.append(t);inv.append(1-cash/t)
    e=pd.Series(eq,pd.to_datetime(d[st:]))
    f=lambda x:(x.iloc[-1]/x.iloc[0])**(365.25/(x.index[-1]-x.index[0]).days)*100-100
    t=np.array([x[1] for x in T]);h=np.mean([x[2] for x in T]) if T else 0
    return [f(e),(e/e.cummax()-1).min()*100,f(e[:"2020"]),f(e["2021":]),(t>0).mean()*100,t.mean()*100,len(t)/10.7,h,np.mean(inv)*100]
no=lambda i,k:False;yes=lambda i,k:True
rank={}
J=[]
for n in(5,10):
    J+=[(f"빈자리 즉시채움 +15% n{n}",yes,lambda i,k:0,no,dict(n=n,tp=.15)),
     (f"빈자리 즉시채움 +30% n{n}",yes,lambda i,k:0,no,dict(n=n,tp=.30)),
     (f"시장60일선 위만 +15% n{n}",yes,lambda i,k:0,no,dict(n=n,tp=.15,bl=60)),
     (f"시장120일선 위만 +15% n{n}",yes,lambda i,k:0,no,dict(n=n,tp=.15,bl=120)),
     (f"단기과매도 RSI2<10 5일선회복 n{n}",lambda i,k:rsi[i,k]<10 and p[i,k]>m120[i,k],lambda i,k:rsi[i,k],lambda i,k:p[i,k]>m5[i,k],dict(n=n,mx=10)),
     (f"급락 5일-10% → +10%/20일 n{n}",lambda i,k:r5[i,k]<-.10,lambda i,k:r5[i,k],no,dict(n=n,tp=.10,mx=20)),
     (f"급락 5일-10% → +20%/60일 n{n}",lambda i,k:r5[i,k]<-.10,lambda i,k:r5[i,k],no,dict(n=n,tp=.20,mx=60)),
     (f"60일신고가+거래대금2배, 20일선이탈 n{n}",lambda i,k:p[i,k]>=hi60[i,k] and vr[i,k]>2,lambda i,k:-vr[i,k],lambda i,k:p[i,k]<m20[i,k],dict(n=n)),
     (f"60일신고가+거래대금2배, 60일선이탈 n{n}",lambda i,k:p[i,k]>=hi60[i,k] and vr[i,k]>2,lambda i,k:-vr[i,k],lambda i,k:p[i,k]<m60[i,k],dict(n=n)),
     (f"강한종목(6개월수익) 60일선이탈 n{n}",lambda i,k:p[i,k]>m60[i,k],lambda i,k:-np.nan_to_num(r120[i,k]),lambda i,k:p[i,k]<m60[i,k]*.97,dict(n=n)),
     (f"추세 눌림목(60일선위,20일선아래)+20% n{n}",lambda i,k:p[i,k]>m60[i,k] and p[i,k]<m20[i,k],lambda i,k:0,lambda i,k:p[i,k]<m60[i,k]*.93,dict(n=n,tp=.20))]
print("%-40s"%"규칙","연 낙폭 ~20 21~ 승률 건당 건/년 보유일 투자%  | 슬리피지0.2% 연")
for nm,a,b,c,kw in J:
    z=run(a,b,c,**kw);y=run(a,b,c,slip=.002,**kw);print("%-40s"%nm," ".join("%6.1f"%x for x in z)," | %.1f"%y[0],flush=True)
