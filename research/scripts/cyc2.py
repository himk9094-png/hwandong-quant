import json,pickle,numpy as np,pandas as pd
P=pickle.load(open("cyc.pkl","rb"));K=json.load(open("cyc2.json"))
def D(eq):a=np.array(eq);s=pd.Series(a[:,1],pd.to_datetime(a[:,0],unit="ms")).resample("D").last().ffill();return s.pct_change().fillna(s.iloc[0]-1)
U={k:D(v) for k,v in K.items()};H={k:p.pct_change().fillna(0) for k,p in P.items()}
def st(r):e=(1+r).cumprod();n=len(r)/365.25;return (e.iloc[-1]**(1/n)-1)*100,(e/np.maximum.accumulate(np.r_[1,e.values])[1:]-1).min()*100
def by(r):return {int(y):int(round(((1+g).prod()-1)*100)) for y,g in r.groupby(r.index.year)}
rest=lambda ix,sh=0:((ix.year*12+ix.month-1-(2018*12)-sh)%48<12)       # 2018·2022·2026년 = 쉬는 해
W=lambda r,sh=0,f=.002:r.where(~rest(r.index,sh),0)-f*pd.Series(np.abs(np.diff(np.r_[0,rest(r.index,sh).astype(int)])),r.index)
if __name__=="__main__":
    print("[그냥 보유]")
    for s,a in(("BTC","2012"),("BTC","2018"),("ETH","2018"),("SOL","2020-09")):
        r=H[s][a:];print("  %s %s~ 계속 %.0f/%.0f | 3년만 %.0f/%.0f"%(s,a,*st(r),*st(W(r))),by(r))
    for s,a in(("ETH","2018"),("SOL","2020-09")):
        print("\n[UT]",s,a)
        for key in(11,):
            L,LS,S=[U[f"{s}|{key}|{n}"][a:] for n in("롱만","롱숏","숏만")];R=rest(L.index)
            for n,r in(("롱만 계속",L),("롱만 3년만",W(L)),("롱숏 계속",LS),("롱숏 3년만",W(LS)),("오르는해 롱만+쉬는해 숏만",L.where(~R,S)),("오르는해 롱만+쉬는해 롱숏",L.where(~R,LS)),("오르는해 보유+쉬는해 쉼",W(H[s][a:])),("오르는해 보유+쉬는해 숏만",H[s][a:].where(~R,S))):print("  %-24s %6.1f/%4.0f"%(n,*st(r)),by(r))
        print("  키값별 롱만 계속→3년만, 오르는해 롱+쉬는해 숏:",[(k,)+tuple("%.0f/%.0f"%st(x) for x in(U[f"{s}|{k}|롱만"][a:],W(U[f"{s}|{k}|롱만"][a:]),U[f"{s}|{k}|롱만"][a:].where(~rest(U[f"{s}|{k}|롱만"][a:].index),U[f"{s}|{k}|숏만"][a:]))) for k in(7,9,11,13,15)])
    print("\n[쉬는 12개월을 다른 달에 시작했다면] (0=2018년 1월 기준, 48칸)")
    for nm,r in(("BTC 보유 2012~",H["BTC"]["2012":]),("ETH 보유 2018~",H["ETH"]["2018":]),("ETH UT 롱만",U["ETH|11|롱만"]["2018":])):
        v=[st(W(r,h))[0] for h in range(-24,24)];print("  %-16s 계속 %.0f | 1월 그대로 %.0f, 48칸 중 %d등 | 앞뒤 ±3달"%(nm,st(r)[0],v[24],1+sum(x>v[24] for x in v)),{h:round(v[h+24]) for h in range(-6,7,1)},"중앙",round(np.median(v)))
