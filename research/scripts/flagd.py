from patd import *
@nb.njit(cache=True,error_model='numpy')
def flag(H,L,C,V,pool,st,pole,rlo,rhi,vol,mmin,mmax,look):
    T,K=C.shape;R=np.zeros((T,K),np.bool_)
    for k in range(K):
        for i in range(max(st,60),T):
            if not pool[i,k]:continue
            c=C[i,k];pc=C[i-1,k]
            for m in range(mmin,mmax+1):
                j=i-m;q=max(0,j-look);t=H[j,k];lo=L[q:j+1,k].min()
                if t<H[q:i,k].max() or t/lo-1<pole:continue
                w=L[j+1:i,k].min();re=(t-w)/(t-lo);tp=H[j+1:i,k].max()
                if rlo<=re<=rhi and V[j+1:i,k].mean()<V[j-5:j+1,k].mean()*vol and c>tp and pc<=tp:R[i,k]=True;break
    return R
F={}
for h in(20,60):x=np.full(p_.shape,np.nan);x[:T-h-1]=O_[1+h:]/O_[1:T-h]-1;x[:-1][~Tr[1:]]=np.nan;F[h]=x
B={(b,h):np.nanmean(np.where(PO_[b],F[h],np.nan),axis=1) for b in("소형","중형","대형") for h in F}
def tst(y,b,h=20):
    i,k=np.nonzero(y);x=F[h][i,k]-B[b,h][i];ok=np.isfinite(x);x,i=x[ok],i[ok];m=pd.Series(x).groupby(i//21).mean();return len(x),x.mean()*100,m.mean()/m.std()*len(m)**.5,x[i<Y21].mean()*100,x[i>=Y21].mean()*100
base=dict(pole=.20,rlo=.15,rhi=.5,vol=.7,mmin=3,mmax=12,look=20);VR=[("기준",{})]+[(f"급등 {p:.0%}",dict(pole=p)) for p in(.10,.15,.30,.40,.60)]+[("되돌림 ~38%",dict(rhi=.38)),("되돌림 ~62%",dict(rhi=.62)),("되돌림 30~60%",dict(rlo=.3,rhi=.6)),("거래량 조건 없음",dict(vol=99.)),("거래량 절반↓",dict(vol=.5)),("눌림 3~6일",dict(mmax=6)),("눌림 6~20일",dict(mmin=6,mmax=20)),("급등 기간 10일",dict(look=10)),("급등 기간 40일",dict(look=40))]
print("20일 초과수익: 건, 평균, t(월단위), ~20, 21~");FL={}
for nm,v in VR:
    a={**base,**v};y=flag(H_,L_,C_,VV,PO_["전체"],M[0]-1,a["pole"],a["rlo"],a["rhi"],a["vol"],a["mmin"],a["mmax"],a["look"]);FL[nm]=y
    print("%-14s"%nm," | ".join("%s %4d %+.2f t%.1f %+.2f %+.2f"%(b,*tst(y&PO_[b],b)) for b in("소형","중형","대형")))
def pf(sg,slp,a,n=10,ords=3):
    z=[]
    for o in OR[:ords]:e,nt,nw,sr,ag=sx(sg,o,Gp,In,IH,VOL,Al,Tr,Ls,last,TX,M[0],S.COMM+slp,n,*[float(v) for v in a[:4]],a[4],False,False);z.append([*met(e),nw/max(nt,1)*100,sr/max(nt,1)*100,nt/10.7])
    return np.mean(z,axis=0).round(1)
EXX={"20일":(0,0,0,0,20),"40일":(0,0,0,0,40),"60일":(0,0,0,0,60),"+10%/60일":(.10,0,0,0,60),"+20%/60일":(.2,0,0,0,60),"+15%부터 고점-10%":(0,0,.15,.10,250)}
print("포트폴리오 연 낙폭 ~20 21~ 낙폭21 승률 건당 건수")
SD=PO_["소형"]|PO_["대형"]
for nm in("기준","급등 15%","급등 30%","거래량 조건 없음","되돌림 ~62%"):
    for x,a in EXX.items():print(nm,x,"소형",pf(FL[nm]&PO_["소형"],.005,a),"대형",pf(FL[nm]&PO_["대형"],.001,a),"소+대",pf(FL[nm]&SD,.003,a))
# 무작위 대조: 같은 풀, 같은 빈도
for b,slp,x in(("소형",.005,"+15%부터 고점-10%"),("대형",.001,"20일"),("대형",.001,"40일")):
    q=(FL["기준"]&PO_[b])[M[0]:].sum()/PO_[b][M[0]:].sum();r=[pf(PO_[b]&(np.random.default_rng(100+s).random(p_.shape)<q),slp,EXX[x],ords=1)[0] for s in range(40)];v=pf(FL["기준"]&PO_[b],slp,EXX[x])[0];print("무작위",b,x,"평균 %.1f 최고 %.1f"%(np.mean(r),max(r)),"깃발",v,"이긴 비율",np.mean(np.array(r)<v))
