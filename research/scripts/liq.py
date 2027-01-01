from liqb import *
ok=lambda a:np.where(np.isfinite(a),a,-1)
def topq(pool,x,lo,hi):   # 그날 풀 안에서 x 상위 비율 구간
    r=pd.DataFrame(np.where(pool,x,np.nan)).rank(axis=1,pct=True,ascending=False).values;return pool&(r>lo)&(r<=hi)
if __name__=="__main__":
    # 1) 전제 검증: 유동성 5분위별 20일 안 +20% / -20% 도달, 20·60일 수익
    n=p_.shape[0];PX=p_;b=PO_['소형']&(Q[2]<10)&(PX>M120);print('확인 신호 평균/일',b[st:].sum(1).mean())
    def fmax(h,f):
        o=np.full(PX.shape,np.nan);W=pd.DataFrame(PX[::-1]).rolling(h).agg(f).values[::-1];o[:n-h]=W[1:n-h+1];return o/PX-1
    up20,dn20=fmax(20,"max"),fmax(20,"min");f20=np.full(PX.shape,np.nan);f20[:-20]=PX[20:]/PX[:-20]-1;f60=np.full(PX.shape,np.nan);f60[:-60]=PX[60:]/PX[:-60]-1
    for pn in("소형","중형","대형"):
        for xn,x in(("거래대금",V20),("회전율",TO),("거래대금급증",SURG)):
            print("##",pn,xn,"1=가장 많음")
            for a in range(5):
                q=topq(PO_[pn],x,a/5,(a+1)/5);q[:st]=0;w=q&np.isfinite(f60);w[(np.arange(n)%5)!=0]=0
                print("  %d분위 건%6d +20%%도달 %4.1f%% -20%%도달 %4.1f%% 20일평균 %+.2f%% 중앙 %+.2f%% 60일평균 %+.2f%% 중앙 %+.2f%%"%(a+1,w.sum(),(up20[w]>=.2).mean()*100,(dn20[w]<=-.2).mean()*100,f20[w].mean()*100,np.median(f20[w])*100,f60[w].mean()*100,np.median(f60[w])*100),flush=True)
    del up20,dn20,f20,f60;gc.collect()
    SI={"신호없음":np.ones(PX.shape,bool),"눌림목 RSI2<10+120선위":(Q[2]<10)&(PX>M120),"RSI2<20":Q[2]<20,"RSI14 30상향":X(Q[14],30),"볼린저상단":BBU,"볼린저상단+대금2배":BBU&(SURG>2),"20일신고가+대금2배":H20&(SURG>2),"60일신고가+대금2배":H60&(SURG>2),"60일신고가+대금5배":H60&(SURG>5),"골든 5/20":GCR,"MACD":MAC,"정배열 눌림반등":NB,"UT3":UT3,"급등(20일+30%)후 RSI2<20":(R20>.3)&(Q[2]<20)}
    LQ={"전부":lambda p:p,"거래대금 상위20%":lambda p:topq(p,V20,0,.2),"회전율 상위20%":lambda p:topq(p,TO,0,.2),"회전율 상위40%":lambda p:topq(p,TO,0,.4),"회전율 하위40%":lambda p:topq(p,TO,.6,1.),"3개전략↑ 겹침":None}
    EX=[(.2,20),(.2,60),(.2,120),(.3,120),(.5,120),(9.,60)];R=[]
    for pn in PO_:
        for ln,lf in LQ.items():
            pm=(CNT[pn]>=3) if lf is None and pn in CNT else (lf(PO_[pn]) if lf else None)
            if pm is None:continue
            sl=.0025 if pn!="대형" else .001
            for a,q in SI.items():
                for tp,mx in EX:
                    for slip in ((.005,.0025) if pn!="대형" else (.001,)):
                        R.append([pn,ln,a,tp,mx,slip,*np.mean(ev(pm&q,10,tp,mx,slip=slip,ords=4),axis=0)])
        print(pn,len(R),flush=True)
    pd.DataFrame(R,columns="풀 유동성 신호 익절 보유 슬립 연 낙폭 전 후 후낙폭 승률 건당 건수".split()).to_pickle("liq.pkl")
