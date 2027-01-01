import pandas as pd,numpy as np,subprocess,json,os,time,datetime as dt
from math import erf
E=pd.read_pickle("sang.pkl");Z=np.load("bk.npz",allow_pickle=True);d=[str(x) for x in Z["d"]];c=[str(x) for x in Z["c"]]
e=E[(E.i>=d.index("20261202"))&(E.hi>=.20)];n=0
for z in e.itertuples():
    f=f"m1s/{c[z.k]}_{d[z.i]}.pkl"
    if os.path.exists(f):n+=1;continue
    D0=dt.datetime.strptime(d[z.i],"%Y%m%d");p1=int((D0-dt.datetime(1970,1,1)).total_seconds());s=c[z.k]+(".KS" if z.kp else ".KQ")
    t=subprocess.run(["curl","-s","-m","20","-A","Mozilla/5.0",f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1={p1}&period2={p1+30000}&interval=1m"],capture_output=True,text=True).stdout
    try:
        r=json.loads(t)["chart"]["result"][0];q=r["indicators"]["quote"][0];x=pd.DataFrame({a:q[b] for a,b in zip("ohlcv",("open","high","low","close","volume"))},index=pd.to_datetime(r["timestamp"],unit="s")+pd.Timedelta(hours=9)).dropna()
        if len(x)>150:x.to_pickle(f);n+=1
    except Exception as ex:pass
    time.sleep(.1)
print("1분봉 받은 종목일",n,"/",len(e))
Phi=np.vectorize(lambda x:.5*(1+erf(x/2**.5)));R=[]
for z in e.itertuples():
    f=f"m1s/{c[z.k]}_{d[z.i]}.pkl"
    if not os.path.exists(f):continue
    b=pd.read_pickle(f);b=b[b.index.strftime("%Y%m%d")==d[z.i]];pc=z.px/(1+z.ret)
    if len(b)<150:continue
    o,h,l,cl,v=[b[k].values.astype(float) for k in "ohlcv"]
    if abs(h.max()/(pc*(1+z.hi))-1)>.012:continue
    dp=np.sign(np.r_[cl[0]-o[0],np.diff(cl)]);tk=(pd.Series(np.where(dp==0,np.nan,dp)).ffill().fillna(0).values+1)/2;V=pd.Series(v);cs=lambda w:(pd.Series(tk*v).rolling(w,1).sum()/V.rolling(w,1).sum().replace(0,np.nan)).values
    s5,s10,s30=cs(5),cs(10),cs(30);j=np.flatnonzero(h>=pc*1.2)
    if not len(j):continue
    for m in range(j[0],len(o)-2):
        lv=cl[m]/pc-1
        if .15<=lv<.285:
            P=o[m+1];q=dict(i=z.i,s5=s5[m],s10=s10[m],s30=s30[m])
            for hh,nm in((1,"1분"),(3,"3분"),(5,"5분"),(10,"10분"),(30,"30분")):q[nm]=cl[m+hh]/P-1 if m+hh<len(cl) else np.nan
            q["종가"]=z.px/P-1
            for tp,sl in((.01,.01),(.02,.01),(.03,.02)):
                w=None
                for t in range(m+1,min(m+61,len(o))):
                    if l[t]<=P*(1-sl):w=min(-sl,o[t]/P-1);break
                    if h[t]>=P*(1+tp):w=tp;break
                q[f"+{int(tp*100)}/-{int(sl*100)}"]=w if w is not None else cl[min(m+60,len(cl)-1)]/P-1
            R.append(q)
R=pd.DataFrame(R);mid=R.i.median();ex=["1분","3분","5분","10분","30분","종가","+1/-1","+2/-1","+3/-2"];print("1분봉 신호",len(R),"전체",R[ex].mean().mul(100).round(2).to_dict())
for f,nm in(("s5","5분"),("s10","10분"),("s30","30분")):
    g=pd.qcut(R[f].rank(method="first"),10,labels=False);print("\n체결강도(1분봉 추정, %s 창) 10등분 약→강"%nm)
    for q in(0,1,4,5,8,9):
        z=R[g==q];s=z[f].mean();print("  %2d단계(%4.0f) "%(q+1,min(s/max(1-s,1e-3),99)*100)," ".join("%s %+.2f"%(k,z[k].mean()*100) for k in ex),"| 10분 앞%+.2f 뒤%+.2f"%(z["10분"][z.i<mid].mean()*100,z["10분"][z.i>=mid].mean()*100))
