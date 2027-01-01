from coinmix import *
mo=ix.month.values;zz=np.zeros(len(ix));w1=np.isin(mo,[5,6,7,8,9,10])
def ex(t,m,no):
    q=m&~np.isin(yrs,no);n=q.sum()/245.5;return (np.prod(1+t[q])**(1/n)-1)*100
def ddw(t,m):
    e=np.cumprod(1+t[m]);p=np.maximum.accumulate(e);k=np.argmin(e/p);return str(ix[m][np.argmax(e[:k+1])].date()),str(ix[m][k].date())
def split(a,b,w):    # 달마다 비중 맞춤
    A,B=w,1-w;o=[];T0=1.;pm=mo[0]
    for x,y_,mm in zip(a,b,mo):
        if mm!=pm:T=A+B;A,B=T*w,T*(1-w);pm=mm
        A*=1+x;B*=1+y_;T=A+B;o.append(T/T0-1);T0=T
    return np.array(o)
cs=mixc(zz)[0];cost=np.zeros(len(ix))
if __name__=="__main__":
  pass
for s,fr in () and (("ETH","2018-01-01"),("SOL","2020-09-01"),("반반","2020-09-01"),("ETH","2020-09-01")):
    m=ix>=fr;m22=ix>="2022-01-01";print("\n==",s,fr)
    def P(n,t):print("  %-30s %5.1f/%4.0f | 2021 빼고 %5.1f | 2022~ %5.1f/%4.0f | 바닥 %s~%s"%(n,*st(t,m),ex(t,m,[2021]),*st(t,m22),*ddw(t,m)),"| 손실 해",[k for k,v in by(np.where(m,t,0)).items() if v<0])
    P("주식만(현금)",cs)
    for w in("롱만","롱숏"):
        u=.5*U["ETH|11|"+w]+.5*U["SOL|11|"+w] if s=="반반" else U[f"{s}|11|{w}"];h=U["ETH|보유"] if s!="SOL" else U["SOL|보유"]
        P(w+" UT만",u);P(w+" 노는 돈 전부",mixc(u)[0]);P(w+" 노는 돈 절반",mixc(u*.5)[0]);P(w+" 노는 돈 1/4",mixc(u*.25)[0])
        P(w+" 5~10월에만 전부",mixc(np.where(w1,u,0))[0]);P(w+" 5~10월에만 절반",mixc(np.where(w1,u*.5,0))[0])
        P(w+" 겨울 익절금만",mixc(np.where(w1,0,u))[0])
        for a in(.8,.7,.5):P(w+" 고정 주식%d:코인%d"%(a*100,100-a*100),split(cs,u,a))
    if s!="반반":P("노는 돈 그냥 보유",mixc(h)[0])
# 돈 옮기는 횟수
q=[np.diff(np.r_[0,b.reindex(ix).fillna(0).values]) for _,b in z];n=(ix[-1]-ix[0]).days/365.25
print("익절로 옮기는 날 1년에",[round((x<-.02).sum()/n) for x in q],"사는 날",[round((x>.02).sum()/n) for x in q])
c1=np.array(pd.DataFrame({"a":cs,"u":U["ETH|11|롱만"]},ix)["2018":].groupby(pd.Grouper(freq="ME")).apply(lambda d:(1+d).prod()-1).corr());print("월 상관",c1[0,1].round(2))
