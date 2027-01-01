import io,contextlib,itertools
with contextlib.redirect_stdout(io.StringIO()):
    from rsi import *
ix=DT;yrs=(ix[-1]-ix[st]).days/365.25;y1=(pd.Timestamp("2021-01-01")-ix[st]).days/365.25;f=lambda v,t:(max(v,1e-9)**(1/t)-1)*100
def S4(r):   # r: 일별 수익(전체 길이)
    q=np.cumprod(1+r[st:]);j=Y21-st;return f(q[-1],yrs),(q/np.maximum.accumulate(q)-1).min()*100,f(q[j-1],y1),f(q[-1]/q[j-1],yrs-y1)
def etf(c):
    x=pd.read_pickle(f"etf/{c}.pkl");x.index=pd.to_datetime(x.index);x=x.reindex(ix);cc=x.c.ffill();o=x.o.fillna(cc);ga=(o/cc.shift()-1).fillna(0).values;inn=(cc/o-1).fillna(0).values;return ga,inn,(cc.pct_change().fillna(0)).values
E={n:etf(c) for c,n in {"069500":"KODEX200","229200":"코스닥150","122630":"레버리지","233740":"코스닥150레버","091160":"반도체"}.items()}
trig=lambda th:os_>=th
def hold(sig,H,ext=True):   # 신호 다음날 시가 매수, 마지막 신호 뒤 H일째 다음 시가 매도. 반환: 그날 시가 이후 보유 여부
    pos=np.zeros(T,bool);left=0
    for i in range(T-1):
        if sig[i] and (ext or left<=0):left=H
        elif left>0:left-=1
        pos[i+1]=left>0
    return pos
def run(a,pos,cost=.0005,base=None):
    ga,inn,_=a;r=np.zeros(T);p=False
    for i in range(T):
        x=(1+(ga[i] if p else (base[0][i] if base else 0)));n=pos[i];c=cost*(2 if base else 1)*(n!=p);y=(1+(inn[i] if n else (base[1][i] if base else 0)));r[i]=x*(1-c)*y-1;p=n
    return r
if __name__=="__main__":
    print("시장 과매도 비율(RSI30↓ 종목 비중) 분포: 중앙 %.1f%%, 90%%위 %.0f%%, 최고 %.0f%%"%(np.median(os_[st:])*100,np.quantile(os_[st:],.9)*100,os_[st:].max()*100))
    for th in(.1,.15,.2,.3):
        s=trig(th);s2=s.copy();s2[:st]=False;k=np.flatnonzero(s2);ep=[k[0]] if len(k) else [];last=k[0]
        for i in k[1:]:
            if i-last>20:ep.append(i)
            last=i
        o=[]
        for n in("KODEX200","코스닥150"):
            c=np.cumprod(1+E[n][2]);z=[];
            for h in(20,40,60):x=np.array([c[min(i+h,T-1)]/c[i]-1 for i in ep if i+h<T]);z.append("%d일 %+.1f%%(승 %d/%d)"%(h,x.mean()*100,(x>0).sum(),len(x)))
            o.append(n+" "+" ".join(z))
        print("비중 %.0f%%↑: 신호일 %d, 독립된 급락 %d번 | "%(th*100,s2.sum(),len(ep))," | ".join(o));
        if th in(.2,.3):print("   시작일",[d[i] for i in ep])
    print("\n보유 비교",{n:tuple(round(x,1) for x in S4(a[2])) for n,a in E.items()});R=[]
    for n,th,H in itertools.product(E,(.05,.1,.15,.2,.3),(5,10,20,40,60)):
        p=hold(trig(th),H);R.append((n,th,H,"급락 때만 보유",*S4(run(E[n],p)),p[st:].mean()*100))
        if n!="KODEX200":R.append((n,th,H,"평소 KODEX200→급락 때 갈아탐",*S4(run(E[n],p,.0005,E["KODEX200"])),p[st:].mean()*100))
    R=pd.DataFrame(R,columns="종목 문턱 보유 방식 연 낙폭 앞 뒤 보유비중".split());R.to_pickle("panic.pkl");pd.set_option("display.width",200);pd.set_option("display.unicode.east_asian_width",True)
    for n in("KODEX200","코스닥150","반도체","레버리지"):
        z=R[(R.종목==n)&(R.방식=="급락 때만 보유")];print("\n[%s 급락 때만] 연수익 (문턱×보유)"%n);print(z.pivot(index="문턱",columns="보유",values="연").round(1).to_string());print("낙폭");print(z.pivot(index="문턱",columns="보유",values="낙폭").round(0).to_string())
    z=R[R.방식!="급락 때만 보유"];b=S4(E["KODEX200"][2]);print("\n갈아타기 조합",len(z),"KODEX200 보유 이김(연) %d, 앞뒤 모두 이김 %d"%((z.연>b[0]).sum(),((z.앞>b[2])&(z.뒤>b[3])).sum()));print(z.sort_values("연",ascending=False).head(8).round(1).to_string(index=False));print("2020까지 상위8 → 이후");print(z.sort_values("앞",ascending=False).head(8).round(1).to_string(index=False))
