import numpy as np,pandas as pd,sys,warnings;warnings.filterwarnings("ignore")
sys.path.insert(0,"../..")
from backtest import smallcap as S
Z=np.load("bk.npz",allow_pickle=True);H=np.load("hl.npz");d=[str(x) for x in Z["d"]];T=len(d);DT=pd.to_datetime(d);K=np.flatnonzero(Z["uni"].any(0));g=lambda k,z=Z:z[k][:,K]
ret,gap,val,v20,mc=[np.nan_to_num(g(k)).astype(np.float64) for k in("ret","gap","val","v20","mcap")];uni,tr,al,kp=g("uni"),g("tr"),g("al"),g("kp");hro,lro=np.nan_to_num(g("hro",H),nan=1.),np.nan_to_num(g("lro",H),nan=1.);ni=g("F_ni")
P=np.cumprod(1+ret,0);O=np.vstack([np.ones((1,len(K))),P[:-1]])*(1+gap);V=val/P;av=pd.DataFrame(V).shift(1).rolling(20,min_periods=15).mean().values;vr=np.where(av>0,V/np.maximum(av,1e-9),0);rng=hro/lro-1
sh=lambda a,n=1:np.vstack([np.zeros((n,a.shape[1]),a.dtype),a[:-n]])
st=next(i for i,x in enumerate(d) if x>="20161001");Y21=next(i for i,x in enumerate(d) if x>="2021");tax=np.array([S.sell_tax(x) for x in d]);ok=uni&tr
hi250=pd.DataFrame(P).rolling(250,60).max().values;lo250=pd.DataFrame(P).rolling(250,60).min().values;ra=P/hi250-1;cr=pd.DataFrame(np.where(uni,mc,np.nan)).rank(axis=1,pct=True).values
FW={}
def fwd(h):   # 다음날 시가 매수 → h거래일 뒤 종가. 폐지면 -100%
    if h in FW:return FW[h]
    r=np.full(P.shape,np.nan);n=T-h;a=P[h:]/np.maximum(O[1:n+1],1e-12)-1;dead=~al[h:];r[:n]=np.where(dead,-1.,a);r[:-1][~tr[1:]]=np.nan;r[T-h:]=np.nan;FW[h]=r;return r
HZ=(1,5,10,20,40,60,120)
def bench(h):   # 같은 날 유니버스 평균(시총 3등분별)
    r=fwd(h);b=np.full(r.shape,np.nan)
    for lo_,hi_ in((0,1/3),(1/3,2/3),(2/3,1.01)):
        m=ok&(cr>lo_)&(cr<=hi_);x=np.where(m,r,np.nan);a=np.nanmean(x,axis=1);b=np.where(m,a[:,None],b)
    return b
BN={h:bench(h) for h in HZ}
def line(nm,m):
    m=m&ok;m[:st]=False;o=[]
    for h in HZ:
        r=fwd(h);x=r-BN[h];q=m&np.isfinite(x);day=np.where(q.any(1))[0];e=np.array([x[i][q[i]].mean() for i in day]);nw=max(h,1);t=e.mean()/e.std()*len(e)**.5/nw**.5 if len(e)>30 else np.nan
        a,b=x[:Y21][q[:Y21]].mean()*100,x[Y21:][q[Y21:]].mean()*100;o.append("%d일 %+.2f(%+.1f/%+.1f)"%(h,x[q].mean()*100,a,b) if h!=20 else "%d일 %+.2f(%+.1f/%+.1f) t%.1f 총%+.2f 중앙%+.1f 승%.0f"%(h,x[q].mean()*100,a,b,t,r[q].mean()*100,np.median(r[q])*100,(r[q]>0).mean()*100))
    print("%-22s %6d건"%(nm,m[:T-1].sum())," ".join(o))
flat=np.abs(ret)<=.03
if __name__=="__main__":
    print("다음날 시가 매수 뒤, 같은 날 비슷한 크기 종목 평균보다 얼마나 더 벌었나(%p, 비용 전) (16~20 / 21~26)")
    sig=(vr>=3)&flat;line("영상 그대로 3배·±3%",sig)
    for k in(2,5,10,20):line(f"{k}배↑·±3%",(vr>=k)&flat)
    for r in(.01,.02,.05):line(f"3배↑·±{int(r*100)}%",(vr>=3)&(np.abs(ret)<=r))
    line("3배↑·+3~10%",(vr>=3)&(ret>.03)&(ret<=.1));line("3배↑·+10%↑",(vr>=3)&(ret>.1)&(ret<.29));line("3배↑·-3%↓",(vr>=3)&(ret<-.03));line("보통 거래량·±3%",(vr>.5)&(vr<1.5)&flat)
    c=pd.DataFrame(sig.astype(float)).rolling(20,1).sum().values
    line("한달 2번 이상",sig&(c>=2));line("한달 3번 이상",sig&(c>=3));line("장중폭도 5%안",sig&(rng<=.05));line("장중폭 10%↑(윗꼬리)",sig&(rng>.10))
    line("코스피",sig&kp);line("코스닥",sig&~kp);line("소형(하위1/3)",sig&(cr<=1/3));line("대형(상위1/3)",sig&(cr>2/3));line("52주고점 -10%안",sig&(ra>-.1));line("52주고점 -50%↓",sig&(ra<-.5));line("흑자",sig&(ni>0));line("그날 양봉쪽 0~+3%",sig&(ret>0));line("그날 -3~0%",sig&(ret<0))
    print("\n검색기를 돌린 날 기준('최근 한 달에 한 번이라도'), 매일 아무 때나 샀을 때");any_=c>=1;line("한달 안에 신호 있음",any_);line("한달 안에 신호 없음",c<1)
    print("하루 평균 검색되는 종목 수 %.0f개, 신호 당일만 %.1f개"%((any_&ok)[st:].sum(1).mean(),(sig&ok)[st:].sum(1).mean()))
