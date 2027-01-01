from etf3 import *
for s in("SPY","QQQ","SMH","NVDA","MU","TLT","GLD","EWY"):
    try:z=rd(s);print(s,z.index[0],z.index[-1],len(z),end=" | ")
    except Exception as e:print(s,"없음",end=" | ")
print()
def usr(s):
    z=rd(s).c.pct_change();z.index=z.index.normalize();v=z.values;i=np.searchsorted(z.index.values,ix.values,side="left")-1;prev=np.r_[ix.values[0],ix.values[:-1]]
    # 한국 직전 거래일(포함) 이후 새로 마감한 미국 거래일만 합산(휴장 중복 방지)
    cl=rd(s).c;cl.index=cl.index.normalize();cv=cl.values;j=np.searchsorted(cl.index.values,prev,side="left")-1
    return np.where((i>=0)&(j>=0)&(i>j),cv[np.clip(i,0,None)]/cv[np.clip(j,0,None)]-1,0.)
US={s:usr(s) for s in("SPY","QQQ","SMH")}
X={}
for c,n in N.items():
    x=D[c];X[n]=dict(on=(x.o.shift(-1)/x.c-1).reindex(ix).fillna(0).values,dy=(x.c/x.o-1).reindex(ix).fillna(0).values,g=(x.o/x.c.shift()-1).reindex(ix).fillna(0).values,cost=.0003+2*(5/x.c).reindex(ix).fillna(0).values,bh=x.c.pct_change().reindex(ix).fillna(0).values)
yv=ix.year.values
def show(nm,e,m):
    r=e[a&m];q=st(e);rs=np.sort(e[a]);cut=e.copy();cut[a&(e>=rs[-10])]=0
    print("%-34s 연 %5.1f/%4.0f 전%5.1f 후%5.1f | 연%3.0f회 건당 %+.2f%% 승률 %.0f t%.1f | 최고10일 빼면 %5.1f"%(nm,*q,len(r)/yr,r.mean()*100,(r>0).mean()*100,r.mean()/r.std()*len(r)**.5,st(cut)[0]))
if __name__=="__main__":
    print("== 미국 하락 다음 날 시가 매수→종가 매도: 문턱·지수별 (1틱씩)")
    for n in("KODEX200","레버리지","코스닥150","코스닥150레버","반도체","200IT","은행","증권","2차전지"):
        for s in("SPY","QQQ","SMH"):
            for t in((.003,.005,.01,.02) if s=="SPY" else (.005,.01,.02) if s=="QQQ" else (.01,.02,.03)):
                m=(US[s]<-t)&(X[n]["dy"]!=0);show(f"{n} {s}<-{t*100:.1f}%",np.where(m,X[n]["dy"]-X[n]["cost"],0),m)
    print("== 반대: 미국 상승 다음 날")
    for n in("KODEX200","레버리지","반도체","코스닥150레버","인버스"):
        m=(US["SPY"]>.005)&(X[n]["dy"]!=0);show(f"{n} SPY>0.5%",np.where(m,X[n]["dy"]-X[n]["cost"],0),m)
    print("== 연도별(반도체·레버리지, SPY<-0.5%)")
    for n in("KODEX200","레버리지","반도체","코스닥150레버"):
        e=np.where((US["SPY"]<-.005)&(X[n]["dy"]!=0),X[n]["dy"]-X[n]["cost"],0);print(n," ".join("%d:%+.0f"%(y,(np.prod(1+e[(yv==y)])-1)*100) for y in range(2015,2027)))
