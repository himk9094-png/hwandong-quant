import pandas as pd,numpy as np,sys,warnings;warnings.filterwarnings("ignore")
def load(cs,start=None,fix=True):
    D={c:pd.read_pickle(f"etf/{c}.pkl") for c in cs}
    ix=sorted(set().union(*[x.index for x in D.values()]));P={}
    for k in"ohlc":P[k]=pd.DataFrame({c:D[c][k].reindex(ix) for c in cs})
    if "261240" in cs:
        for k in"ohlc":P[k].loc["20190314","261240"]=np.nan
    P["ix"]=pd.to_datetime(pd.Index(ix));return P
def prep(P,N1,N2):
    H,L,C=P["h"],P["l"],P["c"];pc=C.ffill().shift(1);tr=pd.concat([H-L,(H-pc).abs(),(L-pc).abs()]).groupby(level=0).max().reindex(H.index)
    f=lambda x:x.values
    return f(H.rolling(N1,min_periods=int(N1*.8)).max()),f(L.rolling(N2,min_periods=int(N2*.8)).min()),f(tr.ewm(alpha=1/20,min_periods=20).mean().ffill())
def turtle(P,N1,N2,start,risk=.01,cost=.001,sell=0.,taxed=(),units=4,mode="장중",mem=None,cap=.25,trend=None,maxpos=99):
    hh,ll,N=prep(P,N1,N2);O,H,L,C=[P[k].values for k in"ohlc"];cols=list(P["c"].columns);tx=np.array([c in taxed for c in cols])
    if np.ndim(sell)==0:sell=np.full(len(O),sell)
    i0=P["ix"].searchsorted(pd.Timestamp(start));cash=1.;pos={};eq=[];T=[];inv=[];CF=P["c"].ffill().values
    ma=P["c"].rolling(trend,min_periods=int(trend*.8)).mean().values if trend else None;E=1.
    def close(k,px,i):
        nonlocal cash
        q=pos.pop(k);v=q[0]*px*(1-cost-sell[i])
        if tx[k] and v>q[1]:v-=(v-q[1])*.154
        cash+=v;T.append((v/q[1]-1,i-q[4]))
    def buy(k,px,i):
        nonlocal cash
        n=N[i-1,k]
        if not n>0:return
        a=min(E*risk*px/n,E*cap,cash)
        if a<E*.005:return
        cash-=a;s=a*(1-cost)/px
        if k in pos:q=pos[k];q[0]+=s;q[1]+=a;q[2]=px;q[3]+=1;q[5]=max(q[5],px-2*n)
        else:pos[k]=[s,a,px,1,i,px-2*n]
    for i in range(max(i0,2),len(O)):
        up=np.flatnonzero(np.isfinite(O[i])&(O[i]>0))
        U=set(up.tolist())
        for k in list(pos):
            if k not in U:continue
            q=pos[k];lv=max(q[5],ll[i-1,k] if np.isfinite(ll[i-1,k]) else 0)
            if mode=="장중":
                if L[i,k]<=lv:close(k,min(O[i,k],lv),i);continue
                while q[3]<units and H[i,k]>=q[2]+.5*N[i-1,k]:
                    b=q[3];buy(k,max(O[i,k],q[2]+.5*N[i-1,k]),i)
                    if q[3]==b:break
            else:
                j=i-1;le=max(q[5],ll[j-1,k] if np.isfinite(ll[j-1,k]) else 0)
                if CF[j,k]<le:close(k,O[i,k],i);continue
                if q[3]<units and CF[j,k]>=q[2]+.5*N[j,k]:buy(k,O[i,k],i)
        if mode=="장중":cand=[(k,hh[i-1,k]) for k in up if k not in pos and H[i,k]>=hh[i-1,k]]
        else:cand=[(k,0) for k in up if k not in pos and C[i-1,k]>=hh[i-2,k]]
        cand.sort(key=lambda z:N[i-1,z[0]]/CF[i-1,z[0]])
        for k,lv in cand:
            if len(pos)>=maxpos or (mem is not None and not mem[i-1,k]) or (ma is not None and not CF[i-1,k]>ma[i-1,k]):continue
            buy(k,max(O[i,k],lv),i)
        E=cash+sum(q[0]*CF[i,k] for k,q in pos.items());eq.append(E);inv.append(1-cash/E)
    return pd.Series(eq,P["ix"][max(i0,2):]),T,np.mean(inv)
def show(nm,x,cuts=("2020-12-31","2024-12-31")):
    e,T,iv=x;f=lambda y:(y.iloc[-1]/y.iloc[0])**(365.25/max(1,(y.index[-1]-y.index[0]).days))*100-100 if len(y)>20 else np.nan
    r=np.array([t[0] for t in T]);yr=(e.index[-1]-e.index[0]).days/365.25;w=r[r>0];l=r[r<=0]
    print("%-42s 연%6.1f 낙폭%5.0f | %6.1f %6.1f %6.1f | 승률%3.0f 손익비%4.1f 건/년%5.0f 투자%3.0f%%"%(nm,f(e),(e/e.cummax()-1).min()*100,f(e[:cuts[0]]),f(e[cuts[0]:cuts[1]]),f(e[cuts[1]:]),(r>0).mean()*100,w.mean()/-l.mean() if len(w) and len(l) else 0,len(r)/yr,iv*100),flush=True)
