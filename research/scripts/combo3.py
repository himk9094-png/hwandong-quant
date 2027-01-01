import pickle,numpy as np,pandas as pd,itertools
V=pickle.load(open("sqv2.pkl","rb"));B0=pickle.load(open("sqv.pkl","rb"));SL=pickle.load(open("sleeves.pkl","rb"));a0,b0="2016-10-04","2026-12-21";ix=B0["기본(매월20·익절20)"][0][0][a0:b0].index
g=lambda k:SL[k].reindex(ix).fillna(0).values
def nest(y,pn=False):   # 급락 전략 + 그 노는 돈은 y
    inv=SL["급락_비중"].reindex(ix).fillna(0).values;p=np.r_[0,inv[:-1]];return g("급락")+(1-p)*y-.0005*np.abs(np.diff(np.r_[0,inv]))
def Ys(s=""):
    z=np.zeros(len(ix));return {"현금":z,"KODEX200":g("KODEX200"),"반도체 보유":g("반도체"),"낮만":g("낮만"+s),"낮밤":g("낮밤"+s),"급락":nest(z),"급락+KODEX200":nest(g("KODEX200")),"급락+낮만":nest(g("낮만"+s)),"급락+낮밤":nest(g("낮밤"+s)),"낮밤반+KODEX200반":.5*g("낮밤"+s)+.5*g("KODEX200"),"급락+낮밤반·KODEX200반":nest(.5*g("낮밤"+s)+.5*g("KODEX200"))}
yr=ix.year.values;h=np.flatnonzero(yr>=2021)[0];Yt=(ix[-1]-ix[0]).days/365.25;Y1=(ix[h]-ix[0]).days/365.25;f=lambda v,t:(max(v,1e-9)**(1/t)-1)*100
def st(r):e=np.cumprod(1+r);dd=lambda x:(x/np.maximum.accumulate(x)-1).min()*100;return f(e[-1],Yt),dd(e),f(e[h-1],Y1),dd(e[:h]),f(e[-1]/e[h-1],Yt-Y1),dd(e[h-1:])
def sq(z):   # (수익, 현금비중 전일)
    r=np.mean([a.reindex(ix).fillna(0).values for a,_ in z],0);i=np.mean([b.reindex(ix).fillna(0).values for _,b in z],0);return r,1-np.r_[i[0],i[:-1]],np.abs(np.diff(np.r_[0,i]))
def mix(z,y,a):r,c,fl=sq(z);t=r+c*y-.0005*fl;return a*t+(1-a)*y
if __name__=="__main__":
    pd.set_option("display.width",250);pd.set_option("display.max_colwidth",70);pd.set_option("display.unicode.east_asian_width",True)
    y=Ys();ys=Ys("_밀림");print("부품 성적: 연/낙폭 (~20 연, 21~ 연) | 낮밤이 0.05% 더 밀릴 때");
    for k in y:s,s2=st(y[k]),st(ys[k]);print("%-22s %5.1f/%4.0f (%5.1f, %5.1f) | %5.1f/%4.0f"%(k,s[0],s[1],s[2],s[4],s2[0],s2[1]))
    best="회전율빼기·매월·11~4월·많이빠진순·익절20·20종목";bs=B0["기본(매월20·익절20)"]
    print("\n[슈퍼퀄리티 기본] 노는 돈에 넣기 (교체일 나눠 산 평균)");[print("  %-22s %5.1f/%4.0f (%5.1f, %5.1f) | 밀리면 %5.1f"%(k,*np.array(st(mix(bs,y[k],1)))[[0,1,2,4]],st(mix(bs,ys[k],1))[0])) for k in y]
    print("\n[슈퍼퀄리티 강화: %s] 노는 돈에 넣기"%best);[print("  %-22s %5.1f/%4.0f (%5.1f, %5.1f) | 밀리면 %5.1f/%4.0f"%(k,*np.array(st(mix(V[best],y[k],1)))[[0,1,2,4]],*st(mix(V[best],ys[k],1))[:2])) for k in y]
    C={"낮밤":y["낮밤"],"급락":y["급락"],"KODEX200":y["KODEX200"],"SQ강화":sq(V[best])[0],"SQ기본":sq(bs)[0]};M=pd.DataFrame(C,ix);print("\n월수익 상관\n",((1+M).groupby([ix.year,ix.month]).prod()-1).corr().round(2).to_string())
    R=[]
    for (n,z),k,a in itertools.product([("기본",bs)]+list(V.items()),y,(1.,.7,.5,.3)):
        s=st(mix(z,y[k],a));s2=st(mix(z,ys[k],a));R.append((n,k,int(a*100),*s,s2[0],s2[1],s2[2],s2[4]))
    R=pd.DataFrame(R,columns="슈퍼퀄리티 나머지 SQ비중 연 낙폭 앞 앞낙 뒤 뒤낙 밀림연 밀림낙 밀림앞 밀림뒤".split());R.to_pickle("combo3.pkl");k2=st(y["KODEX200"]);b=st(mix(bs,y["현금"],1))
    print("\n전체 조합",len(R),"| 슈퍼퀄리티 기본(연 %.1f)보다 높음 %d | 앞뒤 모두 KODEX200 이김 %d | 낮밤이 더 밀려도 앞뒤 모두 이김 %d"%(b[0],(R.연>b[0]).sum(),((R.앞>k2[2])&(R.뒤>k2[4])).sum(),((R.밀림앞>k2[2])&(R.밀림뒤>k2[4])).sum()))
    for nm,key in(("수익÷낙폭(2020까지)",R.앞/-R.앞낙),("수익(2020까지)",R.앞),("수익÷낙폭(2020까지, 낮밤 더 밀림)",R.밀림앞/-R.앞낙)):
        print("\n2020까지만 보고 고른 상위 8 —",nm);print(R.assign(k=key).sort_values("k",ascending=False).head(8).drop(columns="k").round(1).to_string(index=False))
