import pandas as pd,numpy as np,pickle
src=open("h4.py").read();a=src.index("def fr(");b=src.index("def adj(");c=src.index("def ut(");e=src.index("def sigs(");exec(src[a:b]+src[c:e])
def sim(x,p,st,cost=.00115):
    o,c=x.open.values,x.close.values;i0=x.index.searchsorted(st);h=False;w=p is None or p[i0-1]==1;eq=[];n=0;v=1.;pc=c[i0-1];inn=0
    for i in range(i0,len(c)):
        if h:v*=o[i]/pc
        if w!=h:v*=1-cost;n+=w;h=w
        if h:v*=c[i]/o[i]
        if p is not None:w=p[i]==1 if p[i] else h
        inn+=h;eq.append(v);pc=c[i]
    return pd.Series(eq,x.index[i0:]),n,inn/len(eq)
def f(s):y=(s.index[-1]-s.index[0]).days/365.25;return "%5.1f/%4.0f"%(((s.iloc[-1]/s.iloc[0])**(1/y)-1)*100,(s/s.cummax()-1).min()*100)
H=fr(pickle.load(open("kr60/d.pkl","rb"))["069500"],"4h");import re,urllib.request
_t=urllib.request.urlopen(urllib.request.Request("https://fchart.stock.naver.com/sise.nhn?symbol=069500&timeframe=day&count=3000&requestType=0",headers={"User-Agent":"Mozilla/5.0"}),timeout=60).read().decode("euc-kr")
_r=[z.split("|") for z in re.findall(r'data="([^"]+)"',_t)];D=pd.DataFrame([[float(v) for v in z[1:5]] for z in _r],index=pd.to_datetime([z[0] for z in _r]),columns=["open","high","low","close"]);D=D[(D>0).all(axis=1)];print("하루 20%↑ 변동",D.close.pct_change()[lambda z:z.abs()>.13].round(3).to_dict());print("일봉",D.index[0],D.index[-1],len(D))
st=pd.Timestamp("2024-06-03");print("4시간봉 보유",f(sim(H,None,st)[0]))
for k in range(1,16):s,n,q=sim(H,ut(H,k),st);print("4h 키",k,f(s),"| ~25.6",f(s[:"2025-06"]),"25.7~",f(s["2025-07":]),"매매",n,"투자%.0f%%"%(q*100))
P=[("2003-01-02","2009"),("2010","2016-09"),("2016-10","2020"),("2021","2024"),("2025","2026")]
def row(l,s):print(l,"전체",f(s)," | "," ".join(f"{a[2:4]}~{b[2:4]} {f(s[a:b])}" for a,b in P if len(s[a:b])))
s0=max(D.index[60],pd.Timestamp("2003-01-02"));row("일봉 보유",sim(D,None,s0)[0])
for k in range(1,13):s,n,q=sim(D,ut(D,k),s0);row(f"일봉 키{k:2d} 매매{n:3d} 투자{q*100:.0f}%",s)
b=pd.concat([pd.DataFrame({x:D.open.values for x in("open","high","low","close")},D.index+pd.Timedelta(hours=9)),pd.DataFrame({"open":D.close.values,"close":D.close.values,"high":D.high.values,"low":D.low.values},D.index+pd.Timedelta(hours=15))]).sort_index()
# 반나절봉: 시가점(시가 갭), 종가점(장중 고저). 종가 신호→다음 시가 체결, 시가 신호→그날 종가 체결
for k in(3,5,6,7,8,9,11):s,n,q=sim(b,ut(b,k),s0);row(f"반나절 키{k:2d} 매매{n:3d}",s)
def noday(x):   # 7/31 하루 급등을 0%로 지운 가격
    x=x.copy();q=x[x.index.normalize()<"2026-07-31"].close.iloc[-1];z=x[x.index.normalize()=="2026-07-31"].close.iloc[-1];m=x.index.normalize()<"2026-07-31";x.loc[m]*=z/q
    y=x.index.normalize()=="2026-07-31";x.loc[y]=z;return x
print("7/31 제외");H2=noday(H);D2=noday(D);print("4h 보유",f(sim(H2,None,st)[0]))
for k in(5,6,7,8,9,11):print("4h",k,f(sim(H2,ut(H2,k),st)[0]))
row("일봉 보유",sim(D2,None,s0)[0])
for k in(5,6,7,9,11):row(f"일봉 {k}",sim(D2,ut(D2,k),s0)[0])
p=ut(H,7);w=pd.Series(p,H.index);w=w[w.index>=st];print("키7 신호 전환",[(str(t),int(v),H.close[t]) for t,v in w[w.diff().fillna(0)!=0].items()])
