import pandas as pd,numpy as np
pd.set_option("display.width",220);R=pd.read_pickle("opt.pkl");X=R[R["점수"].isin([2,3])&R["순위"].isin([20,30])]
G=X.groupby(["신호","MA","익절","보유","종목"])[["연","낙폭","전","후","후낙폭","건수"]].mean();tp=[.15,.2,.25,.3,.4];mx=[60,90,120,180,250];o=[]
for k in G.index:
    a,b=tp.index(k[2]),mx.index(k[3]);nb=[(k[0],k[1],t,h,k[4]) for t in tp[max(0,a-1):a+2] for h in mx[max(0,b-1):b+2]];o.append([*k,*G.loc[nb].mean()])
Z=pd.DataFrame(o,columns=["신호","MA","익절","보유","종목"]+list(G.columns));Z.to_pickle("plat.pkl")
for n in(10,20):
    z=Z[Z["종목"]==n];print(n,"종목 · 주변 평균, 20년까지 상위");print(z.nlargest(8,"전").round(1).to_string(index=False));print("전체기간 상위");print(z.nlargest(8,"연").round(1).to_string(index=False));print("순위상관",round(z["전"].corr(z["후"],method="spearman"),2))
