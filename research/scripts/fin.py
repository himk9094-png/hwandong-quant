import pickle
s=open("alt.py").read().split('if __name__=="__main__":')[0];exec(s)
RK=pickle.load(open("rk.pkl","rb"));M=base["M"];Qb=base["Q"]
RK.update(dict(rank(("S","pct",i+3)) for i in M if i+3<len(dates)))
def go(s,days,n,tp,slip=.005,rk=None,mode="pct"):
    S.SLIP=slip;rk=rk or RK
    r=S.sim(m,F,s,"Q",n,close_tp=tp,targets={i:rk[("S",mode,i)][s] for i in days},red=True,rebalance_days=days);S.SLIP=.005;e=r["curve"];h=e[e.index<"2021-01-01"]
    return (r["cagr"]*100,r["mdd"]*100,sub(h,"2016-01-01"),sub(e,"2021-01-01"),sub(e,"2023-01-01"),r["yearly"]["2026"],r["cost"]*100),e,r
P=lambda nm,L:print(f"{nm:42s} 연 {np.mean([x[0] for x in L]):+.1f} ({min(x[0] for x in L):.0f}~{max(x[0] for x in L):.0f}) 낙폭 {np.mean([x[1] for x in L]):.0f} ~20 {np.mean([x[2] for x in L]):+.1f} 21~ {np.mean([x[3] for x in L]):+.1f} ({min(x[3] for x in L):.0f}~{max(x[3] for x in L):.0f}) 23~ {np.mean([x[4] for x in L]):+.1f} 26 {np.mean([x[5] for x in L]):+.1f} 비용 {np.mean([x[6] for x in L]):.1f}",flush=True)
sh=lambda D,k:[i+k for i in D if i+k<len(dates)]
print("[슈퍼가치, 교체일 첫~셋째 거래일 평균 / 분기는 시작 월 3가지 x 거래일 3가지]")
def qs(k):
    return [sh(M[o::3],k) for o in range(3)]
for n in (10,20):
  for tp in (.1,.2,.3):
    for f in "WM": P(f"슈퍼가치 {f} {n} +{tp*100:.0f}",[go(3,sh(base[f],k),n,tp)[0] for k in range(3)])
    P(f"슈퍼가치 Q {n} +{tp*100:.0f}",[go(3,d,n,tp)[0] for k in range(3) for d in qs(k)])
for f,n,tp in (("W",10,.1),("M",10,.2)): P(f"초소형 {f} {n} +{tp*100:.0f}",[go(0,sh(base[f],k),n,tp)[0] for k in range(3)])
P("초소형 Q 10 +20",[go(0,d,10,.2)[0] for k in range(3) for d in qs(k)])
P("슈퍼퀄 Q 20 +20",[go(6,d,20,.2)[0] for k in range(3) for d in qs(k)])
P("파마LSV Q 20 +20",[go(2,d,20,.2)[0] for k in range(3) for d in qs(k)])
for sl in (.01,.015):
    P(f"슬리피지{sl*100} 슈퍼가치 Q 20 +20",[go(3,d,20,.2,sl)[0] for k in range(3) for d in qs(k)])
    P(f"슬리피지{sl*100} 슈퍼가치 W 10 +10",[go(3,sh(base["W"],k),10,.1,sl)[0] for k in range(3)])
# 앱 기준 분기(4·6·9·12)
P("슈퍼가치 앱분기 20 +20",[go(3,sh(Qb,k),20,.2)[0] for k in range(3)])
x,e,r=go(3,Qb,20,.2);print("연도별",r["yearly"],"투자",round(r["invested"]*100))
# 금액 기준
P("금액기준 슈퍼가치 앱분기 20 +20",[go(3,sh(Qb,k),20,.2,mode="abs")[0] for k in range(3)])
# 🟡 빼기
R2={}
for k in range(3):
    for i in sh(Qb,k):
        v0=S.factors
        S.factors=lambda m_,F_,i_,trade_ok=None,risk=False:v0(m_,F_,i_,trade_ok=trade_ok,risk=True)
        a_,b_=rank(("S","pct",i));S.factors=v0;R2[a_]=b_
P("슈퍼가치 앱분기 20 +20 희석공시 빼기",[go(3,sh(Qb,k),20,.2,rk=R2)[0] for k in range(3)])
# 벤치마크
rt=m["ret"].fillna(0).values;mcv=np.nan_to_num(MC);st=Qb[0]
for nm,msk in (("코스피",KO),("코스닥",~KO)):
    q=[1.]
    for i in range(st,len(dates)):
        w_=mcv[i-1]*msk[i-1]*AL[i-1];q.append(q[-1]*(1+(w_*rt[i]).sum()/w_.sum()))
    b_=pd.Series(q[1:],index=pd.to_datetime(dates[st:]));yy=b_.resample("YE").last().pct_change()*100
    print(nm,"시총가중 연 %.1f 낙폭 %.0f 21~ %.1f 23~ %.1f 26 %.1f"%(sub(b_,"2016-01-01"),(b_/b_.cummax()-1).min()*100,sub(b_,"2021-01-01"),sub(b_,"2023-01-01"),yy.iloc[-1]))
# 현재 목록
i=len(dates)-1
_,lst=rank(("S","abs",i));px=CL[-1];ci={c:k for k,c in enumerate(m["codes"])}
print("현재 슈퍼가치 20:",[(m["names"][c],round(MC[-1][ci[c]]/1e8),int(px[ci[c]])) for c in lst[3][:20]])
