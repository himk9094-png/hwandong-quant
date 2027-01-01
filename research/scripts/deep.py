import warnings;warnings.filterwarnings("ignore")
import pickle,numpy as np,pandas as pd
s=open("cond5.py").read().replace("m5kr/d.pkl","m5kr/d.pkl")
X=pd.read_pickle("m5kr/c.pkl");X=X[X["다음시가"].abs()<.31]
q=X["패턴"].str.startswith("깃발")&(X["시각"].astype(int)<=1000)&(X["시장"]>.01);g=X[q]
nm=pd.read_parquet("../../store/krx/2026.parquet",columns=["date","code","name","open","close"]).astype({"date":str,"code":str,"name":str});N=dict(zip(nm.code,nm.name))
z=g.sort_values(["d","i","t"]).drop_duplicates(["d","t"]).groupby("d").head(5)
print("신호",len(g),"매수",len(z),"날",z.d.nunique());t=z.groupby("d").agg(건=("t","size"),평균=("다음시가","mean"),계좌=("다음시가",lambda x:(x-.0043).sum()/5),시장=("시장","mean"));print((t.assign(평균=t["평균"]*100,계좌=t["계좌"]*100,시장=t["시장"]*100)).round(2).to_string())
w=z.assign(name=z.t.map(N)).nlargest(10,"다음시가")[["d","name","시각","다음시가","무손절종가"]];w[["다음시가","무손절종가"]]*=100;print(w.round(1).to_string(index=False))
# 다음날 시가 자료 확인
O={(a,b):c for a,b,c in zip(nm.date,nm.code,nm.open)};R=pickle.load(open("m5kr/d.pkl","rb"))[0];e=[]
for r in z.itertuples():
    x=R[r.t];a=x[x.index.strftime("%Y%m%d")>r.d]
    if len(a):
        dn=a.index[0].strftime("%Y%m%d");k=O.get((dn,r.t))
        if k:e.append(a.open.iloc[0]/k-1)
print("야후 다음날 시가 vs 거래소 시가: 최대차 %.2f%%, 1%%넘게 다른 건 %d/%d"%(np.max(np.abs(e))*100,(np.abs(e)>.01).sum(),len(e)))
# 날짜 단위 부트스트랩
a=t["계좌"].values;full=np.r_[a,np.zeros(53-len(a))];rng=np.random.default_rng(1);b=[np.prod(1+rng.choice(full,53))-1 for _ in range(20000)];print("전체 53일 수익 %.1f%%, 부트스트랩 5~95%%: %.1f ~ %.1f, 손실 확률 %.0f%%"%((np.prod(1+full)-1)*100,*(np.percentile(b,[5,95])*100),(np.array(b)<0).mean()*100))
o=np.sort(a)[::-1];print("좋은 날 빼기:",[(k,round((np.prod(1+o[k:])-1)*100,1)) for k in(0,1,2,3,5)])
