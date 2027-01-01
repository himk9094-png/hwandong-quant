s=open("allin.py").read();a=s.index("    # 2) 전부 결합");b=s.index("    DT_=pd.to_datetime(d)");body="\n".join(x[4:] for x in s[a:b].split("\n"))
head=s[:s.index('if __name__=="__main__":')];exec(head);DT_=pd.to_datetime(d);exec(body)
k2=pd.read_pickle("etf/069500.pkl").c;k2.index=pd.to_datetime(k2.index);
def q(x):x=x.dropna();y=(x.index[-1]-x.index[0]).days/365.25;return round(((x.iloc[-1]/x.iloc[0])**(1/y)-1)*100,1),round((x/x.cummax()-1).min()*100)
print("KODEX200 2019~",q(k2["2019-01-02":]),"2021~",q(k2["2021-01-04":]))
h=60;y=F[h][i,k];ok=np.isfinite(y);yc=np.clip(y,-.5,1.)
for nm in("퀀트+지표+시장","전부(퀀트+패턴+지표+시장)"):
    A_=np.column_stack(S_[nm]);Z_=[]
    for sd in range(5):
        P_=np.full(C_.shape,np.nan);r=np.random.default_rng(sd)
        for Y in range(2019,2027):
            s0=np.flatnonzero(yr==Y)[0];tr=np.flatnonzero(ok&(i<s0-h-2));dd=r.permutation(np.unique(i[tr]));dd=set(dd[:len(dd)//3]);tr=tr[np.isin(i[tr],list(dd))];te=yr[i]==Y;P_[i[te],k[te]]=G(max_depth=4,max_iter=120,learning_rate=.05,min_samples_leaf=500,l2_regularization=1.).fit(A_[tr],yc[tr]).predict(A_[te])
        th=np.array([np.quantile(w,.95) if len(w:=P_[t_][np.isfinite(P_[t_])])>20 else np.inf for t_ in range(n)]);v=port(P_,th,h);v2=port(P_,th,h,20);Z_.append([v[4],v[5],v[6],v2[4],v2[5],v2[6]])
    Z_=np.array(Z_);print(nm,"추적매도 10종목 연/낙/21~, 20종목",Z_.mean(0).round(1),"10종목 연 범위",Z_[:,0].round(1),"20종목",Z_[:,3].round(1),flush=True)
