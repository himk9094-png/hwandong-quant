import io,contextlib,itertools
with contextlib.redirect_stdout(io.StringIO()):
    from panic import *
import cut as C
i0,i1=st,T-4;yy=(DT[i1]-DT[i0]).days/365.25;ya=(DT[Y21]-DT[i0]).days/365.25
def cand(m,score,n=30):
    m=m&ok&(v20>=1e9);c=np.full((T,n),-1,np.int32)
    for i in range(st,T):
        k=np.flatnonzero(m[i])
        if len(k):k=k[np.argsort(score[i,k])[:n]];c[i,:len(k)]=k
    return c
def go(c,slots,stop,tl,H,slip,ss):
    e,r=C.sim(c,C.gap,C.hi,C.lo,C.ret,C.tr,C.al,C.tax,i0,i1,slots,stop,tl,H,1,slip,ss,.00015);w=r[:,1]
    return (f(e[-1],yy),(e/np.maximum.accumulate(e)-1).min()*100,f(e[Y21-i0],ya),f(e[-1]/max(e[Y21-i0],1e-9),yy-ya),len(w)/yy,w.mean()*100,(w>0).mean()*100),e
B=lambda x:np.repeat(np.asarray(x)[:,None],len(K),1);a=R14<=30;P10=B(os_>=.1);P20=B(os_>=.2);rnd=np.random.default_rng(1).random(ret.shape)
SG={"RSI30 아무 때나":(a,R14),"RSI30 조용한 날(3%↓)":(a&B(os_<.03),R14),"급락10%+RSI 낮은순":(a&P10,R14),"급락10%+고점비 많이 빠진순":(a&P10,ra),"급락10%+흑자 RSI순":(a&P10&(ni>0),R14),"급락10%+흑자·ROE10↑ RSI순":(a&P10&(roe>=.1),R14),"급락10%+대형 RSI순":(a&P10&(cr>2/3),R14),"급락10%+저PBR순(흑자)":(a&P10&(ni>0),np.nan_to_num(pbr,nan=99)),"급락20%+RSI 낮은순":(a&P20,R14),"급락20%+고점비순":(a&P20,ra),"급락20%+흑자 RSI순":(a&P20&(ni>0),R14),"급락10%+무작위 종목":(P10,rnd),"급락10%+안 빠진 종목(RSI 높은순)":(P10&(R14>45),-R14)}
R=[];ER={}
for n,(m,s) in SG.items():
    c=cand(m,s)
    for (stop,tl),H,slots in itertools.product(((1.,1.),(.1,1.),(1.,.2),(.2,.2)),(5,10,20,40,60),(10,20)):
        z,e=go(c,slots,stop,tl,H,.001,.003);R.append((n,stop,tl,H,slots,*z));ER[(n,stop,tl,H,slots)]=e
R=pd.DataFrame(R,columns="신호 손절 추적 보유 칸 연 낙폭 앞 뒤 연건수 건당순 승률".split());R.to_pickle("panic2.pkl")
print("KODEX200 보유",[round(x,1) for x in S4(E["KODEX200"][2])]);print(R.groupby("신호",sort=False).agg(개수=("연","size"),플러스=("연",lambda s:(s>0).sum()),중앙연=("연","median"),중앙낙폭=("낙폭","median"),앞중앙=("앞","median"),뒤중앙=("뒤","median"),최고=("연","max"),건당=("건당순","median"),승률=("승률","median")).round(1).to_string())
z=R[R.신호.str.startswith("급락")&~R.신호.str.contains("무작위|안 빠진")];print("\n상위 10");print(z.sort_values("연",ascending=False).head(10).round(1).to_string(index=False));print("\n2020까지 상위 10 → 이후");print(z.sort_values("앞",ascending=False).head(10).round(1).to_string(index=False));print("앞뒤 모두 KODEX200 초과",((z.앞>12.9)&(z.뒤>15.1)).sum(),"/",len(z))
best=z.sort_values("연",ascending=False).iloc[0];m,s=SG[best.신호];c=cand(m,s);print("\n최고 규칙 밀림별",best.to_dict());print([tuple(round(x) for x in go(c,int(best.칸),best.손절,best.추적,int(best.보유),a_,b_)[0][:4]) for a_,b_ in((.0005,.001),(.001,.003),(.0025,.005),(.005,.01))]);e=ER[(best.신호,best.손절,best.추적,best.보유,best.칸)];rr=np.r_[0,e[1:]/e[:-1]-1];yv=DT[i0:i1+1].year.values;print("연도별",{int(y):round((np.prod(1+rr[yv==y])-1)*100) for y in np.unique(yv)})
print("\n== 3.2배 종목 사기");q=(cr<=.3)&(qt_:=pd.DataFrame(np.where(ok,rng20,np.nan)).rank(axis=1,pct=True).values>=.9)
for nm,sc in(("출렁임 큰 순",-rng20),("무작위",rnd)):
    c=cand(q,sc);o=[]
    for (stop,tl),H in itertools.product(((1.,1.),(.05,1.),(.1,.2),(.2,.2),(1.,.3)),(5,10,20,40)):o.append(go(c,10,stop,tl,H,.001,.003)[0])
    o=np.array(o);print(nm,"규칙",len(o),"플러스",(o[:,0]>0).sum(),"최고 연 %.0f 낙폭 %.0f"%tuple(o[o[:,0].argmax(),:2]),"중앙 %.0f"%np.median(o[:,0]))
