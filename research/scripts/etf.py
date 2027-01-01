import pandas as pd,numpy as np
D={c:pd.read_pickle(f"etf/{c}.pkl") for c in "069500 229200 122630 233740 114800 133690 132030 148070 261240 091160 153130".split()}
for c in("069500","122630","261240","091160"):
    r=D[c].c.pct_change();print(c,[(a,round(b*100,1)) for a,b in r[r.abs().sort_values(ascending=False).index[:5]].items()])
N={"069500":"코스피200","229200":"코스닥150","122630":"코스피2배","233740":"코스닥2배","091160":"반도체"}
TAX={"122630","233740","133690","132030","148070","261240","114800"};ST="20161001";COST=.001
def st(e):
    f=lambda x:(x.iloc[-1]/x.iloc[0])**(365.25/(x.index[-1]-x.index[0]).days)*100-100
    e=e.copy();e.index=pd.to_datetime(e.index);return [f(e),(e/e.cummax()-1).min()*100,f(e[:"2020"]),f(e["2020-12-30":"2024"]),f(e["2024-12-30":])]
def bt(c,pos,cost=COST):   # pos: i일 종가 신호(0/1) → i+1 시가 체결
    d=D[c];o,cl=d.o.values,d.c.values;q=np.nan_to_num(pos).astype(int);i0=d.index.searchsorted(ST);sh=0.;cash=1.;eq=[];T=[];ent=0
    for i in range(i0,len(d)):
        w=q[i-1]
        if w and not sh:sh=cash*(1-cost)/o[i];ent=cash;cash=0.
        elif not w and sh:
            v=sh*o[i]*(1-cost)
            if c in TAX and v>ent:v-=(v-ent)*.154
            T.append(v/ent-1);cash=v;sh=0.
        eq.append(cash+sh*cl[i])
    return pd.Series(eq,d.index[i0:]),T,q[i0:].mean()
def hold(sig_in,sig_out):
    s=0;o=[]
    for a,b in zip(sig_in,sig_out):
        if s and b:s=0
        elif not s and a:s=1
        o.append(s)
    return np.array(o)
def rules(c):
    d=D[c];x=d.c;ma=lambda n:x.rolling(n).mean();R={"보유":np.ones(len(x))}
    base=D[{"122630":"069500","233740":"229200"}.get(c,c)].c.reindex(x.index).ffill();b=lambda n:base.rolling(n).mean()
    for n in(5,20,60,120,200):R[f"{n}일선 위"]=(base>b(n)).values
    for a,z in((20,10),(55,20)):R[f"{a}일 신고가/{z}일 신저가"]=hold((base>=base.shift(1).rolling(a).max()).values,(base<=base.shift(1).rolling(z).min()).values)
    g=base.diff();u=g.clip(lower=0).ewm(alpha=.5).mean();dn=(-g.clip(upper=0)).ewm(alpha=.5).mean();r=100*u/(u+dn)
    R["RSI2<10(200일선위)→5일선"]=hold(((r<10)&(base>b(200))).values,(base>b(5)).values);R["RSI2<10→5일선"]=hold((r<10).values,(base>b(5)).values)
    mid=b(20);sd=base.rolling(20).std();R["볼린저하단→중심선"]=hold((base<mid-2*sd).values,(base>mid).values)
    vol=base.pct_change().rolling(20).std()*252**.5;R["120일선위+변동성25%미만"]=((base>b(120))&(vol<.25)).values
    return R
def vb(c,k,ma=None,cost=COST):   # 변동성 돌파: 시가+k×전일폭 닿으면 매수, 다음날 시가 매도
    d=D[c];i0=d.index.searchsorted(ST);e=1.;eq=[];T=[];M=d.c.rolling(ma).mean().values if ma else None;o,h,cl=d.o.values,d.h.values,d.c.values;l=d.l.values;ret=1.;hold_=None
    for i in range(i0,len(d)):
        if hold_ is not None:
            v=e*o[i]/hold_*(1-cost)
            if c in TAX and v>e0:v-=(v-e0)*.154
            T.append(v/e0-1);e=v;hold_=None
        t=o[i]+k*(h[i-1]-l[i-1])
        if h[i]>=t and (M is None or cl[i-1]>M[i-1]):e0=e;e=e*(1-cost);hold_=t;eq.append(e*cl[i]/t)
        else:eq.append(e)
    return pd.Series(eq,d.index[i0:]),T,len(T)/len(eq)
def night(c,cost=COST):
    d=D[c];i0=d.index.searchsorted(ST);g=(d.o/d.c.shift(1)).values[i0:]*(1-cost)**2
    if c in TAX:g=np.where(g>1,1+(g-1)*.846,g)
    return pd.Series(np.cumprod(g),d.index[i0:]),list(g-1),1
def pr(nm,x):
    e,T,iv=x;T=np.array(T) if len(T) else np.array([np.nan]);print("  %-26s"%nm,"연%6.1f 낙폭%5.0f | ~20 %6.1f 21~24 %6.1f 25~ %6.1f"%tuple(st(e)),"| 승률%4.0f 건당%5.2f 건/년%5.1f 투자%3.0f%%"%((T>0).mean()*100,T.mean()*100,len(T)/10.2,iv*100))
if __name__=="__main__":
    for c in N:
        print(N[c])
        for nm,p in rules(c).items():pr(nm,bt(c,p))
        pr("변동성돌파 k.5",vb(c,.5));pr("변동성돌파 k.5+20일선",vb(c,.5,20));pr("밤만 보유",night(c));
    # 듀얼모멘텀: 매월/매주, 상위1·2
    U=["069500","229200","133690","132030","148070"];ix=D["069500"].index;ix=ix[ix.searchsorted("20151001"):]
    C=pd.DataFrame({c:D[c].c.reindex(ix).ffill() for c in U});O=pd.DataFrame({c:D[c].o.reindex(ix) for c in U}).fillna(C.shift(1))
    def dm(L,top,step,off=0):
        i0=ix.searchsorted(ST);cash=1.;w={};eq=[];ent={};tr=0
        key=[x[:6] for x in ix]
        for i in range(i0,len(ix)):
            fst=i-off>0 and (key[i-off]!=key[i-off-1] if step=="M" else pd.Timestamp(ix[i-off]).week!=pd.Timestamp(ix[i-off-1]).week)
            if fst or i==i0:
                mo=sum(C.iloc[i-1]/C.iloc[i-1-l]-1 for l in L)/len(L);pk=[c for c in mo.sort_values(ascending=False).index[:top] if mo[c]>0]
                for c in list(w):
                    if c not in pk:
                        v=w.pop(c)*O.at[ix[i],c]*(1-COST)
                        if c in TAX and v>ent[c]:v-=(v-ent[c])*.154
                        cash+=v;tr+=1
                tot=cash+sum(w[c]*O.at[ix[i],c] for c in w)
                for c in pk:
                    if c not in w:a=min(cash,tot/top);w[c]=a*(1-COST)/O.at[ix[i],c];ent[c]=a;cash-=a
            eq.append(cash+sum(w[c]*C.at[ix[i],c] for c in w))
        return st(pd.Series(eq,ix[i0:])),tr/10.2
    print("자산 갈아타기(코스피200·코스닥150·나스닥100·금·국고채10년)")
    for L in((20,),(60,),(120,),(20,60,120)):
        for top in(1,2):
            for step in"MW":
                z=[dm(L,top,step,o) for o in((0,5,10) if step=="M" else (0,2))];a=np.array([q[0] for q in z]);print("  ",L,"상위",top,step,"첫날 %.1f/%.0f 평균 연%.1f 낙폭%.0f ~20 %.1f 21~24 %.1f 25~ %.1f"%(*a[0,:2],*a.mean(0)),"건/년 %.0f"%z[0][1])
