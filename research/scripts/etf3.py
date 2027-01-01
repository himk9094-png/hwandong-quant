import pandas as pd,numpy as np,itertools
N={"069500":"KODEX200","229200":"코스닥150","122630":"레버리지","233740":"코스닥150레버","114800":"인버스","251340":"코스닥150인버스","091160":"반도체","091170":"은행","102970":"증권","305720":"2차전지","139260":"200IT"}
rd=lambda c:(lambda x:x.set_axis(pd.to_datetime(x.index)))(pd.read_pickle(f"etf/{c}.pkl"))
D={c:(lambda x:x[(x[list("ohlc")]>0).all(axis=1)])(rd(c)) for c in N};ix=D["069500"].index
spy=rd("SPY").c.pct_change();spy.index=spy.index.normalize()
us=pd.Series([spy[spy.index<t].iloc[-1] if (spy.index<t).any() else np.nan for t in ix],ix)  # 그날 아침까지 아는 미국 전일 등락
wd=ix.dayofweek;mo=ix.month;gp=np.r_[np.diff(ix.values).astype("timedelta64[D]").astype(int),1];pre=(gp>=4)|((gp>=2)&(wd!=4));post=np.r_[False,pre[:-1]]
ym=ix.year*100+mo;pos=pd.Series(1,range(len(ix))).groupby(np.array(ym)).cumsum().values;cnt=pd.Series(1,range(len(ix))).groupby(np.array(ym)).transform("sum").values;rv=pos-cnt-1
cal={"매일":np.ones(len(ix),bool),"월요일 빼기":wd!=0,"화·수":np.isin(wd,[1,2]),"금요일 빼기":wd!=4,"월말3~월초5":(rv>=-3)|(pos<=5),"월말월초 빼기":~((rv>=-3)|(pos<=5)),"11~4월":np.isin(mo,[11,12,1,2,3,4]),"5~10월":np.isin(mo,range(5,11)),"1월":mo==1,"연휴전날 빼기":~pre,"연휴전날만":pre,"연휴다음날만":post}
def feats(x):
    r=x.c.pct_change();u=r.clip(lower=0).rolling(2).mean();v=(-r).clip(lower=0).rolling(2).mean();rsi=100*u/(u+v)
    pos_=(x.c-x.l)/(x.h-x.l).replace(0,np.nan);i=x.c/x.o-1;g=x.o/x.c.shift()-1;m=lambda n:x.c>x.c.rolling(n).mean();vol=r.rolling(20).std()
    f={"조건없음":x.c>0,"20일선위":m(20),"60일선위":m(60),"120일선위":m(120),"20일선아래":~m(20),"오늘상승":r>0,"오늘하락":r<0,"오늘-1%↓":r<-.01,"오늘+1%↑":r>.01,"양봉":i>0,"음봉":i<0,"갭상승 마감":g>.003,"갭하락":g<-.003,"종가 고가권":pos_>.7,"종가 저가권":pos_<.3,"RSI2<20":rsi<20,"RSI2>80":rsi>80,"3개월상승":x.c>x.c.shift(60),"변동성낮음":vol<vol.rolling(250,60).median(),"변동성높음":vol>vol.rolling(250,60).median(),"20일선위+오늘하락":m(20)&(r<0),"120일선위+저가권":m(120)&(pos_<.3),"120일선위+고가권":m(120)&(pos_>.7)}
    return {k:v.reindex(ix).fillna(False).values.astype(bool) for k,v in f.items()}
def fday(x):  # 시가에 아는 조건(낮 매매)
    f=feats(x);g=(x.o/x.c.shift()-1).reindex(ix);p={"어제:"+k:np.r_[False,v[:-1]] for k,v in f.items()}
    p.update({"갭+0.5%↑":(g>.005).values,"갭-0.5%↓":(g<-.005).values,"갭+1%↑":(g>.01).values,"갭-1%↓":(g<-.01).values,"미국상승":(us>.005).values,"미국하락":(us<-.005).values,"미국상승+갭작음":((us>.005)&(g<.003)).values,"미국하락+갭작음":((us<-.005)&(g>-.003)).values});return p
S0=pd.Timestamp("2016-10-01");a=ix>=S0;yr=(ix[-1]-S0).days/365.25;h=ix[a]<"2021";y1=(pd.Timestamp("2021-01-01")-S0).days/365.25
def st(e):
    e=e[a];q=np.cumprod(1+e);A=lambda v,y:(max(v,1e-9)**(1/y)-1)*100;return A(q[-1],yr),(q/np.maximum.accumulate(q)-1).min()*100,A(q[h][-1],y1),A(q[-1]/q[h][-1],yr-y1)
if __name__=="__main__":
    R=[]
    for c,n in N.items():
        x=D[c];on=(x.o.shift(-1)/x.c-1).reindex(ix).fillna(0).values;dy=(x.c/x.o-1).reindex(ix).fillna(0).values;tk=(5/x.c).reindex(ix).fillna(0).values;bh=x.c.pct_change().reindex(ix).fillna(0).values
        print("%-10s 보유 %.1f/%.0f (전 %.1f 후 %.1f) 호가1틱 %.3f%%"%(n,*st(bh),np.median(tk[a])*100))
        for w,F,r in(("밤",feats(x),on),("낮",fday(x),dy)):
            for (k,q),(ck,cq) in itertools.product(F.items(),cal.items()):
                m=q&cq&(r!=0)
                for cn,cost in(("수수료만",.0003),("수수료+1틱씩",.0003+2*tk)):
                    e=np.where(m,r-cost,0);R.append([n,w,k,ck,cn,*st(e),(r[a&m]).mean()*100 if (a&m).any() else np.nan,(a&m).sum()/yr])
    R=pd.DataFrame(R,columns="종목 방식 조건 달력 비용 연 낙폭 전 후 건당총 연횟수".split());R.to_pickle("etf3.pkl")
    pd.set_option("display.width",250);pd.set_option("display.unicode.east_asian_width",True);pd.set_option("display.max_rows",300)
    b=st(D["069500"].c.pct_change().reindex(ix).fillna(0).values);print("KODEX200 보유",np.round(b,1))
    for (w,cn),x in R.groupby(["방식","비용"]):print(w,cn,len(x),"플러스",(x.연>0).sum(),"보유초과",(x.연>b[0]).sum(),"전후반 둘다 보유초과",((x.전>b[2])&(x.후>b[3])).sum(),"중앙 %.1f"%x.연.median())
    q=R[(R.비용=="수수료+1틱씩")]
    for w in("밤","낮"):
        z=q[(q.방식==w)&(q.연횟수>=15)];print("\n==",w,"2020까지 상위 15");print(z.sort_values("전",ascending=False).head(15).round(2).to_string(index=False));print("-- 전체 상위 15");print(z.sort_values("연",ascending=False).head(15).round(2).to_string(index=False))
        t=z.sort_values("전",ascending=False).head(50);print("상위50 전 %.1f → 후 중앙 %.1f, 후 보유초과 %d"%(t.전.median(),t.후.median(),(t.후>b[3]).sum()))
    z=q[(q.방식=="밤")&(q.달력=="매일")&(q.조건=="조건없음")];print(z.round(2).to_string(index=False))
