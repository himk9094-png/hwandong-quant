import warnings;warnings.filterwarnings("ignore")
s=open("trade.py").read();exec(s[:s.index("M=S.reb_days")])
A.NS=[30];T=len(d);DT=pd.to_datetime(d)
def sub(e,a):e=e[e.index>=a];return (e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100
for mk in("P","Q",None):
    S.MKT=mk
    for f in("M","Q"):
        B=S.reb_days(d,f);dy=sorted({i+k for i in B for k in range(5) if i+k<T});RK=A.rank_days(m,F,[0,12],dy,True)
        for s_ in(0,12):
            for n,tp in((10,0),(10,.2),(20,0),(20,.2)):
                o=[];y=None
                for k in range(5):
                    D_=[i+k for i in B if i+k<T];x=S.simulate(m,F,s_,f,n,rebalance_days=D_,close_tp=tp,targets={i:RK[i,1][s_][:n] for i in D_},red=True);o.append([x["cagr"]*100,x["mdd"]*100,sub(x["curve"],"2021-01-01")])
                    if k==0:c=x["curve"];y=" ".join(f"{a%100}:{(c[c.index.year==a].iloc[-1]/c[c.index<f'{a}-01-01'].iloc[-1]-1)*100:.0f}" for a in range(2017,2027))
                o=np.array(o);print({"P":"코스피","Q":"코스닥",None:"전체"}[mk],f,{0:"초소형",12:"초소형+흑자"}[s_],n,tp,"첫날",o[0].round(1),"평균",o.mean(0).round(1),"최소연",o[:,0].min().round(1),y,flush=True)
S.MKT="P";i=len(d)-1;X=S.factors(m,F,i,risk=True);q=S.score(X,0).dropna().sort_values().index[:30];nm=m.get("names",{});print("지금 후보",len(X));print([(c,round(X.cap[c]/1e8)) for c in q]);print("20일 거래대금 중앙(억)",np.median(m["val20"].iloc[i][q[:20]])/1e8)
