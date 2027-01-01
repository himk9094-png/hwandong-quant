import pickle,pandas as pd,numpy as np
from new2 import NM
R=pickle.load(open("new2.pkl","rb"))
d=pd.DataFrame([(*a[:6],*r) for a,r,_ in R],columns="b s f n tp k cagr mdd h1 h2 y23 y26 cost".split())
g=d.groupby(["b","s","f","tp"])[["cagr","mdd","h1","h2","y23","y26","cost"]].mean().reset_index()
g["h2lo"]=d.groupby(["b","s","f","tp"]).h2.min().values
g["min"]=g[["h1","h2"]].min(axis=1);g["nm"]=g.s.map(NM);pd.set_option("display.width",220);F=lambda x:"%.1f"%x
c="b nm f tp cagr mdd h1 h2 h2lo y23 y26 cost min".split()
print(g.sort_values("min",ascending=False)[c].head(25).to_string(index=False,float_format=F))
print("== 전략별: 구간 최고가 아닌 분기·매월 전체 평균");q=g[g.f!="W"].groupby(["b","nm"])[["cagr","mdd","h1","h2","y23","y26"]].mean()
print(q.sort_values(["b","h2"],ascending=[1,0]).to_string(float_format=F))
print("== 매주+10%");print(g[(g.f=="W")&(g.tp==.1)].sort_values("cagr",ascending=False)[c].head(8).to_string(index=False,float_format=F))
