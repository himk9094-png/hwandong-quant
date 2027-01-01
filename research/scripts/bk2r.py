import pandas as pd
pd.set_option("display.width",250);pd.set_option("display.max_rows",200);pd.set_option("display.unicode.east_asian_width",True)
R=pd.read_pickle("bk2.pkl");print(len(R),"행, 조합",len(R)//3)
for (m,s),x in R.groupby(["방식","슬립"]):
    print(m,"편도슬립",s,"조합",len(x),"| 전체 플러스",(x.연>0).sum(),"| 12.9% 초과",(x.연>12.9).sum(),"| 전·후반 둘다 플러스",((x.전>0)&(x.후>0)).sum(),"| 둘다 10%↑",((x.전>10)&(x.후>10)).sum(),"| 중앙값 %.1f"%x.연.median())
for s in(0.,.0005,.001):
    x=R[R.슬립==s].sort_values("전",ascending=False).head(15);print("\n== ~2020 성적순 상위 15, 슬립",s);print(x.round(2).to_string(index=False))
    x=R[(R.슬립==s)&(R.전>5)&(R.후>5)].sort_values("연",ascending=False).head(12);print("-- 둘 다 5%↑");print(x.round(2).to_string(index=False))
