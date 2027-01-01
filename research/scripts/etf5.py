from etf4 import *
import contextlib,io
u=US["SPY"];E0=np.zeros(len(ix))
print("KODEX 하루 평균(비용 전) 미국 등락 구간별: 갭 / 낮")
bn=[(-1,-.015),(-.015,-.005),(-.005,0),(0,.005),(.005,.015),(.015,1)]
for n in("KODEX200","반도체","200IT","2차전지","코스닥150"):
    print("%-8s"%n," ".join("%+.2f/%+.2f"%(X[n]["g"][a&(u>lo)&(u<=hi)&(u!=0)].mean()*100,X[n]["dy"][a&(u>lo)&(u<=hi)&(u!=0)].mean()*100) for lo,hi in bn))
Z=np.load("bk.npz",allow_pickle=True);dd=pd.to_datetime([str(x) for x in Z["d"]]);cc=[str(x) for x in Z["c"]]
nm={"005930":"삼성전자","000660":"SK하이닉스","042700":"한미반도체","000990":"DB하이텍","058470":"리노공업","240810":"원익IPS","036930":"주성엔지니어링","039030":"이오테크닉스"}
intra=Z["intra"];uu=pd.Series(u,ix).reindex(dd).fillna(0).values;s0=(dd>="2016-10-01")
print("-- 실제 반도체 주식의 낮 수익(비용 전): 미국 -0.5%↓ 다음날 / +0.5%↑ 다음날")
ks=[]
for c,n in nm.items():
    if c in cc:
        z=intra[:,cc.index(c)];ks.append(np.where(np.abs(z)<.3,z,np.nan));p=ks[-1];print("%-8s %+.2f / %+.2f"%(n,np.nanmean(p[s0&(uu<-.005)])*100,np.nanmean(p[s0&(uu>.005)])*100))
b=np.nanmean(np.stack(ks,1),axis=1);print("8종목 평균 %+.2f / %+.2f"%(np.nanmean(b[s0&(uu<-.005)])*100,np.nanmean(b[s0&(uu>.005)])*100))
def combo(n,night,day,label):
    x=X[n];e=E0.copy();on,dy,c=x["on"],x["dy"],x["cost"]/2
    # day[i]: i일 낮 보유, night[i]: i일 밤 보유. 상태가 바뀔 때만 비용
    pv=0
    r=np.zeros(len(ix));tn=0
    for i in range(len(ix)):
        if day[i]!=pv:r[i]-=c[i];tn+=1
        g=(1+(dy[i] if day[i] else 0))
        if night[i]!=day[i]:r[i]-=c[i];tn+=1
        # 밤 수익은 다음날에 귀속해도 총합 동일
        r[i]=(1+r[i])*g*(1+(on[i] if night[i] else 0))-1;pv=night[i]
    q=st(r);print("%-9s %-44s 연 %5.1f/%4.0f 전%5.1f 후%5.1f  매매 연 %.0f번 최고10일빼면 %.1f"%(n,label,*q,tn/len(ix)*245,st(np.where(r>=np.sort(r[a])[-10],0,r))[0]));return r
A1=np.ones(len(ix),bool);x=D["091160"]
for n in("KODEX200","레버리지","200IT","반도체","2차전지","코스닥150"):
    c=[k for k,v in N.items() if v==n][0];f=feats(D[c])
    combo(n,A1,A1,"계속 보유")
    combo(n,A1,~(u>.005),"보유하되 미국+0.5%↑ 다음날 낮만 빼기")
    combo(n,A1,~(u>.01),"보유하되 미국+1%↑ 다음날 낮만 빼기")
    combo(n,A1,u<-.005,"밤 항상 + 낮은 미국-0.5%↓만")
    combo(n,A1,u<0,"밤 항상 + 낮은 미국 하락만")
    combo(n,f["120일선위"],(u<-.005),"밤 120일선위 + 낮 미국-0.5%↓")
    combo(n,f["양봉"]&(wd!=4),(u<-.005),"밤 양봉·금요일빼기 + 낮 미국-0.5%↓")
    combo(n,f["종가 저가권"]&(wd!=4),(u<-.005),"밤 저가마감·금요일빼기 + 낮 미국-0.5%↓")
    combo(n,wd!=4,(u<-.005),"밤 금요일빼기 + 낮 미국-0.5%↓")
    combo(n,wd!=4,~(u>.005),"금요일밤·미국상승 다음날 낮 빼고 보유")
