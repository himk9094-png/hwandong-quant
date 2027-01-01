from turtle_ import *
S="2018-01-01"
for nm,K in(("BTC·ETH",["BTC","ETH"]),("BTC·ETH·SOL",["BTC","ETH","SOL"]),("4종",["BTC","ETH","SOL","XRP"])):
    P=load([f"{c}_4h" for c in K]);print(nm,"4시간봉");cp=.5/len(K)*2/2 if 0 else .25
    c=P["c"][P["ix"]>=S];h=(c/c.bfill().iloc[0]).ffill().fillna(1).mean(axis=1);h.index=P["ix"][P["ix"]>=S];show("  나눠 보유",(h,[(0.,1)],1))
    for a,b in((60,30),(90,45),(120,60),(150,75),(180,90),(240,120),(120,30)):show(f"  {a}/{b} (={a/6:.0f}일/{b/6:.0f}일)",turtle(P,a,b,S,cap=cp))
    show("  120/60 비용0.2%",turtle(P,120,60,S,cap=cp,cost=.002));show("  120/60 추가매수 없음",turtle(P,120,60,S,cap=1/len(K),units=1,risk=.05));show("  120/60 추세필터 200일선",turtle(P,120,60,S,cap=cp,trend=1200))
    show("  일봉20/10",turtle(load([f"{c}_1d" for c in K]),20,10,S,cap=cp))
P=load(["BTC_4h","ETH_4h"]);e,T,iv=turtle(P,120,60,S);print("연도별 BTC·ETH",(e.resample("YE").last().pct_change()*100).round(0).tolist(),"2018:",round((e[:"2018"].iloc[-1]-1)*100))
r=np.array([t[0] for t in T]);print("거래",len(r),"연속손실 최대",max(len(x) for x in "".join("1" if v<=0 else "0" for v in r).split("0")),"상위5 합",np.sort(r)[-5:],"평균보유일",np.mean([t[1] for t in T])/6)
for s in("BTC","ETH","SOL","XRP"):
    x=load([s+"_4h"]);hh,ll,N=prep(x,120,60);c=x["c"].values[:,0];print(s,"현재",c[-1],"20일고가",hh[-1,0],"10일저가",ll[-1,0])
P=load(["BTC_4h","ETH_4h"])
