from flex import *
O_=np.vstack([p_[:1],p_[:-1]])*(1+Gp);C_=p_;H_=p_*hr;L_=p_*lr;L_=np.maximum(L_,1e-9);H_=np.maximum(H_,np.maximum(O_,C_));L_=np.minimum(L_,np.minimum(O_,C_));VV=V.astype(float)
@nb.njit(cache=True,error_model='numpy')
def det(O,H,L,C,V,pool,st):
    T,K=C.shape;R=np.zeros((9,T,K),np.bool_)
    for k in range(K):
        for i in range(max(st,130),T):
            if not pool[i,k]:continue
            v20=V[i-20:i,k].mean()+1.;c=C[i,k];pc=C[i-1,k]
            # 0 박스권 돌파: 40일 고저 폭 15% 이내
            a=H[i-40:i,k].max();b=L[i-40:i,k].min()
            if a/b-1<.15 and c>a and V[i,k]>1.5*v20:R[0,i,k]=True
            # 1 깃발형: 20일 안 +20% 급등 뒤 3~12일 눌림(20~50%) , 거래 감소, 눌림 고점 돌파
            for m in range(3,13):
                j=i-m;q=max(0,j-20);t=H[j,k];lo=L[q:j+1,k].min()
                if t<H[q:i,k].max() or t/lo-1<.20:continue
                w=L[j+1:i,k].min();re=(t-w)/(t-lo);tp=H[j+1:i,k].max()
                if .15<=re<=.5 and V[j+1:i,k].mean()<V[j-5:j+1,k].mean()*.7 and c>tp and pc<=tp:R[1,i,k]=True;break
            # 꼭짓점(양옆 3일), 최근 90일
            lp=[0 for _ in range(0)];hp=[0 for _ in range(0)]
            for x in range(i-90,i-3):
                if L[x,k]<=L[x-3:x+4,k].min():lp.append(x)
                if H[x,k]>=H[x-3:x+4,k].max():hp.append(x)
            # 2 쌍바닥
            if len(lp)>=2:
                y=lp[-1]
                for x in lp[:-1]:
                    if y-x>=10 and abs(L[x,k]/L[y,k]-1)<.03:
                        nk=H[x:y+1,k].max();mn=min(L[x,k],L[y,k])
                        if nk/mn-1>=.08 and mn<=L[i-90:i,k].min()*1.02 and c>nk and pc<=nk:R[2,i,k]=True;break
            # 3 역헤드앤숄더
            if len(lp)>=3:
                x,y,z=lp[-3],lp[-2],lp[-1]
                if L[y,k]<L[x,k]*.97 and L[y,k]<L[z,k]*.97 and abs(L[x,k]/L[z,k]-1)<.06:
                    nk=max(H[x:y+1,k].max(),H[y:z+1,k].max())
                    if c>nk and pc<=nk:R[3,i,k]=True
            # 4 상승삼각형
            if len(hp)>=2 and len(lp)>=2:
                x,y=hp[-2],hp[-1]
                if y-x>=8 and abs(H[x,k]/H[y,k]-1)<.02 and L[lp[-1],k]>L[lp[-2],k]*1.02:
                    t=max(H[x,k],H[y,k])
                    if c>t and pc<=t:R[4,i,k]=True
            # 5 컵앤핸들: 60~120일 전 고점 근처로 회복, 컵 깊이 12~40%, 손잡이 5~15일 눌림 뒤 돌파
            w=H[i-15:i-4,k].max();ls=H[i-120:i-40,k].max();cp=L[i-100:i-15,k].min()
            if abs(w/ls-1)<.05 and .12<1-cp/w<.40 and L[i-14:i,k].min()>w*.85 and c>w and pc<=w:R[5,i,k]=True
            # 6 변동폭 축소 뒤 돌파
            r1=H[i-60:i-40,k].max()/L[i-60:i-40,k].min();r2=H[i-40:i-20,k].max()/L[i-40:i-20,k].min();r3=H[i-20:i,k].max()/L[i-20:i,k].min()
            if r1>r2 and r2>r3 and r3<1.12 and c>H[i-20:i,k].max() and V[i,k]>1.5*v20:R[6,i,k]=True
            o,h,l=O[i,k],H[i,k],L[i,k]
            if h>l and pc/C[i-11,k]-1<-.10:
                if min(c,o)-l>2*abs(c-o) and h-max(c,o)<(h-l)*.25 and (h-l)/c>.03 and l<=L[i-20:i,k].min()*1.01:R[7,i,k]=True   # 7 망치형
                if c>o and pc<O[i-1,k] and c>=O[i-1,k] and o<=pc and V[i,k]>V[i-1,k]:R[8,i,k]=True   # 8 상승장악형
    return R
NM=["박스권 돌파","깃발형","쌍바닥","역헤드앤숄더","상승삼각형","컵앤핸들","변동폭 축소 돌파","바닥 망치형","바닥 상승장악형"]
if __name__=="__main__":
    AL=PO_["전체"];DD=det(O_,H_,L_,C_,VV,AL,M[0]-1);n=T;pd.set_option("display.width",230);opn=O_;bm={}
    F={}
    for h in(5,20,60):x=np.full(p_.shape,np.nan);x[:n-h-1]=opn[1+h:]/opn[1:n-h]-1;x[:-1][~Tr[1:]]=np.nan;F[h]=x
    mkt=pd.Series(np.nanmean(np.where(AL,(1+Gp)*(1+In)-1,np.nan),axis=1)).fillna(0);I=(1+mkt).cumprod();bull=(I>I.rolling(60).mean()).values
    for b in("소형","중형","대형"):
        P=PO_[b];o=[];B={h:np.nanmean(np.where(P,F[h],np.nan),axis=1) for h in F}
        for q,nm in enumerate(NM):
            y=DD[q]&P;i,k=np.nonzero(y);r=[nm,len(i)]
            for h in F:
                x=F[h][i,k];ok=np.isfinite(x);ex=(x-B[h][i])[ok];r+=[round(np.nanmean(x)*100,2),round(ex.mean()*100,2)]
                if h==20:
                    ii=i[ok];r+=[round(ex[ii<Y21].mean()*100,2),round(ex[ii>=Y21].mean()*100,2),round((x[ok]>.01).mean()*100)]
                if h==20:u=bull[ii];r+=[round(ex[u].mean()*100,2),round(ex[~u].mean()*100,2)]
            o.append(r)
        print("####",b,"풀 평균 5/20/60일",[round(np.nanmean(F[h][P&(np.arange(n)[:,None]>=M[0])])*100,2) for h in F]);print(pd.DataFrame(o,columns="패턴 건 5일 5초과 20일 20초과 ~20초과 21~초과 20승률 강세장초과 약세장초과 60일 60초과".split()).to_string(index=False))
    R=[]
    for b in("소형","중형","대형"):
        for q,nm in list(enumerate(NM))+[(9,"무패턴")]:
            sg=(DD[q]&PO_[b]) if q<9 else PO_[b]
            for x,a in {"20일":(0,0,0,0,20),"60일":(0,0,0,0,60),"+10%/60일":(.10,0,0,0,60),"+20%/120일":(.20,0,0,0,120),"+20/-10/60일":(.20,.10,0,0,60),"+15%부터 고점-10%":(0,0,.15,.10,250)}.items():
                for mm,g in (("항상",None),("강세장만",bull)):
                    s_=sg if g is None else sg&g[:,None];z=[]
                    for ord_ in OR[:3]:e,nt,nw,sr,ag=sx(s_,ord_,Gp,In,IH,VOL,Al,Tr,Ls,last,TX,M[0],S.COMM+SLP[b],10,*[float(v) for v in a[:4]],a[4],False,False);z.append([*met(e),nw/max(nt,1)*100,sr/max(nt,1)*100,nt/10.7])
                    R.append([b,nm,x,mm,*np.mean(z,axis=0)])
    R=pd.DataFrame(R,columns="크기 패턴 매도 장세 연 낙폭 전 후 후낙폭 승률 건당 건수".split());R.to_pickle("patd.pkl")
    print(R.nlargest(15,"연").round(1).to_string(index=False));print(">14.1",(R["연"]>14.1).sum(),len(R));t=R[R["패턴"]!="무패턴"].nlargest(10,"전");print("전상위10",t["전"].mean(),t["후"].mean())
    print(R.pivot_table(index="패턴",columns=["크기","장세"],values="연",aggfunc="median").round(1).to_string())
