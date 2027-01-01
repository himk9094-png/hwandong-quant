from turtle_ import *
D={s:pd.read_pickle(f"etf/{s}_4h.pkl") for s in("BTC","ETH")};F=.001
def ind(x):
    c=x.c;return dict(hh=x.h.shift(1).rolling(120).max().values,ll=x.l.shift(1).rolling(60).min().values,lo=x.l.shift(1).rolling(120).min().values,vr=(x.v/x.v.shift(1).rolling(30).mean()).values,ma=c.rolling(1200,min_periods=600).mean().values)
def sim(entry,exit_,add=None,wt=.5,maxadd=0,stop=None,start="2018-01-01"):
    """종가 신호 → 다음 봉 시가. 코인별 자산 절반씩. 물타기는 나눠 산 만큼"""
    X=[]; T=[]
    for s,x in D.items():
        I=ind(x);o,h,l,c=x.o.values,x.h.values,x.l.values,x.c.values;i0=x.index.searchsorted(pd.Timestamp(start));cash=1.;q=0;eq=[];p=None
        part=1/(1+maxadd)
        for i in range(i0,len(x)):
            j=i-1
            if q:
                g=c[j]/p["avg"]-1;p["pk"]=max(p["pk"],c[j])
                if exit_(I,c,j,g,p) or (stop and g<=-stop):v=q*o[i]*(1-F);T.append(v/p["cost"]-1);cash+=v;q=0
                elif maxadd and p["n"]<=maxadd and g<=-.05*p["n"]:
                    a=min(p["unit"],cash);q+=a*(1-F)/o[i];cash-=a;p["cost"]+=a;p["avg"]=p["cost"]/q;p["n"]+=1
            elif entry(I,c,j):
                a=cash*part;q=a*(1-F)/o[i];cash-=a;p=dict(avg=a/q,cost=a,unit=a,n=1,pk=c[j])
            eq.append(cash+q*c[i])
        X.append(pd.Series(eq,x.index[i0:]))
    e=pd.concat(X,axis=1).ffill().bfill();e=e.mean(axis=1);T=np.array(T);f=lambda y:(y.iloc[-1]/y.iloc[0])**(365.25/(y.index[-1]-y.index[0]).days)*100-100
    w=T[T>0];z=T[T<=0];return "연%6.1f 낙폭%4.0f [~20 %6.1f 21~24 %6.1f 25~ %6.1f] 승률%3.0f 평균이익%+.1f%% 평균손실%+.1f%% 최악%.0f%% 건/년%3.0f"%(f(e),(e/e.cummax()-1).min()*100,f(e[:"2020"]),f(e["2020-12-31":"2024"]),f(e["2024-12-31":]),(T>0).mean()*100,w.mean()*100,z.mean()*100 if len(z) else 0,T.min()*100,len(T)/9)
brk=lambda I,c,j:c[j]>I["hh"][j]
tr=lambda I,c,j,g,p:c[j]<I["ll"][j]
print("cis식: 20일 신고가 매수, 청산만 바꿈")
for n,e,k in(("추세 꺾일 때까지(10일 신저가)",tr,{}),("고점대비 -10%",lambda I,c,j,g,p:c[j]<p["pk"]*.9,{}),("고점대비 -20%",lambda I,c,j,g,p:c[j]<p["pk"]*.8,{}),("+5% 익절 추가",lambda I,c,j,g,p:g>=.05 or tr(I,c,j,g,p),{}),("+10% 익절 추가",lambda I,c,j,g,p:g>=.10 or tr(I,c,j,g,p),{}),("+5% 익절, 손절 없이 버팀",lambda I,c,j,g,p:g>=.05,{}),("+5% 익절, 물타기 3번, 손절 없음",lambda I,c,j,g,p:g>=.05,dict(maxadd=3)),("추세이탈 + 손절 -5%",tr,dict(stop=.05)),("추세이탈 + 손절 -10%",tr,dict(stop=.10))):print("  %-28s"%n,sim(brk,e,**k))
print("  거래량 2배 동반 돌파        ",sim(lambda I,c,j:brk(I,c,j) and I["vr"][j]>=2,tr))
print("워뇨띠식: 박스 하단 매수, 상단 매도 (20일 박스)")
box=lambda z:(lambda I,c,j:I["hh"][j]>I["lo"][j]*1.05 and (c[j]-I["lo"][j])/(I["hh"][j]-I["lo"][j])<z)
top=lambda z:(lambda I,c,j,g,p:(c[j]-I["lo"][j])/(I["hh"][j]-I["lo"][j])>z)
for n,en,ex,k in(("하단15% 매수→상단85%, 손절 -10%",box(.15),top(.85),dict(stop=.1)),("같음, 손절 -20%",box(.15),top(.85),dict(stop=.2)),("같음, 손절 없음",box(.15),top(.85),{}),("+5% 익절, 손절 -10%",box(.15),lambda I,c,j,g,p:g>=.05,dict(stop=.1)),("+5% 익절, 손절 -20%",box(.15),lambda I,c,j,g,p:g>=.05,dict(stop=.2)),("+5% 익절, 물타기3, 손절 -20%",box(.15),lambda I,c,j,g,p:g>=.05,dict(maxadd=3,stop=.2)),("거래량 3배 터진 하단, 손절 -10%",lambda I,c,j:box(.15)(I,c,j) and I["vr"][j]>=3,top(.85),dict(stop=.1)),("200일선 위 하단만, 손절 -10%",lambda I,c,j:box(.15)(I,c,j) and c[j]>I["ma"][j],top(.85),dict(stop=.1))):print("  %-28s"%n,sim(en,ex,**k))
h=pd.concat([D[s].c["2018":]/D[s].c["2018":].iloc[0] for s in D],axis=1).mean(axis=1);print("보유 연%.1f 낙폭%.0f"%((h.iloc[-1])**(365.25/(h.index[-1]-h.index[0]).days)*100-100,(h/h.cummax()-1).min()*100))
