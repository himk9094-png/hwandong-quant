import numpy as np,pandas as pd,sys
sys.path.insert(0,"../..")
from backtest import smallcap as S
Z=np.load("bk.npz",allow_pickle=True);H=np.load("hl.npz");d=[str(x) for x in Z["d"]];T=len(d);DT=pd.to_datetime(d)
ret,gap,intra,v20,val,mcap=[Z[k] for k in("ret","gap","intra","v20","val","mcap")];uni=Z["uni"];tr=Z["tr"];kp=Z["kp"]
hro,lro,cl=H["hro"],H["lro"],H["close"]
if np.nanmedian(hro)>.5:hro=hro-1;lro=lro-1
hi=(1+gap)*(1+hro)-1;lo=(1+gap)*(1+lro)-1      # 전일 종가 대비 고가·저가
ok=np.zeros_like(uni);ok[1:]=uni[:-1];ok&=tr&np.isfinite(hi)&(np.abs(gap)<=.301)&(hi<=.302)&(ret>=-.302)&(ret<=.302)
st=next(i for i,x in enumerate(d) if x>="20160401");Y21=next(i for i,x in enumerate(d) if x>="2021");ok[:st]=False;ok[-3:]=False
TX=np.array([S.sell_tax(x) for x in d])
def nx(a,n=1):return np.vstack([a[n:],np.full((n,a.shape[1]),np.nan,np.float32)])
g1,r1=nx(gap),nx(ret);tr1=np.vstack([tr[1:],np.zeros((1,tr.shape[1]),bool)])
i_,k_=np.where(ok&(hi>=.05));E=pd.DataFrame(dict(i=i_,k=k_,gap=gap[i_,k_],hi=hi[i_,k_],ret=ret[i_,k_],g1=np.where(tr1[i_,k_],g1[i_,k_],np.nan),r1=np.where(tr1[i_,k_],r1[i_,k_],np.nan),v20=v20[i_-1,k_],val=val[i_,k_],mc=mcap[i_-1,k_],pr=ret[i_-1,k_],kp=kp[i_,k_],px=cl[i_,k_]))
E["y2"]=E.i>=Y21;E["tax"]=TX[E.i];E["yr"]=DT.year.values[E.i]
E.to_pickle("sang.pkl");print(len(E),"고가 5%↑ 사건, 하루",round(len(E)/(T-st),1))
two=lambda s,q:"%+.2f/%+.2f"%(s[~q].mean()*100,s[q].mean()*100)
print("\n상한가(29%%↑) 찍은 날: %d건, 하루 %.1f개"%((E.hi>=.29).sum(),(E.hi>=.29).sum()/(T-st)))
L=E[(E.hi>=.29)&(E.gap<.25)];lk=L.ret>=.29
print("잠긴 비율 %.0f%% | 잠긴 종목 다음날 시가 %s, 다음날 종가 %s | 풀린 종목 그날 종가까지(상한가 대비) %s, 다음날 시가 %s"%(lk.mean()*100,two(L.g1[lk],L.y2[lk]),two(L.r1[lk],L.y2[lk]),two(((1+L.ret)/1.3-1)[~lk],L.y2[~lk]),two(L.g1[~lk],L.y2[~lk])))
print("\n== 장중 +X%% 닿는 순간 매수(그 전에 시가는 X-1%%p 아래), 비용 전 건당 %% (~20/21~)")
for X in(.05,.08,.10,.12,.15,.18,.20,.23,.25,.27,.28,.29,.295):
    q=E[(E.hi>=X+.002)&(E.gap<X-.01)];b=1+X;c0=(1+q.ret)/b-1;o1=(1+q.ret)*(1+q.g1)/b-1;c1=(1+q.ret)*(1+q.r1)/b-1
    print("+%4.1f%% 건 %6d 하루 %5.1f | 그날 종가 %s | 다음날 시가 %s (승률 %.0f) | 다음날 종가 %s | 잠김 %.0f%%"%(X*100,len(q),len(q)/(T-st),two(c0,q.y2),two(o1,q.y2),(o1>0).mean()*100,two(c1,q.y2),(q.ret>=.29).mean()*100))
