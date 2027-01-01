import pickle,pandas as pd,numpy as np
R=pickle.load(open("alt.pkl","rb"));N={0:'초소형',12:'초소형흑자',1:'소형저PBR',2:'파마LSV',3:'슈퍼가치',4:'신마법',5:'F스코어',6:'슈퍼퀄',7:'짬뽕'}
d=pd.DataFrame([(*a[:6],*r) for a,r in R],columns="b mode s f n tp cagr mdd h1 h2 y23 y26 cost".split());d["s"]=d.s.map(N)
d["min"]=d[["h1","h2"]].min(axis=1)
pd.set_option("display.width",200);F=lambda x:"%.1f"%x
u=d[~((d.b=="S")&(d["mode"]=="abs"))]
print("== 사용자 설정: 매주 10종목 +10%");print(d[(d.f=="W")&(d.n==10)&(d.tp==.1)].sort_values(["b","mode","h2"],ascending=[1,1,0]).to_string(index=False,float_format=F))
print("== 두 구간 최솟값 상위(순위기준)");print(u.sort_values("min",ascending=False).head(15).to_string(index=False,float_format=F))
print("== S abs 상위");print(d[(d.b=="S")&(d["mode"]=="abs")].sort_values("min",ascending=False).head(8).to_string(index=False,float_format=F))
print("== 주기·익절 평균");print(u.groupby(["b","f","tp"])[["cagr","mdd","h1","h2","y23","y26","cost"]].mean().to_string(float_format=F))
print("전략 평균");print(u.groupby(["b","s"])[["cagr","mdd","h1","h2","y23","y26"]].mean().to_string(float_format=F))
print("앞기간 1등의 뒷기간 성적");print(u.sort_values("h1",ascending=False).head(8).to_string(index=False,float_format=F)); print("상관 h1,h2",u.h1.corr(u.h2))
