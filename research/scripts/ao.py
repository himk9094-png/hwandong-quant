import json,glob,numpy as np,pandas as pd,warnings;warnings.filterwarnings("ignore")
B="ext/wonyotti-viewer/data/"
rd=lambda f:json.loads(open(f).read().split("=",1)[1].rstrip().rstrip(";"))
C=pd.DataFrame(np.vstack([np.array(rd(f)) for f in sorted(glob.glob(B+"c_*.js"))]),columns=list("tohlcv")).drop_duplicates("t").set_index("t").sort_index()
ix=np.arange(int(C.index[0]),int(C.index[-1])+60,60);C=C.reindex(ix);C["c"]=C.c.ffill()
for k in"ohl":C[k]=C[k].fillna(C.c)
C["v"]=C.v.fillna(0)
E=pd.DataFrame(rd(B+"episodes.js"),columns="id start end dir maxpos nent levels span rng nexit pnl liq taker ein eout lev bal ret fund fee".split());E=E[E.end.notna()];E["net"]=E.pnl+E.fund+E.fee;E["hold"]=(E.end-E.start)/60;E["y"]=pd.to_datetime(E.start,unit="s").dt.year
if __name__=="__main__":
    print(len(C),len(E),"순손익",E.net.sum().round(1));g=E.assign(w=E.net>0,mv=E.dir*(E.eout/E.ein-1)*100)
    f=lambda x:pd.Series(dict(n=len(x),승률=x.w.mean()*100,순손익=x.net.sum(),이익평균=x.mv[x.w].median(),손실평균=x.mv[~x.w].median(),손실하위5=x.mv.quantile(.05),보유분=x.hold.median(),이긴보유=x.hold[x.w].median(),진보유=x.hold[~x.w].median(),레버=x.lev.median(),분할주문=x.nent.median(),분할비율=(x.nent>1).mean()*100,롱=(x.dir>0).mean()*100,메이커=100-x.taker.mean()))
    print(g.groupby("y").apply(f).round(2).to_string());print(f(g).round(2).to_dict())
    print("분할 진입 수별");print(g.groupby([g.y>=2020,pd.cut(g.nent,[0,1,3,10,1e4])]).apply(lambda x:pd.Series(dict(n=len(x),승률=x.w.mean()*100,순=x.net.sum(),중앙=x.mv.median()))).round(2).to_string())
    print("보유시간별");print(g.groupby(pd.cut(g.hold,[-1,10,60,360,1440,1e6])).apply(lambda x:pd.Series(dict(n=len(x),승률=x.w.mean()*100,순=x.net.sum()))).round(1).to_string())
    # 진입 순간
    c,h,l,v=[C[k].values for k in"chlv"];t0=ix[0];R=pd.Series(c);n=len(c)
    F={}
    for nm,w in(("5분",5),("15분",15),("1시간",60),("4시간",240),("1일",1440),("3일",4320)):F["변화"+nm]=c/np.r_[np.full(w,np.nan),c[:-w]]-1
    H=pd.Series(h);Lw=pd.Series(l)
    for nm,w in(("1시간",60),("4시간",240),("1일",1440),("7일",10080)):
        a=H.rolling(w).max().values;b=Lw.rolling(w).min().values;F["위치"+nm]=(c-b)/np.where(a>b,a-b,np.nan)
    vv=pd.Series(v);F["거래량15분/1일"]=(vv.rolling(15).mean()/vv.rolling(1440).mean()).values;F["변동1시간/1일"]=((H.rolling(60).max()-Lw.rolling(60).min())/(H.rolling(1440).max()-Lw.rolling(1440).min())).values
    F=pd.DataFrame(F);k=((E.start.values-t0)//60).astype(int)-1;ok=(k>10081)&(k<n-1500);e=E[ok];k=k[ok];X=F.iloc[k].reset_index(drop=True);X["dir"]=e.dir.values;X["y"]=e.y.values
    rng=np.random.default_rng(1);z=np.clip(np.repeat(k,20)+rng.integers(-10080,10080,len(k)*20),10081,n-1500);Z=F.iloc[z]
    for lab,m in(("전체",X.y>0),("2018",X.y==2018),("2020~21",X.y>=2020)):
        q=pd.DataFrame({"롱 진입":X[m&(X.dir>0)][F.columns].median(),"숏 진입":X[m&(X.dir<0)][F.columns].median(),"아무때":Z[np.repeat(m.values,20)].median()});q.iloc[:6]*=100;print(lab,m.sum());print(q.round(2).to_string())
    # 사분위로 얼마나 치우쳤나
    for c_ in("변화15분","변화1시간","변화4시간","변화1일","위치1시간","위치4시간","위치1일","거래량15분/1일"):
        qs=np.nanquantile(Z[c_],[.2,.4,.6,.8]);b=lambda s:np.bincount(np.digitize(s.dropna(),qs),minlength=5)/len(s.dropna())*100;print(c_,"롱 5분위",b(X[X.dir>0][c_]).round(0),"숏",b(X[X.dir<0][c_]).round(0))
    print("진입 뒤 방향수익(%) 그의 진입 vs 같은 주 아무때 같은 방향")
    dz=np.repeat(e.dir.values,20)
    for lab,m in(("전체",e.y.values>0),("2018",e.y.values==2018),("2019",e.y.values==2019),("2020",e.y.values==2020),("2021",e.y.values==2021)):
        o=[]
        for w in(5,15,60,240,1440):
            a=e.dir.values[m]*(c[k[m]+1+w]/c[k[m]+1]-1)*100;b=(dz*(c[np.minimum(z+1+w,n-1)]/c[z+1]-1)*100)[np.repeat(m,20)];o.append("%d분 %+.3f/%+.3f(t%.1f)"%(w,a.mean(),b.mean(),(a.mean()-b.mean())/(a.std()/len(a)**.5)))
        print(lab,*o)
