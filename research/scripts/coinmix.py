import json,pickle,numpy as np,pandas as pd,combo3 as C3
z=pickle.load(open("robust.pkl","rb"))[0];ix=C3.ix;K=json.load(open("utk.json"));Y=C3.Ys()
cut=(ix.tz_localize("Asia/Seoul")+pd.Timedelta(hours=15)).tz_convert("UTC").as_unit("ns").asi8//10**6
def day(eq):   # 한국 시각 오후 3시 기준 하루 수익
    a=np.array(eq);j=np.searchsorted(a[:,0],cut,"right")-1;v=np.where(j>=0,a[np.maximum(j,0),1],a[0,1]);return np.r_[0,v[1:]/v[:-1]-1]
U={k:day(v) for k,v in K.items()}
def one(r,i,y,lag=2,fee=.001):   # 주식 주머니 S, 노는 돈 = 코인 B + 대기 W(판 돈 이틀 뒤 도착). 살 때는 모자란 만큼 코인을 판다
    S,B,W=0.,1.,[0.]*lag;ip=0.;out=np.zeros(len(r));T0=1.;sh=np.zeros(len(r))
    for t in range(len(r)):
        g=r[t]/ip if ip>1e-9 else 0.
        S*=1+g;B*=1+y[t];B+=W.pop(0) if lag else 0.
        dr=ip*(1+g)/(1+r[t]) if ip>1e-9 else 0.;n=i[t];w=0.
        if ip<=1e-9 and n>1e-9: S+=0
        if n<dr-1e-4: w=S*(1-n/dr);S-=w
        T=S+B+sum(W)+w
        if n>dr+1e-4:
            need=n*T-S
            if need>0:
                a=min(need,sum(W)); 
                if a>0:W=[x*(1-a/sum(W)) for x in W]
                S+=need-(need-a)*fee;B-=need-a
        if ip<=1e-9 and r[t]!=0 and n>1e-9: S*=1+r[t]/n   # 산 날 하루치
        if lag:W.append(w)
        else:B+=w
        if w>0:S=S;B-=0
        T=S+B+sum(W);out[t]=T/T0-1;T0=T;ip=n;sh[t]=B/T
    return out,sh
def mixc(y,lag=2,fee=.001):
    q=[one(a.reindex(ix).fillna(0).values,b.reindex(ix).fillna(0).values,y,lag,fee) for a,b in z];return np.mean([a for a,_ in q],0),np.mean([b for _,b in q],0)
yrs=C3.yr
def st(t,m):
    t=t[m];n=(ix[m][-1]-ix[m][0]).days/365.25;e=np.cumprod(1+t);return (e[-1]**(1/n)-1)*100,(e/np.maximum.accumulate(np.r_[1,e])[1:]-1).min()*100
def by(t):return {int(v):round((np.prod(1+t[yrs==v])-1)*100) for v in np.unique(yrs)}
if __name__=="__main__":
    zz=np.zeros(len(ix));a=mixc(zz,0,0)[0];b=C3.mix(z,Y["현금"],1);al=np.ones(len(ix),bool);print("검산: 현금",st(a,al),"기존",st(b,al))
    for s,fr in(("ETH","2018-01-01"),("SOL","2020-09-01")):
        m=ix>=fr;print("\n==",s,fr,"부터");P=lambda n,t:print("  %-26s %6.1f/%4.0f"%(n,*st(t,m)),{k:v for k,v in by(np.where(m,t,0)).items() if k>=int(fr[:4])})
        P("KODEX200 보유",Y["KODEX200"]);P("노는 돈 현금",mixc(zz)[0]);P("노는 돈 KODEX200",mixc(Y["KODEX200"],0,0)[0])
        for w in("롱만","롱숏"):
            u=U[f"{s}|11|{w}"];P(f"코인 UT만 {w}",u);t,sh=mixc(u);P(f"노는 돈 UT {w}",t);print("      코인에 넣어 둔 비중 평균 %.0f%%"%(sh[m].mean()*100))
            P(f"노는 돈 절반만 UT {w}",mixc(u*.5)[0])
            mo=ix.month.values;w1=np.isin(mo,[5,6,7,8,9,10]);yy=(ix[m][-1]-ix[m][0]).days/365.25
            print("      UT 5~10월 1년에 %.0f%%, 11~4월 1년에 %.0f%%"%tuple((np.prod(1+u[m&q])**(1/yy)-1)*100 for q in(w1,~w1)))
            print("      키값 6~16:",[ "%d:%.0f/%.0f"%(k,*st(mixc(U[f"{s}|{k}|{w}"])[0],m)) for k in range(6,17)])
