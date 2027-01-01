from turtle_ import *
KR=["069500","229200","091160","091170","117700","091180","102970","305720"];AL=KR+["133690","143850","132030","144600","130680","148070","261240","114800","251340","101280","192090"]
TX=set(AL)-set(KR)
for nm,U in(("한국지수·업종 8개",KR),("자산전체 19개",AL)):
    P=load(U);print(nm,"[~20 / 21~24 / 25~]")
    for a,b in((10,5),(20,10),(55,20)):
        for md in("장중","종가"):
            for rk in(.01,.02):show(f"  터틀 {a}/{b} {md} 위험{rk:.0%}",turtle(P,a,b,"2016-10-01",risk=rk,taxed=TX,mode=md))
    show("  터틀 20/10 장중 비용0.2%",turtle(P,20,10,"2016-10-01",cost=.002,taxed=TX));show("  터틀 55/20 장중 비용0.2%",turtle(P,55,20,"2016-10-01",cost=.002,taxed=TX))
K=["BTC","ETH","SOL","XRP"]
for iv,S in(("1d",((10,5),(20,10),(55,20))),("4h",((20,10),(55,20),(120,60)))):
    P=load([f"{c}_{iv}" for c in K]);print("코인4종",iv,"2018~ [~20 / 21~24 / 25~]")
    c=P["c"][P["ix"]>="2018-01-01"].copy();h=(c/c.bfill().iloc[0]).ffill().fillna(1).mean(axis=1);h.index=P["ix"][P["ix"]>="2018-01-01"];show("  4종 나눠 보유",(h,[(0.,1)],1))
    for a,b in S:
        for md in("장중","종가"):
            for rk in(.01,.02):show(f"  터틀 {a}/{b} {md} 위험{rk:.0%}",turtle(P,a,b,"2018-01-01",risk=rk,mode=md))
    a,b=S[1];show(f"  터틀 {a}/{b} 장중 비용0.2%",turtle(P,a,b,"2018-01-01",cost=.002))
    for s in K:show(f"  {s}만 {a}/{b} 장중",turtle(load([f"{s}_{iv}"]),a,b,"2018-01-01",cap=1.,risk=.02))
