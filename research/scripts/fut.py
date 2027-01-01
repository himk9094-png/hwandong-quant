import sys,re,datetime as dt,numpy as np,pandas as pd
sys.path.insert(0,"../..")
from backtest import daynight as N
def nv(c):
    x=pd.DataFrame([[a,float(o),float(h),float(l),float(cl)] for a,o,h,l,cl,v in re.findall(r'data="(\d+)\|([\d.]+)\|([\d.]+)\|([\d.]+)\|([\d.]+)\|(\d+)"',open(f"n_{c}.xml",encoding="euc-kr",errors="ignore").read()) if float(o)>0],columns=list("dohlc")).set_index("d");x.index=pd.to_datetime(x.index);return x
A={"KODEX반도체":nv("091160"),"KODEX200":nv("069500"),"삼성전자":nv("005930"),"하이닉스":nv("000660"),"코스피200선물(실제)":pd.read_pickle("fut200.pkl")}
us,_=N.us_closes();ix=A["KODEX반도체"].index;u=pd.Series([z if z is not None else 0. for z in N.us_moves([t.date() for t in ix],us)],ix)
S0=pd.Timestamp("2016-10-01");wd=ix.dayofweek;gd=np.r_[np.diff(ix.values).astype("timedelta64[D]").astype(int),1]
def g(x):
    x=x.reindex(ix);on=(x.o.shift(-1)/x.c-1).fillna(0).values;dy=(x.c/x.o-1).fillna(0).values;return on,dy,x.c.pct_change().fillna(0).values
P={k:g(v) for k,v in A.items()};P["삼성+하이닉스 반반"]=tuple((P["삼성전자"][i]+P["하이닉스"][i])/2 for i in range(3))
# (수수료, 1틱 비율, 매도세, 선물 이자부담)
CO={"삼성전자":(.000057,100/176500,0,1),"하이닉스":(.000057,1000/1129000,0,1),"삼성+하이닉스 반반":(.000057,(100/176500+1000/1129000)/2,0,1),"코스피200선물(실제)":(.00003,.05/785.45,0,0),"KODEX반도체":(.00015,5/87275,0,0),"KODEX200":(.00015,5/79720,0,0)}
def run(k,night,day,tk=1.,lev=1.,add=0.,tax=0.,fee=None):
    on,dy,_=P[k];f,t,_,ir=CO[k];c=(f if fee is None else fee)+tk*t+add;r=np.zeros(len(ix));pv=0;n=0
    for i in range(len(ix)):
        D,G=day[i],night[i];a=abs(D-pv);b=abs(G-D);n+=(a+b)
        r1=lev*(D*dy[i]-c*(a+b)-tax*(max(pv-D,0)+max(D-G,0)));r2=lev*G*(on[i]-ir*.03*gd[i]/365)
        r[i]=max((1+r1)*(1+r2),0)-1;pv=G
    return r,n/len(ix)*245
def S(r,m):
    q=np.cumprod(1+r[m]);y=m.sum()/244.5
    return (max(q[-1],1e-9)**(1/y)-1)*100,(q/np.maximum.accumulate(q)-1).min()*100
M=np.asarray(ix>=S0);M1=np.asarray((ix>=S0)&(ix<"2021"));M2=np.asarray(ix>="2021");M3=np.asarray((ix>=S0)&(ix<"2026"))
uv=u.values;fri=np.where(wd!=4,1,0);dn=np.where(uv<-.005,1,0);up=np.where(uv>.005,1,0);Z=np.zeros(len(ix),int)
if __name__=="__main__":
    print("상관(실제선물 vs KODEX200) 밤 %.3f 낮 %.3f"%(np.corrcoef(P["코스피200선물(실제)"][0][M],P["KODEX200"][0][M])[0,1],np.corrcoef(P["코스피200선물(실제)"][1][M],P["KODEX200"][1][M])[0,1]))
    for k in P:
        on,dy,bh=P[k];print("\n### %s 보유 %.1f/%.0f | 밤(금요일뺌) 하루 %+.3f%% | 낮 미국↓ %+.2f%% 미국↑ %+.2f%% | 한쪽비용(수수료+1틱) %.3f%%"%(k,*S(bh,M),on[M&(fri==1)].mean()*100,dy[M&(dn==1)].mean()*100,dy[M&(up==1)].mean()*100,(CO[k][0]+CO[k][1])*100))
        for nm,nt,d in(("낮만",Z,dn),("밤만",fri,Z),("낮+밤",fri,dn),("낮+밤+미국↑낮 숏",fri,dn-up),("낮 롱숏만",Z,dn-up)):
            o=[]
            for tk in(0,1,2):r,n=run(k,nt,d,tk);o.append("%d틱 %5.1f/%3.0f"%(tk,*S(r,M)))
            r,n=run(k,nt,d,1);print("%-14s"%nm," | ".join(o),"| 1틱: 전 %.1f 후 %.1f 26년빼고 %.1f | 한쪽 %.0f번/년"%(S(r,M1)[0],S(r,M2)[0],S(r,M3)[0],n))
    print("\n== 배수(1틱, 낮+밤)")
    for k in("삼성전자","하이닉스","삼성+하이닉스 반반","코스피200선물(실제)"):print(k," ".join("%.0f배 %.1f/%.0f"%(L,*S(run(k,fri,dn,1,L)[0],M)) for L in(1,2,3)),"최악의 하루 %.1f%%"%(run(k,fri,dn,1)[0][M].min()*100))
    print("== 현물 주식으로 직접(거래세 0.2%, 수수료 0.015%, 1틱)");
    for k in("삼성전자","하이닉스"):print(k,"낮+밤 %.1f/%.0f"%S(run(k,fri,dn,1,1,0,.002,.00015)[0],M))
