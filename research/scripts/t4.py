from turtle_ import *
S="2018-01-01";Y="2026"
def y(e,a=Y):
    p=e[e.index<a];b=p.iloc[-1];x=e.loc[a];q=pd.concat([p.iloc[-1:],x]);return (x.iloc[-1]/b-1)*100,(q/q.cummax()-1).min()*100
for nm,K in(("비트",["BTC"]),("이더",["ETH"]),("솔라나",["SOL"]),("리플",["XRP"]),("비트+이더",["BTC","ETH"]),("4종",["BTC","ETH","SOL","XRP"])):
    P=load([c+"_4h" for c in K]);kw=dict(cap=1.,risk=.02) if len(K)==1 else {}
    c=P["c"].copy();c.index=P["ix"];b=c[c.index<Y].ffill().iloc[-1];h=pd.concat([pd.Series([1.],[c.index[c.index<Y][-1]]),(c.loc[Y]/b).mean(axis=1)]);
    o=[]
    for a,z in((20,10),(55,20),(60,30),(90,45),(120,60),(150,75)):
        e,T,iv=turtle(P,a,z,S,**kw);o.append("%d/%d %.1f/%.0f"%(a,z,*y(e)))
        if a==120:
            f=turtle(P,a,z,"2026-01-01",**kw);r=np.array([t[0] for t in f[1]]);m=(e.resample("ME").last().pct_change()*100)[Y].round(1).tolist();x25=y(e,"2025")
    print(nm,"보유 %.1f/%.0f"%((h.iloc[-1]-1)*100,(h/h.cummax()-1).min()*100),"|",*o);print("   1/1 새로시작 %.1f, 거래 %d 이김 %d 최고 %.1f 최악 %.1f 투자 %.0f%% 2025 %.1f"%((f[0].iloc[-1]-1)*100,len(r),(r>0).sum(),r.max()*100,r.min()*100,f[2]*100,x25[0]),"월별",m)
    for a,z in((10,5),(20,10),(55,20)):
        e=turtle(load([c+"_1d" for c in K]),a,z,S,**kw)[0];print("   일봉",a,z,"%.1f/%.0f"%y(e),end="")
    print()
print(P["ix"][-1])
