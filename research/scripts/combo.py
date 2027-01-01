import warnings;warnings.filterwarnings("ignore")
s=open("filt.py").read();s=s[:s.index("def sub")].replace("A.NS=[60]","A.NS=[100]");exec(s)
import inspect,pickle,itertools
src=inspect.getsource(S.simulate).replace('"invested":','"inv_":list(inv),"invested":');exec(src.replace("def simulate","def simulate2"),S.__dict__)
ra_=P/roll(P,250,"max")-1
QD=S.reb_days(d,"Q");
def run(freq="M",n=20,tp=.2,sl=0,win=False,flt=None,order=None,k=0):
    rd=[i+k for i in (Mo if freq=="M" else [q for q in Mo if d[q][4:6] in("04","06","09","12")]) if i+k<T];t={}
    for i in rd:
        L_=RK[i,1][6]
        if flt is not None:L_=[c for c in L_ if not flt[i-1,ci[c]]]
        if order is not None:w=L_[:order[1]];w=sorted(w,key=lambda c:order[0][i-1,ci[c]]);L_=w
        t[i]=L_[:n]
    x=S.simulate2(m,F,6,freq,n,rebalance_days=rd,close_tp=tp,close_sl=sl,targets=t,red=True,winter=win);e=x["curve"];return e.pct_change().fillna(e.iloc[0]-1),pd.Series(x["inv_"],e.index)
kpk=np.asarray(m["kospi"]);kpk=(kpk if kpk.ndim==2 else np.repeat(kpk[None],T,0))[:T][:,keep].astype(bool)
V_={"기본(매월20·익절20)":{}, "익절 없음":dict(tp=0),"익절15":dict(tp=.15),"익절30":dict(tp=.3),"종가손절 -8%":dict(sl=.08),"종가손절 -15%":dict(sl=.15),"손절-8%·익절없음(오르면 두기)":dict(tp=0,sl=.08),"손절-15%·익절없음":dict(tp=0,sl=.15),"회전율 3%↑ 빼기":dict(flt=TO>.03),"코스피만":dict(flt=~kpk),"분기교체":dict(freq="Q"),"11~4월만":dict(win=True),"분기30·익절15·11~4월":dict(freq="Q",n=30,tp=.15,win=True),"30종목":dict(n=30),"10종목":dict(n=10),"60위안 많이 빠진순":dict(order=(ra_,60)),"60위안 덜 빠진순":dict(order=(-ra_,60)),"RSI30↓ 우선":dict(order=(R14,60)),"회전율빼기+30종목":dict(flt=TO>.03,n=30),"회전율빼기+분기":dict(flt=TO>.03,freq="Q"),"회전율빼기+분기30":dict(flt=TO>.03,freq="Q",n=30),"회전율빼기+익절15":dict(flt=TO>.03,tp=.15),"회전율빼기+11~4월":dict(flt=TO>.03,win=True),"회전율빼기+분기30+익절15":dict(flt=TO>.03,freq="Q",n=30,tp=.15)}
def st4(r,a="2016-10-04",b="2026-12-24"):
    q=lambda x:((1+x).prod()**(365.25/max((x.index[-1]-x.index[0]).days,1))-1)*100;x=r[a:b];e=(1+x).cumprod();return q(x),(e/e.cummax()-1).min()*100,q(x[:"2020"]),q(x["2021":])
if __name__=="__main__":
    out={};print("%-26s 첫날(앱 방식): 연/낙폭(~20, 21~) | 교체일 5가지 평균 | 주식비중"%"슈퍼퀄리티 변형")
    for n,kw in V_.items():
        z=[run(**kw,k=k) for k in range(5)];out[n]=z;y=np.array([st4(a) for a,_ in z]);print("%-26s %5.1f/%4.0f (%5.1f, %5.1f) | %5.1f/%4.0f (%5.1f, %5.1f) | %.0f%%"%(n,*y[0],*y.mean(0),z[0][1].mean()*100),flush=True)
    pickle.dump(out,open("sqv.pkl","wb"))
