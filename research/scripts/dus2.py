exec(open("dus.py").read().split("for t in E:")[0])
def g(t,f,rule):
    global F;F=f;x=ld(t);e,T=rule(x);e=e["2016-10":];s=st(e);h=e[:"2025"];return "%.1f/%.0f 26년%.0f"%(s[0],s[1],(e.iloc[-1]/h.iloc[-1]-1)*100)
def vb(k):
    def r(x):t=x.o+k*(x.h-x.l).shift(1);return day(x,(x.h>=t).values,(x.o.shift(-1)/t-1).values)
    return r
def ib(v,ma_=0,mx=99):
    def r(x):
        c=x.c;i=((x.c-x.l)/(x.h-x.l).replace(0,np.nan)).fillna(.5);s=i<v
        if ma_:s&=c>c.rolling(ma_).mean()
        return swing(x,s.values,(c>x.h.shift(1)).values,mx)
    return r
print("변동성돌파 비용별");[print(t,k,[(f,g(t,f,vb(k))) for f in(.0012,.002,.003)]) for t in("SOXL","TQQQ","SMH") for k in(.3,.5,.7,1.)]
print("IBS");[print(t,v,m_,[(f,g(t,f,ib(v,m_))) for f in(.0012,.002)]) for t in("SOXL","TQQQ","QQQ","SMH","XBI","UPRO") for v in(.1,.2,.3) for m_ in(0,200)]
for t in("SOXL","TQQQ","SMH","QQQ"):
    F=0;print(t,"보유 26년 %.0f"%((ld(t).c.iloc[-1]/ld(t).c[:"2025"].iloc[-1]-1)*100))
