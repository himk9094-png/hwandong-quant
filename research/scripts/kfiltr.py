import pandas as pd
pd.set_option("display.width",220);X=pd.read_pickle("kfilt.pkl")
for (s,n,t),g in X.groupby(["전략","종목","익절"]):
    b=g[g["거름망"]=="거름망 없음"].iloc[0];g=g.assign(d첫=g["첫날연"]-b["첫날연"],d평=g["평균연"]-b["평균연"],d21=g["평균21"]-b["평균21"]);print("==",s,n,t);print(g.drop(columns=["전략","종목","익절"]).round(1).to_string(index=False))
b=X[X["거름망"]=="거름망 없음"].set_index(["전략","종목","익절"]);X=X.join(b[["평균연","평균낙폭","평균21","첫날연"]],on=["전략","종목","익절"],rsuffix="_b");X["d"]=X["평균연"]-X["평균연_b"];X["d21"]=X["평균21"]-X["평균21_b"];X["dm"]=X["평균낙폭"]-X["평균낙폭_b"];X["df"]=X["첫날연"]-X["첫날연_b"]
print(X.groupby(["거름망"]).agg(평균개선=("d","mean"),최소=("d","min"),좋아진수=("d",lambda v:(v>0).sum()),낙폭개선=("dm","mean"),개선21=("d21","mean"),첫날개선=("df","mean")).sort_values("평균개선",ascending=False).round(2).to_string());print(X.pivot_table(index="거름망",columns="전략",values=["d","d21","dm"]).round(2).to_string())
