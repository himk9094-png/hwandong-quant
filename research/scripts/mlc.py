import io,contextlib
import warnings;warnings.filterwarnings("ignore")
from combo import *
import combo3 as C3
Z=np.load("bk.npz",allow_pickle=True);K=np.flatnonzero(Z["uni"].any(0));code=np.array([str(x) for x in Z["c"]])[K]
def mat(df,col):
    A_=np.full((T,len(kc)),np.nan,np.float32);k2=np.array([ci.get(c,-1) for c in code]);j=k2[df.k.values];o=j>=0;A_[df.i.values[o],j[o]]=df[col].values[o];return A_
Y3=pd.read_pickle("pred3.pkl");Y2=pd.read_pickle("pred2_0.12.pkl");p10=mat(Y3,"p_10일추적");pn=mat(Y2,"p")
def r3(mode,k):
    rd=[i+k for i in Mo if i+k<T and d[i]>="20180201"];t={}
    for i in rd:
        L_=[c for c in RK[i,1][6] if not TO[i-1,ci[c]]>.03][:60]
        if mode=="많이빠진순":L_=sorted(L_,key=lambda c:ra_[i-1,ci[c]])
        elif mode in("10일예측순","밤예측순"):M_=p10 if mode[0]=="1" else pn;L_=sorted(L_,key=lambda c:-np.nan_to_num(M_[i-1,ci[c]],nan=-9))
        elif mode=="둘다":a=pd.Series([ra_[i-1,ci[c]] for c in L_]).rank().values;b=pd.Series([-np.nan_to_num(p10[i-1,ci[c]],nan=-9) for c in L_]).rank().values;L_=[L_[j] for j in np.argsort(a+b)]
        t[i]=L_[:20]
    x=S.simulate2(m,F,6,"M",20,rebalance_days=rd,close_tp=.2,targets=t,red=True,winter=True);e=x["curve"];return e.pct_change().fillna(e.iloc[0]-1),pd.Series(x["inv_"],e.index)
w0="2018-02-05"
def s_(r):r=r[w0:"2026-12-21"];e=(1+r).cumprod();q=lambda x:((1+x).prod()**(365.25/(x.index[-1]-x.index[0]).days)-1)*100;return "%.1f/%.0f (~20 %.1f, 21~ %.1f)"%(q(r),(e/e.cummax()-1).min()*100,q(r[:"2020"]),q(r["2021":]))
print("2018-02 이후 같은 기간 | KODEX200",s_(C3.SL["KODEX200"]));D={}
for md in("순위대로","많이빠진순","10일예측순","밤예측순","둘다"):
    z=[r3(md,k) for k in(0,2,4)];D[md]=z;print("강화SQ 고르는 순서:",md,s_(pd.concat([a for a,_ in z],axis=1).fillna(0).mean(1)),flush=True)
# 예측 전략을 노는 돈에
Y2["tax"]=np.array([S.sell_tax(x) for x in d])[np.minimum(Y2.i+Y2.w.clip(1,5),T-1)];z=Y2[(Y2.v20>=1e9)];z=z[z.groupby("i").p.rank(ascending=False,method="first")<=10];ds=pd.to_datetime(d)
ov={s:((z.r-z.tax-.0003-2*s).groupby(z.i).mean()) for s in(.0005,.001)}
def ser(x):y=pd.Series(0.,ds);y.iloc[np.minimum(x.index.values+1,T-1)]=x.values;return y
import cut as C
Yc=Y3.copy();cc=C.cand("p_10일추적",30);i0,i1=int(Y3.i.min()),int(Y3.i.max());e,_=C.sim(cc,C.gap,C.hi,C.lo,C.ret,C.tr,C.al,C.tax,i0,i1,10,.08,.2,10,1,.0025,.005,.00015);t10=pd.Series(np.r_[0,e[1:]/e[:-1]-1],ds[i0:i1+1])
a=pd.concat([x for x,_ in D["많이빠진순"]],axis=1).fillna(0).mean(1);iv=pd.concat([x for _,x in D["많이빠진순"]],axis=1).fillna(0).mean(1);cs=(1-iv).shift().fillna(1)
for nm,y in {"현금":0*a,"KODEX200":C3.SL["KODEX200"],"낮밤":C3.SL["낮밤"],"밤예측(밀림0.05%)":ser(ov[.0005]),"밤예측(밀림0.1%)":ser(ov[.001]),"손절형 10일예측":t10,"급락":C3.SL["급락"]}.items():y=y.reindex(a.index).fillna(0);print("강화SQ + 노는 돈:",nm,s_(a+cs*y),"| 단독",s_(y))
