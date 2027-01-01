from fut import *
import fut
D={};RR={};T0="2018-01-01"
for c in CL:
    a=pd.read_csv(B+f"adjusted_prices_csv/{c}.csv",index_col=0,parse_dates=True).iloc[:,0].dropna();a=a[a.index>="2017-06-01"];m=pd.read_csv(B+f"multiple_prices_csv/{c}.csv",index_col=0,parse_dates=True).PRICE.dropna();m=m[m.index>="2017-06-01"]
    a=a[~a.index.duplicated(keep="last")];m=m[~m.index.duplicated(keep="last")]
    h=a.groupby(a.index.ceil("h")).last();D[c]=h[h.index.hour.isin(range(14,22))];RR[c]=m.groupby(m.index.ceil("h")).last()
H=pd.DataFrame(D);H=H[H.index.dayofweek<5];bar=H.notna().groupby(H.index.year).mean().mean(axis=1);cov=H.groupby(H.index.normalize()).count().gt(0);cnt=H.groupby(H.index.normalize()).count().replace(0,np.nan);print("하루 평균 시간봉 수",cnt.groupby(cnt.index.year).mean().mean(axis=1).round(1).to_dict())
U=[c for c in H if cnt[c]["2018":].mean()>=4 and H[c].first_valid_index()<pd.Timestamp("2018-02-01")];print(len(U),U)
H=H[U];R1=pd.DataFrame(RR)[U].reindex(H.index,method="ffill").ffill().bfill()
g4=H.index.normalize()+pd.to_timedelta(np.where(H.index.hour<=17,17,21),unit="h")
F4=H.groupby(g4).last();R4=R1.groupby(g4).last();d=H.groupby(H.index.normalize()).last();Rd=R1.groupby(H.index.normalize()).last()
n=lambda X:X.ffill().diff().abs()["2018":].mean();rd=1
for nm,X,Q in(("1시간봉",H,R1),("반나절봉(4시간)",F4,R4),("일봉",d,Rd)):
    k=(n(X)/n(d)).median();print(nm,"봉 크기/일봉 %.2f"%k,len(X))
    for a,b in((20,10),(55,20),(100,50),(200,100)):
        for rk in(.001,.002):show(f"{nm} {a}/{b} 위험{rk:.1%}(일봉환산)",run(U,a,b,risk=rk*k,slip=.05/k,start=T0,A=X,R=Q))
    show(f"{nm} 55/20 비용 절반",run(U,55,20,risk=.001*k,slip=.025/k,start=T0,A=X,R=Q))
