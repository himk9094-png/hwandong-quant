import warnings;warnings.filterwarnings("ignore")
import pickle,numpy as np,pandas as pd
pd.set_option("display.width",230);CO=.0043
R,S,D=pickle.load(open("m5kr/d2.pkl","rb"));H,E=pickle.load(open("m5kr/h.pkl","rb"));Eh=set(zip(E.date,E.code));Es=set().union(*S.values())
def bench(src,El,mins):   # 후보 종목을 매 봉마다 패턴 없이 샀을 때
    al=sorted({x for z in list(src.values())[:60] for x in z.index.strftime("%Y%m%d").unique()});prv=dict(zip(al[1:],al));nx=dict(zip(al,al[1:]));r=[]
    for t,z in src.items():
        z=z[(z.index.hour<15)&(z.index.hour>=9)]
        if mins==15:z=z.groupby(z.index.floor("15min")).agg(open=("open","first"),close=("close","last"))
        dd=z.index.strftime("%Y%m%d").values;hm=z.index.strftime("%H%M").values.astype(int);o,c=z.open.values,z.close.values;f=pd.Series(o,dd);f=f[~f.index.duplicated()];ok=np.array([(prv.get(a),t) in El for a in dd]);ok[-1]=False;i=np.flatnonzero(ok)
        i=i[dd[i]==dd[i+1]];n=np.array([f.get(nx.get(a),np.nan) for a in dd[i]]);x=n/o[i+1]-1;r.append(pd.DataFrame({"d":dd[i],"시각":hm[i],"up":c[i]/f.loc[dd[i]].values-1,"x":x}))
    B=pd.concat(r);B=B[B.x.abs()<.31];B["g"]=pd.cut(B.up,[-1,-.03,0,.03,.07,1],labels=False);return B
def acc(g,ds,n=5,key="i"):
    e=np.zeros(len(ds));ix={a:i for i,a in enumerate(ds)}
    for a,z in g.groupby("d"):e[ix[a]]=(z.sort_values([key,"t"]).drop_duplicates("t").head(n)["다음시가"]-CO).sum()/n
    c=np.cumprod(1+e);return (c[-1]-1)*100,(c[-1]**(245/len(ds))-1)*100,(c/np.maximum.accumulate(c)-1).min()*100
OUT={}
for mins,src,El in((60,H,Eh),(15,R,Es),(5,R,Es)):
    X=pd.read_pickle(f"m5kr/many{mins}.pkl");B=bench(src,El,mins);ds=sorted(set(X.d)|set(B.d));ds=[a for a in ds if a>=X.d.min()];mid=ds[len(ds)//2]
    X["g"]=pd.cut(X["시가대비"],[-1,-.03,0,.03,.07,1],labels=False);m=B.groupby(["d","시각","g"]).x.mean().rename("bg");m1=B.groupby(["d","시각"]).x.mean().rename("b1");X=X.join(m1,on=["d","시각"]).join(m,on=["d","시각","g"]);X["ex"]=X["다음시가"]-X.b1;X["ex2"]=X["다음시가"]-X.bg
    print("########",mins,"분봉",ds[0],ds[-1],len(ds),"일, 신호",len(X),"| 패턴없이 아무때나 %+.2f%%"%(B.x.mean()*100));o=[]
    for p,g in [("모든 패턴 평균",X)]+list(X.groupby("패턴")):
        dm=g.groupby("d").ex2.mean();mk=g[g["시장"]>.01];o.append([p,len(g),g["다음시가"].mean()*100,(g["다음시가"].mean()-CO)*100,(g["다음시가"]>CO).mean()*100,g["당일종가"].mean()*100,g.ex.mean()*100,g.ex2.mean()*100,dm.mean()/dm.std()*len(dm)**.5,g[g.d<mid].ex2.mean()*100,g[g.d>=mid].ex2.mean()*100,*acc(g,ds),mk["다음시가"].mean()*100,mk.ex2.mean()*100,acc(mk,ds)[1]])
    T=pd.DataFrame(o,columns="패턴 건 다음시가 비용뒤 승률 당일 초과 초과(비슷한종목) t 전반초과 후반초과 기간 연 낙폭 강세장평균 강세장초과 강세장연".split());print(T.round(2).sort_values("다음시가",ascending=False).to_string(index=False));OUT[mins]=T.set_index("패턴")
    k=T[T["패턴"]!="모든 패턴 평균"];print("비용 넘은 패턴",(k["비용뒤"]>0).sum(),"/",len(k),"초과 플러스",(k["초과(비슷한종목)"]>0).sum(),"전후반 모두 초과+",((k["전반초과"]>0)&(k["후반초과"]>0)).sum(),"t>2:",(k.t>2).sum(),"t<-2:",(k.t<-2).sum(),"전후 상관 %.2f"%k["전반초과"].corr(k["후반초과"]))
    # 겹침: 같은 종목·날짜에 같은 봉(±2봉) 안에서 겹친 패턴 수
    Y=X.sort_values(["d","t","i"]);cnt=[];
    for _,z in Y.groupby(["d","t"],sort=False):
        i=z.i.values;pp=z["패턴"].values;cnt+= [len(set(pp[(i<=a)&(i>=a-(1 if mins==60 else 2))])) for a in i]
    Y["겹침"]=np.minimum(cnt,5);q=Y.drop_duplicates(["d","t","i"],keep="last");print("겹친 개수별:",[(int(a),len(z),round(z["다음시가"].mean()*100,2),round(z.ex2.mean()*100,2)) for a,z in q.groupby("겹침")])
    if mins==60:
        # 전부 조합: 2025-06까지로 학습 → 이후 채점
        from sklearn.ensemble import HistGradientBoostingRegressor as G;from sklearn.linear_model import Ridge
        W=q.set_index(["d","t","i"])[["다음시가","시가대비","시장","시각","ex2"]];P=pd.crosstab([Y.d,Y.t,Y.i],Y["패턴"]).clip(upper=1).reindex(W.index).fillna(0);cut="20250701";tr=W.index.get_level_values(0)<cut
        for nm,A,mod in(("패턴만",P,Ridge(50)),("패턴만(트리)",P,G(max_depth=3,max_iter=80,learning_rate=.05)),("패턴+시장+시각+등락",pd.concat([P,W[["시가대비","시장","시각"]]],axis=1).fillna(0),G(max_depth=3,max_iter=80,learning_rate=.05)),("패턴 없이 시장+시각+등락",W[["시가대비","시장","시각"]].fillna(0),G(max_depth=3,max_iter=80,learning_rate=.05))):
            mod.fit(A[tr].values,W["다음시가"][tr].values);f=pd.Series(mod.predict(A[~tr].values),W.index[~tr]);w=W[~tr];th=f.quantile(.9);s_=w[f>=th];r=s_.reset_index().rename(columns={"level_0":"d"});r["key"]=-f[f>=th].values;dt=[a for a in ds if a>=cut];print("조합모델",nm,"예측-실제 상관 %.3f"%f.corr(w["다음시가"]),"상위10%% %d건 평균 %+.2f%% 전체 %+.2f%% 비용뒤계좌 연%+.1f 낙%.0f"%(len(s_),s_["다음시가"].mean()*100,w["다음시가"].mean()*100,*acc(r,dt,key="key")[1:]))
        X["yr"]=X.d.str[:4];print((X.pivot_table(index="패턴",columns="yr",values="ex2")*100).round(2).to_string())
pickle.dump(OUT,open("m5kr/judge.pkl","wb"))
