import warnings;warnings.filterwarnings("ignore")
import numpy as np,pandas as pd,gc,sys
sys.path.insert(0,"../..")
from backtest import smallcap as S
Z=np.load("bk.npz",allow_pickle=True);d=[str(x) for x in Z["d"]];T=len(d);DT=pd.to_datetime(d)
K_=np.flatnonzero(Z["uni"].any(0));g=lambda k:Z[k][:,K_]
ret,gap,intra,mcap,v20,val=[g(k) for k in("ret","gap","intra","mcap","v20","val")];uni=g("uni");tr=g("tr");al=g("al");kp=(Z["kp"][:,K_] if Z["kp"].ndim==2 else np.repeat(Z["kp"][None,K_],T,0))
TX=np.array([S.sell_tax(x) for x in d],dtype=np.float32);st=next(i for i,x in enumerate(d) if x>="20160401");Y21=next(i for i,x in enumerate(d) if x>="2021")
sh=lambda a,n=1:a if n==0 else np.vstack([np.repeat(a[:1],n,0),a[:-n]])
F={k[2:]:Z[k][:,K_] for k in Z.files if k.startswith("F_") and k!="F_period"}
ni,op,rev,eq,as_,cfo,gp=[F[k] for k in("ni","op","rev","equity","assets","cfo","gp")];L1=245
div=lambda a,b:np.where(b>0,a/np.where(b>0,b,1),np.nan).astype(np.float32)
P=np.cumprod(1+np.nan_to_num(ret,nan=0.).astype(np.float64),axis=0);mom=lambda a,b:(sh(P,b)/sh(P,a)-1).astype(np.float32)
clo=Z["mcap"][:,K_]/np.where(Z["shares"][:,K_]>0,Z["shares"][:,K_],np.nan)
bad=(eq>mcap*50)|(as_>mcap*200)|(eq>as_*1.01)
yo=lambda x:np.where(sh(x,L1)>0,x/np.where(sh(x,L1)>0,sh(x,L1),1)-1,np.nan).astype(np.float32)
# 값이 클수록 "책에서 좋다고 보는 쪽"
FA={"저PER":-div(mcap,np.where(ni>0,ni,np.nan)),"저PBR":-div(mcap,eq),"저PSR":-div(mcap,rev),"저PCR":-div(mcap,np.where(cfo>0,cfo,np.nan)),"고ROE":div(ni,eq),"고ROA":div(ni,as_),"고영업이익률":div(op,rev),"고순이익률":div(ni,rev),"저부채비율":-div(as_-eq,eq),"매출성장":yo(rev),"영업이익성장":yo(op),
 "소형":-mcap,"저가주":-clo,"모멘텀12-1":mom(245,20),"모멘텀3개월":mom(60,0),"단기상승5일":mom(5,0),"단기상승1일":np.nan_to_num(ret),"거래대금많음":v20,"거래대금급증":div(val,sh(v20))}
for k in list(FA)[:11]:FA[k]=np.where(bad,np.nan,FA[k]).astype(np.float32)
FA["콤보(PER+PBR+PSR+PCR)"]=None
BO={"흑자(순이익)":ni>0,"적자(순이익)":ni<0,"영업흑자":op>0,"흑자전환":(ni>0)&(sh(ni,L1)<0),"적자전환":(ni<0)&(sh(ni,L1)>0),"매출↑이익↑":(yo(rev)>0)&(op>sh(op,L1)),"매출↓이익↓":(yo(rev)<0)&(op<sh(op,L1))}
def rk(a,u):return pd.DataFrame(np.where(u,a,np.nan)).rank(axis=1,pct=True).values.astype(np.float32)
del mom;gc.collect()
# 다음날 시가 매도 수익 ON[i], 오늘 시가→종가 ID[i]
ON=np.full(ret.shape,np.nan,np.float32);ON[:-1]=np.where(tr[1:],gap[1:],np.nan);ON[np.abs(ON)>.31]=np.nan;ON[ret>=.29]=np.nan
ID=np.where(tr&(gap<.28)&(gap>-.28),intra,np.nan).astype(np.float32);ID[np.abs(ID)>.6]=np.nan
# 달력
wd=DT.dayofweek.values;mo=DT.month.values;dm=np.r_[np.diff(DT.values).astype("timedelta64[D]").astype(int),1]   # 다음 거래일까지 달력 일수
ym=DT.year.values*100+mo;pos=pd.Series(range(T)).groupby(ym).cumcount().values+1;cnt=pd.Series(1,range(T)).groupby(ym).transform("sum").values;rev_=pos-cnt-1  # -1=월말 마지막 거래일
pre=(dm>=4)|((dm>=2)&(wd!=4));post=np.r_[False,pre[:-1]]
