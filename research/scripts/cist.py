exec(open("dus.py").read().split("for t in E:")[0])
def cis(x,a,b,sl,f=.0012,tr=None,ma=0,start="2016-10-01"):
    c=x.c;hh=c.shift(1).rolling(a).max().values;ll=c.shift(1).rolling(b).min().values;M=c.rolling(ma).mean().values if ma else None;o,c=x.o.values,c.values;i0=x.index.searchsorted(pd.Timestamp(start));e=1.;h=0;eq=[];T=[];n=0
    for i in range(i0,len(x)):
        j=i-1;e*=o[i]/c[j] if h else 1
        if h and ((sl and c[j]/en-1<=-sl) or (c[j]<pk*(1-tr) if tr else c[j]<ll[j])):e*=1-f;T.append(e/e0-1);h=0
        elif not h and c[j]>hh[j] and (M is None or c[j]>M[j]):e0=e;e*=1-f;h=1;en=pk=o[i]
        if h:e*=c[i]/o[i];pk=max(pk,c[i]);n+=1
        eq.append(e)
    return pd.Series(eq,x.index[i0:]),np.array(T),n/len(eq)
for t in("TQQQ","QQQ","SOXL"):
    x=ld(t);b=st(x.c["2016-10":]);y=lambda e:(e.iloc[-1]/e[:"2025"].iloc[-1]-1)*100;print(t,"보유 %.1f/%.0f 올해 %.0f"%(*b[:2],y(x.c)))
    for a,q,sl,tr,ma in((20,10,.05,None,0),(20,10,.10,None,0),(20,10,None,None,0),(55,20,.05,None,0),(55,20,.10,None,0),(20,10,.05,None,200),(20,0,.10,.20,0),(20,0,None,.25,0),(100,50,.10,None,0),(10,5,.05,None,0)):
        e,T,iv=cis(x,a,q or 5,sl,tr=tr,ma=ma);w,z=T[T>0],T[T<=0];e2=cis(x,a,q or 5,sl,tr=tr,ma=ma,start="2011-06-01")[0]
        print("  %d일신고가/%s 손절%s%s"%(a,f"고점-{tr:.0%}" if tr else f"{q}일신저가",sl,"+200일선" if ma else ""),"연%.1f 낙폭%.0f [%.1f %.1f %.1f]"%st(e),"올해%.0f"%y(e),"승률%.0f 이익%+.0f%% 손실%+.1f%% 건/년%.1f 투자%.0f%% | 2011~ %.1f/%.0f"%((T>0).mean()*100,w.mean()*100,z.mean()*100,len(T)/10.2,iv*100,*st(e2)[:2]))
