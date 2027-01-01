import pandas as pd,numpy as np,os,glob,warnings;warnings.filterwarnings("ignore")
E=pd.read_pickle("sang.pkl");Z=np.load("bk.npz",allow_pickle=True);d=[str(x) for x in Z["d"]];c=[str(x) for x in Z["c"]]
TP=(.01,.02,.03,.05,.07,.10);SL=(.01,.02,.03,.05)
def grid(o,h,l,cl,m,H,cost):
    P=o[m+1];out={};e=min(m+H,len(o)-1);hh=h[m+1:e+1]/P-1;ll=l[m+1:e+1]/P-1;last=cl[e]/P-1
    out["max"]=hh.max();out["min"]=ll.min();out["tmax"]=hh.argmax()+1;out["end"]=last
    fu={t:(np.argmax(hh>=t) if (hh>=t).any() else 9999) for t in TP};fd={s:(np.argmax(ll<=-s) if (ll<=-s).any() else 9999) for s in SL}
    for t in TP:
        out[f"hit{t}"]=fu[t]<9999
        for s in SL:
            out[(t,s)]=(-s if fd[s]<=fu[t] and fd[s]<9999 else t if fu[t]<9999 else last)-cost
        out[(t,None)]=(t if fu[t]<9999 else last)-cost
    return out
def report(R,nm,mk,cost):
    print("\n#####",nm,"| 시점",len(R),"묶음",R.g.nunique());mid=R.i.median()
    for lab,q in(("체결강도 상위10%",R[R.dc==9]),("보통(가운데)",R[R.dc.isin([4,5])]),("하위10%",R[R.dc==0]),("상위10%, 하루 첫 신호만",R[R.dc==9].sort_values("m").groupby("g").first().reset_index())):
        x=q["max"]*100;y=q["min"]*100
        print("[%s] n%d | 이미 오른 폭(직전 창) %+.1f%% | 그 뒤 최고 중앙 +%.1f%% 평균 +%.1f%% (상위25%% +%.1f, 상위10%% +%.1f) 최고까지 %.0f봉 | 최저 중앙 %.1f%% | 끝 %+.2f%%"%(lab,len(q),q.pre.mean()*100,x.median(),x.mean(),x.quantile(.75),x.quantile(.9),q.tmax.median(),y.median(),q["end"].mean()*100))
        print("     닿을 확률",{f"+{int(t*100)}%":f"{q[f'hit{t}'].mean()*100:.0f}%" for t in TP})
    q=R[R.dc==9].sort_values("m").groupby("g").first().reset_index();G=[]
    for t in TP:
        for s in(*SL,None):v=q[(t,s)];G.append((f"+{int(t*100)}",f"-{int(s*100)}" if s else "손절없음",v.mean()*100,v[q.i<mid].mean()*100,v[q.i>=mid].mean()*100,(v>0).mean()*100))
    G=pd.DataFrame(G,columns="익절 손절 순익 앞 뒤 승률".split());print("  비용 %.2f%% 뺀 규칙 30개(하루 첫 신호): 플러스 %d개, 앞뒤 모두 플러스 %d개"%(cost*100,(G.순익>0).sum(),((G.앞>0)&(G.뒤>0)).sum()));print(G.sort_values("순익",ascending=False).head(6).round(2).to_string(index=False));print(" 최악",G.sort_values("순익").head(1).round(2).values.tolist())
if __name__=="__main__":
    e=E[(E.i>=d.index("20261202"))&(E.hi>=.20)];R=[]
    for z in e.itertuples():
        f=f"m1s/{c[z.k]}_{d[z.i]}.pkl"
        if not os.path.exists(f):continue
        b=pd.read_pickle(f);b=b[b.index.strftime("%Y%m%d")==d[z.i]];pc=z.px/(1+z.ret)
        if len(b)<150:continue
        o,h,l,cl,v=[b[k].values.astype(float) for k in "ohlcv"]
        if abs(h.max()/(pc*(1+z.hi))-1)>.012:continue
        dp=np.sign(np.r_[cl[0]-o[0],np.diff(cl)]);tk=(pd.Series(np.where(dp==0,np.nan,dp)).ffill().fillna(0).values+1)/2;V=pd.Series(v);s=(pd.Series(tk*v).rolling(10,1).sum()/V.rolling(10,1).sum().replace(0,np.nan)).values
        j=np.flatnonzero(h>=pc*1.2)
        if not len(j):continue
        for m in range(max(j[0],10),len(o)-32):
            if .15<=cl[m]/pc-1<.285:R.append({'i':z.i,'g':f'{z.i}_{z.k}','m':m,'s':s[m],'pre':cl[m]/o[m-9]-1,**grid(o,h,l,cl,m,30,.0035)})
    R=pd.DataFrame(R);R["dc"]=pd.qcut(R.s.rank(method="first"),10,labels=False);report(R,"국내 급등주 1분봉(추정 체결강도 10분, 30분 보유)","kr",.0035)
    # 코인: 진짜 체결강도
    S=sorted({os.path.basename(f).split("-")[0] for f in glob.glob("bn5/*.pkl")});R=[]
    for s in S:
        X=[pd.read_pickle(f) for f in sorted(glob.glob(f"bn5/{s}-*.pkl"))];x=pd.concat(X,ignore_index=True);cl=x.c.astype(float);up=(cl/cl.shift(288)-1).values;T=(x.tb.rolling(6).sum()/x.v.rolling(6).sum()).values
        o,h,l,c5=[x[k].values.astype(float) for k in "ohlc"];t=x.t.values;t=np.where(t>1e14,t//1000,t)
        for m in np.flatnonzero((up>.15)&(up<.6)&np.isfinite(T)&(x.v.values>0)):
            if m+38>=len(o) or m<6:continue
            R.append((s,m,t[m],T[m],c5[m]/o[m-5]-1))
        if len(R)>400000:break
    R=pd.DataFrame(R,columns="s m t T pre".split());R["dc"]=pd.qcut(R["T"].rank(method="first"),10,labels=False);R=R[R.dc.isin([0,4,5,9])];Q=[]
    for s,q in R.groupby("s"):
        x=pd.concat([pd.read_pickle(f) for f in sorted(glob.glob(f"bn5/{s}-*.pkl"))],ignore_index=True);o,h,l,c5=[x[k].values.astype(float) for k in "ohlc"]
        for z in q.itertuples():Q.append({'i':z.t,'g':f'{s}_{z.t//86400000}','m':z.m,'pre':z.pre,'dc':z.dc,**grid(o,h,l,c5,z.m,12,.002)})
    report(pd.DataFrame(Q),"급등 코인 5분봉(진짜 체결강도 30분, 60분 보유)","coin",.002)
