from bk import *
import itertools
U=uni.copy();U[:st]=False;U[-1]=False
RK={k:rk(v,U) for k,v in FA.items() if v is not None};RK["콤보"]=np.nanmean(np.stack([RK[k] for k in("저PER","저PBR","저PSR","저PCR")]),axis=0)
hi=Z["ret"] is not None
mk=np.nanmean(np.where(U,np.clip(ret,-.3,.3),np.nan),axis=1);mk=np.nan_to_num(mk);I=pd.Series((1+mk).cumprod());bull=(I>I.rolling(20).mean()).values
B={"전체":U,"코스피":U&kp,"코스닥":U&~kp}
Pk={"단기상승1일 10%":RK["단기상승1일"]>.9,"단기상승1일 3%":RK["단기상승1일"]>.97,"거래대금급증 10%":RK["거래대금급증"]>.9,"거래대금급증 3%":RK["거래대금급증"]>.97,"상승+급증":(RK["단기상승1일"]>.9)&(RK["거래대금급증"]>.9),"상승+급증+흑자":(RK["단기상승1일"]>.9)&(RK["거래대금급증"]>.9)&BO["흑자(순이익)"],"상승+급증+적자":(RK["단기상승1일"]>.9)&(RK["거래대금급증"]>.9)&BO["적자(순이익)"],"상승+급증+대형":(RK["단기상승1일"]>.9)&(RK["거래대금급증"]>.9)&(RK["소형"]<.3),"상승+급증+소형":(RK["단기상승1일"]>.9)&(RK["거래대금급증"]>.9)&(RK["소형"]>.7),"상승+급증+매출이익↑":(RK["단기상승1일"]>.9)&(RK["거래대금급증"]>.9)&BO["매출↑이익↑"],"상승+모멘텀":(RK["단기상승1일"]>.9)&(RK["모멘텀12-1"]>.8),"급증+모멘텀":(RK["거래대금급증"]>.9)&(RK["모멘텀12-1"]>.8),"상승+거래대금많음":(RK["단기상승1일"]>.9)&(RK["거래대금많음"]>.8),"상승+가치콤보":(RK["단기상승1일"]>.9)&(RK["콤보"]>.7),"상승+고ROE":(RK["단기상승1일"]>.9)&(RK["고ROE"]>.8),"상승+성장":(RK["단기상승1일"]>.9)&(RK["매출성장"]>.8),"상승+저가주":(RK["단기상승1일"]>.9)&(RK["저가주"]>.8),"급락1일 5%":RK["단기상승1일"]<.05,"급락+흑자":(RK["단기상승1일"]<.05)&BO["흑자(순이익)"],"급락+급증":(RK["단기상승1일"]<.05)&(RK["거래대금급증"]>.9),"급락5일+흑자":(RK["단기상승5일"]<.05)&BO["흑자(순이익)"],"저PBR+흑자":(RK["저PBR"]>.9)&BO["흑자(순이익)"],"콤보10%":RK["콤보"]>.85,"소형+흑자":(RK["소형"]>.95)&BO["흑자(순이익)"],"거래적은소형":(RK["거래대금많음"]<.1)&(RK["소형"]>.8),"모멘텀+고ROE":(RK["모멘텀12-1"]>.9)&(RK["고ROE"]>.8),"매출성장5%":RK["매출성장"]>.95}
Cal={"매일":np.ones(T,bool),"화·수":(wd==1)|(wd==2),"월초1~5·월말1~2":(pos<=5)|(rev_>=-2),"연휴전날":pre,"1·4·11·12월":np.isin(mo,[1,4,11,12]),"11~4월":np.isin(mo,[11,12,1,2,3,4]),"시장20일선위":bull,"시장오른날":mk>0,"시장1%↑날":mk>.01,"시장내린날":mk<0,"시장1%↓날":mk<-.01,"화수+시장오른날":((wd==1)|(wd==2))&(mk>0)}
yrs=(DT[-1]-DT[st]).days/365.25;y1=(pd.Timestamp("2021-01-01")-DT[st]).days/365.25
def port(w,X,day,n,slip,order):
    e=np.zeros(T);g=[];c=2*S.COMM+2*slip
    for i in np.flatnonzero(day&w.any(1)):
        k=np.flatnonzero(w[i]&np.isfinite(X[i]))
        if len(k)>n:k=k[np.argsort(-order[i,k])[:n]]
        if len(k):x=X[i,k]-c-TX[min(i+1,T-1)];e[i]=x.sum()/max(n if len(k)<n/2 else len(k),1);g.append((len(k),X[i,k].mean()))
    q=np.cumprod(1+e[st:]);j=Y21-st;f=lambda v,y:(max(v,1e-9)**(1/y)-1)*100;gm=np.average([b for _,b in g],weights=[a for a,_ in g])*100 if g else np.nan
    return f(q[-1],yrs),(q/np.maximum.accumulate(q)-1).min()*100,f(q[j-1],y1),f(q[-1]/q[j-1],yrs-y1),gm,len(g)/yrs,np.mean([a for a,_ in g]) if g else 0
od=np.nan_to_num(v20)
if __name__=="__main__":
    R=[]
    for (b,u),(p,q),(c,dy) in itertools.product(B.items(),Pk.items(),Cal.items()):
        w=u&q
        for sl in(0.,.0005,.001):R.append(["오버나잇",b,p,c,sl,*port(w,ON,dy,20,sl,od)])
        w0=sh(w);w0[0]=False;w0&=uni;dy0=np.r_[False,dy[:-1]] if c.startswith("시장") or "시장" in c else dy
        for sl in(0.,.0005,.001):R.append(["데이",b,p,c,sl,*port(w0,ID,dy0,20,sl,sh(od))])
    R=pd.DataFrame(R,columns="방식 시장 종목 달력 슬립 연 낙폭 전 후 건당총 날수 종목수".split());R.to_pickle("bk2.pkl")
