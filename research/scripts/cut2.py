import runpy,sys,types
import numpy as np,pandas as pd,itertools
import cut as C0
from cut import *
Y=C0.Y.merge(pd.read_pickle("pred4.pkl")[["i","k","p_20일추적","p_40일추적"]],on=["i","k"]);C0.Y=Y
rs=np.random.default_rng(3);Y["p_무작위"]=rs.random(len(Y))
def go(col,slots,stop,tl,H,en,slip,ss,n=30,liq=1e9,ret_=False):
    k=(col,n,liq)
    if k not in cache:cache[k]=cand("p_"+col,n,liq)
    eq,r=sim(cache[k],gap,hi,lo,ret,tr,al,tax,i0,i1,slots,stop,tl if tl else 1.,H,en,slip,ss,.00015);return (st(eq),r,eq) if ret_ else (st(eq),r)
cache={}
k2=pd.read_pickle("etf/069500.pkl");k2.index=pd.to_datetime(k2.index);b=k2.c.reindex(DT[i0:i1+1]).ffill().values;b=b/b[0];print("KODEX200 보유 같은 기간 연 %.1f 낙폭 %.0f 앞 %.1f 뒤 %.1f"%st(b))
R=[]
for col in("10일추적","20일추적","40일추적","급등","무작위"):
    for stop,tl,H,en in itertools.product((.03,.05,.08,.12,1.),(None,.1,.2),(5,10,20,40,60),(0,1)):
        s,r=go(col,10,stop,tl,H,en,.001,.003);w=r[:,1];R.append((col,stop*100,(tl or np.nan)*100,H,"종가" if en==0 else "다음시가",*s,len(w)/yrs,w.mean()*100,(w>0).mean()*100,w[w>0].mean()*100,w[w<=0].mean()*100))
R=pd.DataFrame(R,columns="예측 손절 추적 최대일 진입 연 낙폭 앞 뒤 연건수 건당순 승률 이긴평균 진평균".split());R.to_pickle("cut2.pkl");pd.set_option("display.width",220);pd.set_option("display.unicode.east_asian_width",True)
print(R.groupby("예측").agg(개수=("연","size"),플러스=("연",lambda s:(s>0).sum()),중앙=("연","median"),앞중앙=("앞","median"),뒤중앙=("뒤","median"),낙폭중앙=("낙폭","median"),최고=("연","max")).round(1).to_string())
for col in("10일추적","20일추적","40일추적"):
    z=R[(R.예측==col)&R.추적.isna()];print("\n[%s] 추적 없음, 손절(100=없음)×최대일 연수익 (종가·다음시가 평균)"%col);print(z.pivot_table(index="손절",columns="최대일",values="연").round(0).to_string());print(z.pivot_table(index="손절",columns="최대일",values="뒤").round(0).to_string())
print("\n2021까지 상위 12 → 이후");print(R[R.예측!="무작위"].sort_values("앞",ascending=False).head(12).round(1).to_string(index=False));print("\n앞뒤 모두 10%↑");print(R[(R.앞>10)&(R.뒤>10)].sort_values("연",ascending=False).head(15).round(1).to_string(index=False))
print("\n밀림별(한쪽/손절): 규칙 고정")
for col,stop,tl,H in(("10일추적",.08,None,10),("10일추적",.05,None,10),("20일추적",.08,.2,20),("20일추적",.08,None,20),("40일추적",.1,.25,40),("40일추적",.12,None,40)):
    print("%s 손절%d 추적%s %d일"%(col,stop*100,tl,H)," | ".join("%.2f%%/%.1f%%: %s"%(a*100,b_*100,"%.0f/%.0f(앞%.0f 뒤%.0f)"%go(col,10,stop,tl,H,1,a,b_)[0]) for a,b_ in((.0005,.001),(.001,.003),(.0025,.005),(.005,.01)))," | 20칸 %.0f/%.0f(앞%.0f 뒤%.0f)"%go(col,20,stop,tl,H,1,.0025,.005)[0]," 대금50억↑ %.0f/%.0f(앞%.0f 뒤%.0f)"%go(col,10,stop,tl,H,1,.0025,.005,30,5e9)[0])
