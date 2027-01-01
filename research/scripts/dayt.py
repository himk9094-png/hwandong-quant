from liqb import *
pd.set_option("display.width",220)
hr,lr=Z["hr"].astype(float),Z["lr"].astype(float);C1=1+Gp;Cc=C1*(1+In);Hh=Cc*hr;Ll=Cc*lr   # 전일 종가=1 기준 시·종·고·저
rg=prev(hr-lr);valid=Tr&Al&~Ls&(Gp<.28)&(Gp>-.28);valid[:M[0]]=False
nx=np.full(Gp.shape,np.nan);nx[:-1]=Gp[1:];nxok=np.zeros(Gp.shape,bool);nxok[:-1]=Tr[1:]
def top(pool,x,a):r=pd.DataFrame(np.where(pool,x,np.nan)).rank(axis=1,pct=True,ascending=False).values;return pool&(r<=a)
nz=lambda a:np.nan_to_num(a.astype(float),nan=0.)
yrs=(pd.Timestamp(d[-1])-pd.Timestamp(d[M[0]])).days/365.25;y1=(pd.Timestamp("2021-01-01")-pd.Timestamp(d[M[0]])).days/365.25
def port(sel,r,fill,cost,n,rank):   # sel: 전일까지 정보로 뽑은 후보, r: 비용 전 수익, 1/n씩
    e=np.ones(T);g=[];w=0;k_=0
    for i in range(M[0],T):
        k=np.flatnonzero(sel[i])
        if len(k)>n:k=k[np.argsort(-rank[i,k],kind="stable")[:n]]
        k=k[fill[i,k]&np.isfinite(r[i,k])];x=r[i,k];c=cost+TX[i];net=(1+x)*(1-c)-1;e[i]=1+net.sum()/n;g.extend(x);w+=(net>0).sum()
    q=np.cumprod(e[M[0]:]);j=Y21-M[0];f=lambda v,y:(max(v,1e-9)**(1/y)-1)*100
    return [f(q[-1],yrs),(q/np.maximum.accumulate(q)-1).min()*100,f(q[j-1],y1),f(q[-1]/q[j-1],yrs-y1),w/max(len(g),1)*100,np.mean(g)*100 if g else 0,len(g)/yrs]
if __name__=="__main__":
    co=2*S.COMM;print("== 풀별 하루 평균(비용 전, %): 밤사이(종가→시가) / 장중(시가→종가) | 왕복비용 세금 .2+수수료 .03+슬리피지")
    LQ={"전부":lambda p:p,"거래대금 상위20%":lambda p:top(p,V20,.2),"회전율 상위20%":lambda p:top(p,TO,.2)};P0={}
    for a in PO_:
        for b,f in LQ.items():
            q=prev(f(PO_[a]));q[0]=False;P0[a,b]=q;w=q&valid;print("%s %-10s 밤 %+.3f 장중 %+.3f | 21~ 밤 %+.3f 장중 %+.3f | 장중 고가 평균 +%.1f%% 저가 %.1f%%"%(a,b,Gp[w].mean()*100,In[w].mean()*100,Gp[Y21:][w[Y21:]].mean()*100,In[Y21:][w[Y21:]].mean()*100,((Hh/C1)[w].mean()-1)*100,((Ll/C1)[w].mean()-1)*100))
    pr=lambda a:prev(np.where(np.isfinite(a),a,0) if a.dtype!=bool else a)
    SG={"신호없음":np.ones(Gp.shape,bool),"거래대금 2배↑":pr(SURG)>2,"거래대금 5배↑":pr(SURG)>5,"20일신고가+대금2배":pr(H20&(SURG>2)),"60일신고가+대금2배":pr(H60&(SURG>2)),"볼린저상단":pr(BBU),"전일 +10%↑":prev(In*0+ (Cc-1))>.10,"전일 -5%↓":prev(Cc-1)<-.05,"RSI2<10+120선위":pr((Q[2]<10)&(p_>M120)),"골든5/20":pr(GCR),"UT3":pr(UT3),"정배열":pr((p_>M120)),"갭 +2~8%":(Gp>.02)&(Gp<.08),"갭 -3%↓":Gp<-.03}
    def tpsl(tp,sl):
        o=In.copy();hi,lo=Hh/C1-1,Ll/C1-1;o=np.where(hi>=tp,tp,o) if tp else o;return np.where(lo<=-sl,-sl,o) if sl else o
    R=[];al1=np.ones(Gp.shape,bool);rk=prev(np.nan_to_num(V20)).astype(float)
    META={"시가→종가":(tpsl(0,0),al1),"+3/-2%":(tpsl(.03,.02),al1),"+5/-3%":(tpsl(.05,.03),al1),"+10/-3%":(tpsl(.10,.03),al1)}
    for k in(.5,1.):t=C1+k*rg;META[f"변동성돌파{k}→종가"]=(Cc/t-1,(Hh>=t)&(rg>0)&(t<1.28))
    t=C1+.5*rg;META["변동성돌파0.5→다음시가"]=(Cc*(1+nx)/t-1,(Hh>=t)&(rg>0)&nxok&(t<1.28))
    # 종가베팅: i일 종가 매수(종가 정보 사용) → i+1 시가 매도
    for (a,b),q in P0.items():
        for s_,sg in SG.items():
            sel=q&valid&sg
            for mt,(r,fl) in META.items():
                for sp in(0.,.0005,.0015):R.append([a,b,s_,mt,sp,*port(sel,r,fl,co+2*sp,5,rk)])
            if s_.startswith("갭"):continue
            now=np.vstack([sg[1:],sg[-1:]]) if s_!="신호없음" else sg   # 오늘 종가로 판단
            sel=q&valid&now&(Cc<1.28)
            for sp in(0.,.0005,.0015):R.append([a,b,s_,"종가→다음시가",sp,*port(sel,nx,nxok,co+2*sp,5,rk)])
        print(a,b,len(R),flush=True)
    R=pd.DataFrame(R,columns="풀 유동성 신호 방식 슬립 연 낙폭 전 후 승률 건당총 건수".split());R.to_pickle("dayt.pkl")
    sh=lambda x:print(x.round(2).to_string(index=False))
    for sp in(0.,.0005,.0015):
        x=R[(R["슬립"]==sp)&(R["방식"]!="종가→다음시가")];y=R[(R["슬립"]==sp)&(R["방식"]=="종가→다음시가")];print("슬립",sp,"데이",len(x),"플러스",(x["연"]>0).sum(),">14.1",(x["연"]>14.1).sum(),"| 종베",len(y),(y["연"]>0).sum(),(y["연"]>14.1).sum())
    x=R[(R["슬립"]==.0015)];sh(x[x["방식"]!="종가→다음시가"].nlargest(12,"연"));sh(x[x["방식"]=="종가→다음시가"].nlargest(8,"연"))
    print(x.pivot_table(index="방식",columns=["풀","유동성"],values="연",aggfunc="median").round(0).to_string());print(x.pivot_table(index="방식",columns=["풀","유동성"],values="건당총",aggfunc="median").round(2).to_string())
    q=x[x["방식"]!="종가→다음시가"].nlargest(10,"전");print("전 상위10",q["전"].mean(),"→ 후",q["후"].mean());sh(q)
