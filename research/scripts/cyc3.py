from cyc2 import *
import coinmix as M
from coinmix2 import split,cs
for s,a in(("ETH","2018"),("SOL","2020-09")):
    L,LS,S=[U[f"{s}|11|{n}"][a:] for n in("롱만","롱숏","숏만")];c=lambda h:L.where(~rest(L.index,h),S)-.001*pd.Series(np.abs(np.diff(np.r_[0,rest(L.index,h).astype(int)])),L.index)
    v=[st(c(h)) for h in range(-24,24)];x=[a_ for a_,_ in v];print(s,"오르는해 롱+쉬는해 숏: 1월 %.0f/%.0f, 48칸 중 %d등, 중앙 %.0f, 최악 %.0f"%(*v[24],1+sum(q>x[24] for q in x),np.median(x),min(x)),{h:"%.0f/%.0f"%v[h+24] for h in(-24,-12,-6,-3,-2,-1,0,1,2,3,6,12)})
ix=M.ix;R=(ix.year-2018)%4==0
u={n:M.day(json.load(open("cyc2.json"))[f"ETH|11|{n}"]) for n in("롱만","롱숏","숏만")}
A={"롱만 계속":u["롱만"],"롱만 3년만":np.where(R,0,u["롱만"]),"롱숏 계속":u["롱숏"],"오르는해 롱+쉬는해 숏":np.where(R,u["숏만"],u["롱만"])}
m=ix>="2018-01-01";m22=ix>="2022-01-01"
def ex(t,no):q=m&~np.isin(ix.year,no);return (np.prod(1+t[q])**(245.5/q.sum())-1)*100
def P(n,t):print("  %-34s %5.1f/%4.0f | 2021 빼고 %5.1f | 2022~ %5.1f/%4.0f"%(n,*M.st(t,m),ex(t,[2021]),*M.st(t,m22)),{k:v for k,v in M.by(t).items() if k>=2018})
P("주식만",cs)
for n,y in A.items():
    print(n)
    for w in(.7,.5):P(f"주식{int(w*100)}:코인{round(100-w*100)}",split(cs,y,w))
    P("노는 돈 전부",M.mixc(y)[0])
# 쉬는 해에는 코인 몫을 주식으로
def sp2(w):
    A_,B=w,1-w;o=[];T0=1.;pm=None
    for x,y_,mm,r in zip(cs,u["롱만"],ix.month,R):
        if mm!=pm:T=A_+B;ww=1. if r else w;A_,B=T*ww,T*(1-ww);pm=mm
        A_*=1+x;B*=1+y_;T=A_+B;o.append(T/T0-1);T0=T
    return np.array(o)
for w in(.7,.5):P(f"쉬는 해엔 주식 100, 아니면 {int(w*100)}",sp2(w))
