import io,contextlib,itertools
with contextlib.redirect_stdout(io.StringIO()):
    from panic2 import *
from numba import njit
kg,ki,kr=E["KODEX200"]
@njit(cache=True)
def sim2(C,gap,lo,hi,ret,tr,al,tax,kg,ki,i0,i1,slots,stop,trail,H,slip,sslip,comm,park,pc):
    cash=1.;K=np.full(slots,-1,np.int64);V=np.zeros(slots);L=np.zeros(slots);PK=np.zeros(slots);A=np.zeros(slots,np.int64);E0=np.zeros(slots);eq=np.ones(i1-i0+1);R=np.zeros((60000,5));n=0;inv=np.zeros(i1-i0+1);I0=np.zeros(slots)
    for i in range(i0,i1+1):
        if park:cash*=1+kg[i]
        if i>i0:
            tot=cash+V.sum()
            for c in C[i-1]:
                if c<0 or not tr[i,c] or gap[i,c]>.25 or (K==c).any():continue
                f=-1
                for s in range(slots):
                    if K[s]<0:f=s;break
                if f<0:break
                a=min(tot/slots,cash)
                if a<=1e-9:break
                cash-=a;K[f]=c;V[f]=a*(1-comm-slip-(pc if park else 0));E0[f]=a;L[f]=1./(1+gap[i,c]);PK[f]=1.;A[f]=-1;I0[f]=i
        for s in range(slots):
            c=K[s]
            if c<0:continue
            if not al[i,c]:
                R[n,0]=i;R[n,1]=-1.;R[n,2]=A[s];R[n,3]=c;R[n,4]=I0[s];n+=1;V[s]=0;K[s]=-1;continue
            fr=A[s]==-1;l0=L[s];u=V[s] if fr else V[s]/l0;st=max(1-stop,PK[s]*(1-trail));O=l0*(1+gap[i,c]);lw=l0*(1+lo[i,c]);Cc=l0*(1+ret[i,c]);out=0.;A[s]=1 if fr else A[s]+1
            if tr[i,c]:
                if (not fr) and O<=st:out=O*(1-slip)
                elif lw<=st:out=st*(1-sslip)
                elif A[s]>=H:out=Cc*(1-slip)
            if out>0:
                g=u*out*(1-comm-tax[i]);cash+=g*(1-(pc if park else 0));R[n,0]=i;R[n,1]=g/E0[s]-1;R[n,2]=A[s];R[n,3]=c;R[n,4]=I0[s];n+=1;V[s]=0;K[s]=-1
            else:L[s]=Cc;V[s]=u*Cc;PK[s]=max(PK[s],l0*(1+hi[i,c]))
        if park:cash*=1+ki[i]
        eq[i-i0]=cash+V.sum();inv[i-i0]=V.sum()/eq[i-i0]
    return eq,R[:n],inv
def g2(c,slots,stop,tl,H,slip=.0025,ss=.005,park=False):
    e,r,inv=sim2(c,C.gap,C.lo,C.hi,C.ret,C.tr,C.al,C.tax,kg,ki,i0,i1,slots,stop,tl,H,slip,ss,.00015,park,.0005);return (f(e[-1],yy),(e/np.maximum.accumulate(e)-1).min()*100,f(e[Y21-i0],ya),f(e[-1]/max(e[Y21-i0],1e-9),yy-ya)),e,r,inv
s4=lambda z:"%.0f/%.0f(앞%.0f 뒤%.0f)"%z
print("이하 밀림 한쪽 0.25%, 손절 0.5%. 기준 규칙: 급락20%·고점비순 10칸 추적20% 40일")
c=cand(a&P20,ra);z,e,r,inv=g2(c,10,.2,.2,40);print("기준",s4(z),"거래",len(r),"승률 %.0f 건당 %+.1f 이긴 %+.1f 진 %+.1f"%((r[:,1]>0).mean()*100,r[:,1].mean()*100,r[r[:,1]>0,1].mean()*100,r[r[:,1]<=0,1].mean()*100),"주식 보유 비중 %.0f%%"%(inv.mean()*100))
print("문턱",{t:s4(g2(cand(a&B(os_>=t),ra),10,.2,.2,40)[0]) for t in(.05,.08,.1,.12,.15,.18,.2,.22,.25,.3,.4)})
print("RSI기준",{t:s4(g2(cand((R14<=t)&P20,ra),10,.2,.2,40)[0]) for t in(20,25,30,35,40,100)})
print("보유일",{h:s4(g2(c,10,.2,.2,h)[0]) for h in(5,10,20,30,40,50,60,80)});print("추적폭",{t:s4(g2(c,10,1.,t,40)[0]) for t in(.1,.15,.2,.25,.3,.4,1.)});print("칸수",{n:s4(g2(cand(a&P20,ra,60),n,.2,.2,40)[0]) for n in(5,10,15,20,30)})
print("종목범위",{n:s4(g2(cand(a&P20&m,ra),10,.2,.2,40)[0]) for n,m in {"코스피":kp,"코스닥":~kp,"흑자":ni>0,"적자":ni<0,"대형":cr>2/3,"중형":(cr>1/3)&(cr<=2/3),"소형":cr<=1/3,"대금50억↑":v20>=5e9}.items()})
S_=[];
for k in range(200):
    x=np.random.default_rng(k);rk=ra+np.where(np.isfinite(ra),x.normal(0,.08,ra.shape),0);S_.append(g2(cand(a&P20,rk),10,.2,.2,40)[0])
S_=np.array(S_);print("순위를 조금씩 흔든 200번: 연 중앙 %.1f, 하위10%% %.1f, 최저 %.1f, 낙폭 중앙 %.0f, 앞 중앙 %.1f 뒤 중앙 %.1f"%(np.median(S_[:,0]),np.quantile(S_[:,0],.1),S_[:,0].min(),np.median(S_[:,1]),np.median(S_[:,2]),np.median(S_[:,3])))
o=np.argsort(-r[:,1]);print("최고 거래",[(d[int(r[j,4])],round(r[j,1]*100)) for j in o[:8]]);
# 급락 덩어리별 성과
q=pd.DataFrame(r,columns=["i","r","h","k","e"]);q["ep"]=[d[int(x)][:6] for x in q.e];print("산 달별 평균수익%(건수)",{k:(round(v.r.mean()*100),len(v)) for k,v in q.groupby("ep")})
b=(q.sort_values("r",ascending=False).r);print("최고 거래 10건 빼면 건당 평균 %+.1f, 20건 빼면 %+.1f"%(b[10:].mean()*100,b[20:].mean()*100))
print("\n노는 돈을 KODEX200에 넣으면"); 
for n,(cc,kw) in {"기준":(c,(10,.2,.2,40)),"20칸":(cand(a&P20,ra,60),(20,.2,.2,40)),"문턱10%":(cand(a&P10,ra),(10,.2,.2,40)),"문턱15%":(cand(a&B(os_>=.15),ra),(10,.2,.2,40)),"문턱30%":(cand(a&B(os_>=.3),ra),(10,.2,.2,40)),"60일":(c,(10,.2,.2,60)),"20일":(c,(10,.2,.2,20))}.items():print(n,s4(g2(cc,*kw,park=True)[0]),"| 현금 대기",s4(g2(cc,*kw)[0]))
S_=np.array([g2(cand(a&P20,ra+np.where(np.isfinite(ra),np.random.default_rng(k).normal(0,.08,ra.shape),0)),10,.2,.2,40,park=True)[0] for k in range(100)]);print("흔든 100번+KODEX200 대기: 연 중앙 %.1f 하위10%% %.1f 낙폭 중앙 %.0f 앞 %.1f 뒤 %.1f"%(np.median(S_[:,0]),np.quantile(S_[:,0],.1),np.median(S_[:,1]),np.median(S_[:,2]),np.median(S_[:,3])))
print("오늘 상태: 과매도 비율",[(d[i],round(os_[i]*100)) for i in range(T-8,T)])
