import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from etf4 import *
A2={"102110":"TIGER200","091180":"자동차","102960":"기계장비","143860":"헬스케어","117700":"건설","117460":"에너지화학","117680":"철강"}
AL={**{c:n for c,n in N.items() if "인버스" not in n},**A2}
def arr(c,ref=None):
    x=rd(c);x=x[(x[list("ohlc")]>0).all(axis=1)];g=lambda s:s.reindex(ix).fillna(0).values
    return dict(on=g(x.o.shift(-1)/x.c-1),dy=g(x.c/x.o-1),tk=g(5/x.c),f=feats(x),bh=g(x.c.pct_change()),s=x.index[0])
Y={n:arr(c) for c,n in AL.items()};u=US["SPY"];ALL=np.ones(len(ix),bool)
def run(z,night,day,tick=1.,add=0.):
    nt=np.asarray(night);dyh=np.asarray(day);c=.00015+tick*z["tk"]+add;pv=np.r_[False,nt[:-1]]
    r=(1-c*(dyh!=pv))*(1+np.where(dyh,z["dy"],0))*(1-c*(nt!=dyh))*(1+np.where(nt,z["on"],0))-1;return np.where(z["tk"]>0,r,0),((dyh!=pv).sum()+(nt!=dyh).sum())/len(ix)*245
def S2(r,m):
    q=np.cumprod(1+r[m]);y=m.sum()/245.5;return (q[-1]**(1/y)-1)*100,(q/np.maximum.accumulate(q)-1).min()*100
W={"14.10~16.9(처음 보는 구간)":np.asarray(ix<S0),"16.10~20":np.asarray((ix>=S0)&(ix<"2021")),"21~":np.asarray(ix>="2021"),"16.10~":np.asarray(ix>=S0)}
fri=np.asarray(wd!=4)
if __name__=="__main__":
    print("== 규칙 A: 밤=금요일 빼고 보유, 낮=미국 -0.5%↓ 다음날만  |  () 는 그냥 보유")
    for n,z in Y.items():
        r,k=run(z,fri,u<-.005);print("%-9s"%n,"  ".join("%s %5.1f/%3.0f (%5.1f/%3.0f)"%(w.split("(")[0],*S2(r,m),*S2(z["bh"],m)) for w,m in W.items()))
    z=Y["반도체"]
    print("== 반도체: 문턱 × 금요일");
    for t in(0,-.0025,-.005,-.0075,-.01,-.015,-9):print("미국<%.2f%%"%(t*100),"금요일밤 뺌 %5.1f/%3.0f"%S2(run(z,fri,u<t)[0],W["16.10~"]),"매일밤 %5.1f/%3.0f"%S2(run(z,ALL,u<t)[0],W["16.10~"]))
    print("== 요일별 밤(반도체, KODEX200, 200IT) 하루평균%");
    for n in("반도체","KODEX200","200IT","증권"):print(n,[("월화수목금"[i],round(Y[n]["on"][a&(wd==i)&(ix<"2021")].mean()*100,2),round(Y[n]["on"][a&(wd==i)&(ix>="2021")].mean()*100,2)) for i in range(5)])
    print("== 비용 늘리기(반도체, 200IT, KODEX200, 레버리지)")
    for n in("반도체","200IT","KODEX200","레버리지"):
        print(n," ".join("한쪽 +%.2f%%: %5.1f/%3.0f"%(ad*100,*S2(run(Y[n],fri,u<-.005,1,ad)[0],W["16.10~"])) for ad in(0,.0002,.0005,.001,.0015)))
    print("== 가짜 신호 검사(미국 등락을 며칠 밀거나 섞기)");rng=np.random.default_rng(1)
    for n in("반도체","KODEX200","200IT"):
        b=S2(run(Y[n],fri,u<-.005)[0],W["16.10~"])[0];sh_=[S2(run(Y[n],fri,rng.permutation(u)<-.005)[0],W["16.10~"])[0] for _ in range(300)];l1=S2(run(Y[n],fri,np.r_[0,u[:-1]]<-.005)[0],W["16.10~"])[0]
        print(n,"진짜 %.1f | 하루 늦은 신호 %.1f | 무작위 300번 중앙 %.1f 상위5%% %.1f 최고 %.1f"%(b,l1,np.median(sh_),np.percentile(sh_,95),max(sh_)))
    print("== 연도별");
    for n in("반도체","KODEX200","200IT","레버리지"):
        r=run(Y[n],fri,u<-.005)[0];print(n," ".join("%d:%+.0f(%+.0f)"%(y,(np.prod(1+r[yv==y])-1)*100,(np.prod(1+Y[n]["bh"][yv==y])-1)*100) for y in range(2015,2027)))
    r=run(z,fri,u<-.005)[0];o=np.argsort(-r)[:8];print("반도체 최고의 날",[(str(ix[i].date()),round(r[i]*100,1)) for i in o]);o=np.argsort(r)[:6];print("최악",[(str(ix[i].date()),round(r[i]*100,1)) for i in o])
    NI={"매일밤":ALL,"금요일뺌":fri};DR={"낮 안함":ALL&False,"미국-0.5%↓":u<-.005,"미국-1%↓":u<-.01,"미국하락":u<0,"미국+0.5%↑만 빼기":~(u>.005),"낮 항상":ALL}
    FK=["20일선위","60일선위","120일선위","오늘하락","오늘상승","양봉","음봉","종가 저가권","종가 고가권","RSI2<20","3개월상승","변동성낮음"]
    R=[]
    for n,z in Y.items():
        for k in list(NI)+["없음"]+FK+[f+"+금요일뺌" for f in FK]:
            nt=NI[k] if k in NI else (ALL&False if k=="없음" else z["f"][k.split("+금")[0]]&(fri if "+금" in k else ALL))
            for dk,dr in DR.items():
                r,t=run(z,nt,dr);R.append([n,k,dk,*S2(r,W["16.10~"]),*S2(r,W["16.10~20"]),*S2(r,W["21~"]),*S2(r,W["14.10~16.9(처음 보는 구간)"]),t,*S2(z["bh"],W["16.10~"])])
    R=pd.DataFrame(R,columns="종목 밤 낮 연 낙폭 전 전낙 후 후낙 옛 옛낙 매매 보유 보유낙".split());R.to_pickle("etf6.pkl")
    pd.set_option("display.width",220);pd.set_option("display.unicode.east_asian_width",True)
    print("== 전체 조합",len(R),"KODEX200(14.1) 초과",(R.연>14.1).sum(),"자기 보유보다 수익↑",(R.연>R.보유).sum(),"수익↑낙폭↓ 둘다",((R.연>R.보유)&(R.낙폭>R.보유낙)).sum())
    print(R.pivot_table(index="낮",columns="종목",values="연",aggfunc="median").round(1).to_string())
    g=R.groupby(["밤","낮"]).agg(연=("연","median"),낙폭=("낙폭","median"),전=("전","median"),후=("후","median"),옛=("옛","median"),이긴종목=("연",lambda s:(s>R.loc[s.index,"보유"]).sum())).sort_values("연",ascending=False);print("모든 ETF 중앙값 상위");print(g.head(15).round(1).to_string());print("2020까지 상위10의 이후");print(R.sort_values("전",ascending=False).head(10).round(1).to_string(index=False))
