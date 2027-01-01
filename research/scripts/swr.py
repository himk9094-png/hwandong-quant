import pandas as pd,sys
pd.set_option("display.width",230);R=pd.read_pickle("sw.pkl");c=R.select_dtypes("number").columns
print(len(R),"플러스",(R["연"]>0).mean(),">14.1",(R["연"]>14.1).sum())
print(R.sort_values("연",ascending=False).head(30).round(1).to_string())
for b in("소형","대형"):
    q=R[R["풀"].str.startswith(b)];print(b);print(q.pivot_table(index="신호",columns="청산",values="연",aggfunc="median").round(1).to_string());print(q.pivot_table(index="풀",columns="청산",values="연",aggfunc="median").round(1).to_string());print(q[q["신호"]=="신호없음"].pivot_table(index="풀",columns="청산",values="연").round(1).to_string())
    t=q.sort_values("~20",ascending=False).head(10);print("20년까지 상위10 → 21~",t["21~"].mean().round(1));print(t.round(1).to_string())
base=R[R["신호"]=="신호없음"].set_index(["풀","청산"])["연"];x=R[R["신호"]!="신호없음"];print("신호가 무신호 이긴 비율",(x["연"].values>base.reindex(pd.MultiIndex.from_frame(x[["풀","청산"]])).values).mean());x=x.assign(w=x["연"].values-base.reindex(pd.MultiIndex.from_frame(x[["풀","청산"]])).values);print(x.groupby("신호").w.agg(["median",lambda v:(v>0).mean()]).round(2).to_string())
