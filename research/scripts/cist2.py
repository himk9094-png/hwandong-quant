exec(open("cist.py").read().split('for t in("TQQQ"')[0])
for t in("TQQQ","SOXL","UPRO","QQQ"):
    x=ld(t);print(t,"보유 16~ %.1f/%.0f 2011~ %.1f/%.0f"%(*st(x.c["2016-10":])[:2],*st(x.c["2011-06":])[:2]))
    for a in(10,20,55,100):
        print("  ",a,"일",*["| -%d%% %.1f/%.0f (11~ %.1f/%.0f)"%(tr*100,*st(cis(x,a,5,None,tr=tr)[0])[:2],*st(cis(x,a,5,None,tr=tr,start="2011-06-01")[0])[:2]) for tr in(.15,.2,.25,.3,.35)])
x=ld("TQQQ");e,T,_=cis(x,20,5,None,tr=.25);print("거래",len(T),np.round(np.sort(T)*100));print((e.resample("YE").last().pct_change()*100).round(0).tolist(),"보유",(x.c["2016-10":].resample("YE").last().pct_change()*100).round(0).tolist())
for f in(.003,):print("비용0.3%%",st(cis(x,20,5,None,tr=.25,f=f)[0])[:2])
c=x.c;print(x.index[-1],c.iloc[-1],"20일고가",c.shift(1).rolling(20).max().iloc[-1])
