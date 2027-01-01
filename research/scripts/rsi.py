import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import vid
from vid import *
def rsi(n):
    u=pd.DataFrame(np.clip(ret,0,None)).ewm(alpha=1/n,min_periods=n).mean().values;w=pd.DataFrame(np.clip(-ret,0,None)).ewm(alpha=1/n,min_periods=n).mean().values;return np.where(u+w>0,100*u/np.maximum(u+w,1e-12),50)
R14=rsi(14);R2=rsi(2);R5=rsi(5);ma=lambda n:pd.DataFrame(P).rolling(n,n).mean().values;m20,m120,m200=ma(20),ma(120),ma(200)
mk=np.nan_to_num(np.nanmean(np.where(uni,np.clip(ret,-.3,.3),np.nan),axis=1));I=np.cumprod(1+mk);I20=pd.Series(I).rolling(20).mean().values;I120=pd.Series(I).rolling(120).mean().values;os_=(np.where(uni,R14,50)<=30).sum(1)/np.maximum(uni.sum(1),1)
F_=lambda k:g("F_"+k);eq,as_,op,rev=F_("equity"),F_("assets"),F_("op"),F_("rev");opp=np.where(rev>0,op/np.where(rev>0,rev,1),np.nan);roe=np.where(eq>0,ni/np.where(eq>0,eq,1),np.nan);pbr=np.where(eq>0,mc/np.where(eq>0,eq,1),np.nan);per=np.where(ni>0,mc/np.where(ni>0,ni,1),np.nan)
rng20=pd.DataFrame(rng).rolling(20,10).mean().values
def ev(nm,m,hs=(5,10,20,40,60)):
    m=m&ok;m[:st]=False;o=[]
    for h in hs:
        r=fwd(h);x=r-BN[h];q=m&np.isfinite(x);dy=np.flatnonzero(q.any(1));e=np.array([x[i][q[i]].mean() for i in dy]);o.append("%d일 총%+.1f 초과%+.2f(%+.1f/%+.1f) 날평균초과%+.2f"%(h,r[q].mean()*100,x[q].mean()*100,x[:Y21][q[:Y21]].mean()*100,x[Y21:][q[Y21:]].mean()*100,e.mean()*100))
    r=fwd(20);q=m&np.isfinite(r);print("%-24s %6d건 승률%2.0f 중앙%+.1f | "%(nm,m.sum(),(r[q]>0).mean()*100,np.median(r[q])*100)+" | ".join(o))
if __name__=="__main__":
    a=R14<=30;print("신호가 몰린 정도: 신호 상위 5%% 날에 전체 신호의 %.0f%%가 몰림"%(np.sort((a&ok)[st:].sum(1))[::-1][:int((T-st)*.05)].sum()/(a&ok)[st:].sum()*100))
    for n,m in {"RSI14 30↓":a,"RSI14 25↓":R14<=25,"RSI14 20↓":R14<=20,"RSI14 15↓":R14<=15,"RSI2 5↓":R2<=5,"RSI5 15↓":R5<=15}.items():ev(n,m)
    print();B=lambda x:np.repeat(np.asarray(x)[:,None],len(K),1)
    for n,m in {"시장 과매도 많은 날(10%↑)":B(os_>=.1),"과매도 적은 날(3%↓)":B(os_<.03),"시장 120일선 위":B(I>I120),"시장 120일선 아래":B(I<I120),"종목 120일선 위":P>m120,"흑자":ni>0,"적자":ni<0,"저PBR(0.7↓)":pbr<.7,"저PER(8↓)":per<8,"ROE 10%↑":roe>=.1,"흑자+ROE10+PBR1↓":(roe>=.1)&(pbr<1),"코스피":kp,"코스닥":~kp,"대형 1/3":cr>2/3,"소형 1/3":cr<=1/3,"거래량3배 투매":vr>=3,"그날 -7%↓":ret<=-.07,"그날 양봉 전환":ret>.02,"52주고점 -50%↓":ra<=-.5}.items():ev("RSI30↓+"+n,a&m)
    print("\n== 3.2배 종목(시총 하위30% + 20일 평균 하루폭 상위10%)");qt=pd.DataFrame(np.where(ok,rng20,np.nan)).rank(axis=1,pct=True).values;w=(cr<=.3)&(qt>=.9);ev("작고 크게 출렁",w);r=fwd(40);q=w&ok&np.isfinite(r);q[:st]=False;x=r[q];print("40일 뒤: 평균 %+.1f 중앙 %+.1f | 10%%위 %+.0f 90%%위 %+.0f | -20%%↓ %.0f%%, +20%%↑ %.0f%% | 종목 시총 중앙 %.0f억, 하루 평균 폭 %.1f%%, 하루 %d종목"%(x.mean()*100,np.median(x)*100,np.quantile(x,.1)*100,np.quantile(x,.9)*100,(x<=-.2).mean()*100,(x>=.2).mean()*100,np.median(mc[q])/1e8,np.median(rng20[q])*100,(w&ok)[st:].sum(1).mean()))
