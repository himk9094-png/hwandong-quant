import pandas as pd,numpy as np,warnings;warnings.filterwarnings("ignore")
B="ext/pysystemtrade/data/futures/"
G={"지수":"SP500 NASDAQ RUSSELL DOW","채권":"US2 US5 US10 US20","귀금속":"GOLD SILVER PLAT COPPER","에너지":"CRUDE_W HEATOIL GASOILINE GAS_US","곡물":"CORN WHEAT SOYBEAN SOYOIL","소프트":"COTTON2 SUGAR11 COFFEE COCOA","축산":"LIVECOW LEANHOG","통화":"EUR JPY GBP CHF CAD AUD"}
CL={c:g for g,v in G.items() for c in v.split()};A={};R={}
for c in CL:
    f=lambda p:pd.read_csv(p,index_col=0,parse_dates=True)
    a=f(B+f"adjusted_prices_csv/{c}.csv").iloc[:,0].dropna();a=a.groupby(a.index.normalize()).last();m=f(B+f"multiple_prices_csv/{c}.csv").PRICE.dropna();m=m.groupby(m.index.normalize()).last();A[c]=a;R[c]=m
A=pd.DataFrame(A);A=A[A.index.dayofweek<5];R=pd.DataFrame(R).reindex(A.index).ffill();A=A["1975":]
A=A[A.notna().sum(axis=1)>=A.notna().sum(axis=1).rolling(250,min_periods=1).max()*.4];R=R.reindex(A.index)
if __name__=="__main__":print(A.shape,{c:str(A[c].first_valid_index().date()) for c in A},"하루 25%초과",{c:int((A[c].diff().abs()/R[c].abs()>.25).sum()) for c in A if (A[c].diff().abs()/R[c].abs()>.25).any()})
def run(cs,a,b,risk=.005,units=4,short=True,long=True,slip=.05,start="1991-01-01",end=None,lag=1,gcap=6,dcap=12,A=A,R=R,CL=CL):
    X=A[cs].ffill();ok=A[cs].notna().values;p=X.values;d=X.diff().abs();N=(d.ewm(alpha=1/20,min_periods=20).mean()*1.4).values
    hh=X.shift(1).rolling(a).max().values;ll=X.shift(1).rolling(a).min().values;xl=X.shift(1).rolling(b).min().values;xh=X.shift(1).rolling(b).max().values
    E=1.;pos={};eq=[];T=[];lev=[];ix=A.index;i0=max(ix.searchsorted(pd.Timestamp(start)),60);rp=np.abs(R[cs].values);end=ix.searchsorted(pd.Timestamp(end)) if end else len(ix)
    for i in range(i0,end):
        for k,q in pos.items():
            if np.isfinite(p[i-1,k]):E+=q[0]*q[1]*(p[i,k]-p[i-1,k]);q[5]+=q[0]*q[1]*(p[i,k]-p[i-1,k])
        j=i-lag;L=[0,0];g={}
        for k,q in pos.items():
            L[q[0]<0]+=q[3];z=(CL[cs[k]],q[0]);g[z]=g.get(z,0)+q[3]
        for k in range(len(cs)):          # j일 종가 신호 → i일 종가 체결(하루 늦게, 보수적)
            if not ok[i,k] or not N[j,k]>0:continue
            c=slip*N[i,k];s0=E*risk/N[j,k]
            if k in pos:
                q=pos[k];s=q[0]
                if (s>0 and (p[j,k]<=q[2] or p[j,k]<xl[j,k])) or (s<0 and (p[j,k]>=q[2] or p[j,k]>xh[j,k])):
                    f=q[1]*c;E-=f;T.append((q[5]-f)/q[6]);pos.pop(k);continue
                z=(CL[cs[k]],s)
                if q[3]<units and s*(p[j,k]-q[4])>=.5*N[j,k] and g.get(z,0)<gcap and L[s<0]<dcap:
                    q[1]+=s0;q[3]+=1;q[4]=p[i,k];q[2]=p[i,k]-s*2*N[j,k];E-=s0*c;q[5]-=s0*c;g[z]=g.get(z,0)+1;L[s<0]+=1
            else:
                s=1 if p[j,k]>hh[j,k] and long else -1 if p[j,k]<ll[j,k] and short else 0
                z=(CL[cs[k]],s)
                if s and g.get(z,0)<gcap and L[s<0]<dcap:
                    pos[k]=[s,s0,p[i,k]-s*2*N[j,k],1,p[i,k],-s0*c,E*risk];E-=s0*c;g[z]=g.get(z,0)+1;L[s<0]+=1
        eq.append(E);lev.append(sum(q[1]*rp[i,k] for k,q in pos.items())/max(E,1e-9))
        if E<=.02:break
    return pd.Series(eq,ix[i0:i0+len(eq)]),np.array(T),np.array(lev)
def st(e):
    return ((e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100,(e/e.cummax()-1).min()*100) if len(e)>5 else (np.nan,np.nan)
def show(nm,x):
    e,T,l=x;w=T[T>0];o=T[T<=0];y=(e.index[-1]-e.index[0]).days/365.25
    print("%-34s 연%5.1f 낙폭%4.0f | 91~00 %5.1f 01~10 %5.1f 11~20 %5.1f 21~24.3 %5.1f | 승률%3.0f 손익비%4.1f 건/년%4.0f 레버%4.1f배(최대%.0f) 샤프%.2f"%(nm,*st(e),st(e[:"2000"])[0],st(e["2000-12-29":"2010"])[0],st(e["2010-12-30":"2020"])[0],st(e["2020-12-30":])[0],(T>0).mean()*100,w.mean()/-o.mean(),len(T)/y,l.mean(),l.max(),(e.pct_change().mean()/e.pct_change().std()*252**.5)),flush=True)
if __name__=="__main__":
    U=list(A)
    for a,b in((10,5),(20,10),(55,20),(100,50),(200,100)):show(f"미국선물 {len(U)}개 {a}/{b} 위험0.5%",run(U,a,b))
    for rk in(.0025,.01,.02):show(f"55/20 위험{rk:.2%}",run(U,55,20,risk=rk))
    show("20/10 위험1%",run(U,20,10,risk=.01));show("55/20 사기만",run(U,55,20,short=False));show("55/20 팔기만",run(U,55,20,long=False));show("55/20 비용2배",run(U,55,20,slip=.1));show("55/20 당일종가 체결",run(U,55,20,lag=0));show("20/10 당일종가 체결",run(U,20,10,lag=0));show("55/20 추가매수 없음 위험1.5%",run(U,55,20,units=1,risk=.015))
    for g in G:show(f"{g}만 55/20",run(G[g].split(),55,20,gcap=99))
    show("S&P·나스닥만 55/20 위험1%",run(["SP500","NASDAQ"],55,20,risk=.01,gcap=99))
    e=run(U,55,20)[0];e2=run(U,55,20,start="1985-01-01")[0]
    s=A["SP500"].diff()/R["SP500"].shift(1);s=(1+s["1991":].fillna(0)).cumprod();print("S&P 선물 보유 연%.1f 낙폭%.0f"%st(s),"상관 월 %.2f"%e.resample("ME").last().pct_change().corr(s.resample("ME").last().pct_change()));print("55/20 연도별",(e.resample("YE").last().pct_change()*100).round(0).tolist()[1:],"2008:",)
