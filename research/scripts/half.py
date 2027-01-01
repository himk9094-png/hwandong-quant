# 10년 근사: 하루를 시가·종가 두 점으로 본 반나절봉(진짜 4시간봉 아님). 시가 신호→그날 종가 체결, 종가 신호→다음날 시가 체결
from secbt import *
import gc as G_
rk0=dict(zip(x.code,x.r));_c=nm["OCI"];_j=dt.searchsorted(pd.Timestamp("2024-06-03"));_k=ix[_c];_r=pd.Series(ret[_j:,_k],d[_j:]);_p=pd.Series(C[_j-1:,_k],d[_j-1:]).pct_change().iloc[1:];_z=(_p-_r.fillna(0));print("OCI 가격기준",C[-1,_k]/C[_j-1,_k],"ret기준",np.prod(1+_r.fillna(0)));print(pd.DataFrame({"p":_p,"r":_r})[_z.abs()>.02])
kp=[ix[c] for c,r in rk0.items() if r<=300 and c in ix];ret,gap,intra,ok,al,ls=[v[:,kp].copy() for v in(ret,gap,intra,ok,al,ls)];cs=[cs[k] for k in kp];ix={c:i for i,c in enumerate(cs)}
for v in("P","M","R","R1","O","H","Lo","C","V","v20","vr","pos","m","K","RL","RULES","h20","h60","h250","l10","l20","rk","mc","B","liq","nxt","nd","clean","C0"):globals().pop(v,None)
G_.collect()
g=np.where(np.isfinite(gap),gap,0);it=np.where(np.isfinite(intra)&ok,intra,0);n2=2*T
rr=np.empty((n2,len(cs)));rr[0::2]=np.where(ok,g,0);rr[1::2]=np.where(ok,it,0);P2=np.cumprod(1+rr,axis=0)
D2=pd.DataFrame(P2);m2={n:D2.rolling(n).mean().values for n in(20,60,120,200)};dl=pd.DataFrame(rr);u=dl.clip(lower=0).ewm(alpha=1/14,adjust=False).mean();q=(-dl.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean();R2=(100*u/(u+q)).values
def U(n):return (R2>n)&(np.vstack([R2[:1],R2[:-1]])<=n)
a=m2[20]>m2[60];gc=a&~np.vstack([a[:1],a[:-1]])
RR={"보유":None,"20/60골든":(gc,~a),"120선":(P2>m2[120],P2<m2[120]),"RSI30→70":(U(30),R2>=70),"200선+RSI35→55":((P2>m2[200])&(R2<35),R2>55),"RSI50↑+20>60":(U(50)&a,~a)}
def ac(k,rl):
    e=1.;h=rl is None;w=h;c=S.COMM+.001;eq=np.empty(T-i0)
    for j in range(2*i0,n2):
        i=j//2;fl=ok[i,k]
        if h:e*=1+rr[j,k]
        if fl and w!=h:e*=1-c-(0 if w else tax[i]);h=w
        elif rl is not None and fl:
            if h and rl[1][j,k]:w=False
            elif not h and rl[0][j,k]:w=True
        if j%2:eq[i-i0]=e
    return eq
t={"중상":[ix[nm[a]] for _,a,b in PK if a],"중하":[ix[nm[b]] for _,a,b in PK if b],"51~150 전부":[ix[c] for c,r in rk0.items() if 51<=r<=150 and c in ix],"151~300 전부":[ix[c] for c,r in rk0.items() if 151<=r<=300 and c in ix]}
for l,ks in t.items():
    print("==",l)
    for r,v in RR.items():E=np.array([ac(k,v) for k in ks]);z=stat(E.mean(0));print("  %-14s 연%5.1f 낙폭%4.0f ~20 %5.1f 21~24 %5.1f 25 %5.1f 26 %5.1f"%(r,*z),flush=True)
