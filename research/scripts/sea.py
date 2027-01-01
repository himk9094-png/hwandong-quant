s=open("fin.py").read().split('print("[슈퍼가치, 교체일')[0];exec(s)
def win(st,k,step,L=6,strat=3,n=20,tp=.2,slip=.005):
    days=[];tg={}
    for i in M:
        mo=int(dates[i][4:6]);pos=(mo-st)%12;j=i+k
        if j>=len(dates):continue
        if pos<L and pos%step==0: days.append(j);tg[j]=RK[("S","pct",j)][strat]
        elif pos==L: days.append(j);tg[j]=[]
    first=M[0]+k
    if first not in tg: # 시작 시점 맞춤
        pos=(int(dates[M[0]][4:6])-st)%12; days=[first]+days; tg[first]=RK[("S","pct",first)][strat] if pos<L else []
    days=sorted(set(days));S.SLIP=slip
    r=S.sim(m,F,strat,"Q",n,close_tp=tp,targets=tg,red=True,rebalance_days=days);S.SLIP=.005;e=r["curve"]
    return (r["cagr"]*100,r["mdd"]*100,sub(e[e.index<"2021-01-01"],"2016-01-01"),sub(e,"2021-01-01"),sub(e,"2023-01-01"),r["yearly"]["2026"],r["cost"]*100),e,r
for strat,nm in ((3,"슈퍼가치"),(0,"초소형")):
  n=20 if strat==3 else 10
  for step,sn in ((3,"분기"),(1,"매월")):
    for tp in (0,.2):
      P(f"{nm} {sn} +{tp*100:.0f} 1년내내",[win(11,k,step,12,strat,n,tp)[0] for k in range(3)])
      P(f"{nm} {sn} +{tp*100:.0f} 11~4월만",[win(11,k,step,6,strat,n,tp)[0] for k in range(3)])
P("슈퍼가치 분기 +20 11~4 슬립1%",[win(11,k,3,slip=.01)[0] for k in range(3)])
P("슈퍼가치 분기 +20 1년 슬립1%",[win(11,k,3,12,slip=.01)[0] for k in range(3)])
print("-- 6개월 보유 시작월 바꿈(슈퍼가치 분기 +20)")
for st in range(1,13): P(f"{st}월 시작 6개월",[win(st,k,3)[0] for k in range(3)])
print("-- 월별 평균 수익(슈퍼가치 매월, 익절 없음)")
e=win(11,0,1,12,3,20,0)[1];mr=e.resample("ME").last().pct_change().dropna()*100
print({q:(round(g.mean(),1),round(g.median(),1),f"{(g>0).sum()}/{len(g)}") for q,g in mr.groupby(mr.index.month)})
h=mr[mr.index.month.isin([11,12,1,2,3,4])];o=mr[~mr.index.month.isin([11,12,1,2,3,4])]
print("11~4 평균 %.2f / 5~10 평균 %.2f, t=%.2f"%(h.mean(),o.mean(),(h.mean()-o.mean())/np.sqrt(h.var()/len(h)+o.var()/len(o))))
for a_,b_ in (("2016","2020"),("2021","2026")): print(a_,b_,"겨울 %.2f 여름 %.2f"%(h[a_:b_].mean(),o[a_:b_].mean()))
x=win(11,0,3);y=win(11,0,3,12);print("연도별 겨울만",x[2]["yearly"]);print("연도별 내내",y[2]["yearly"])
rt=m["ret"].fillna(0).values;mcv=np.nan_to_num(MC);q=[]
for i in range(M[0],len(dates)):
    w_=mcv[i-1]*KO[i-1]*AL[i-1];q.append((w_*rt[i]).sum()/w_.sum())
kr=pd.Series(q,index=pd.to_datetime(dates[M[0]:]));wm=kr.index.month.isin([11,12,1,2,3,4])
for nm,z in (("코스피 내내",kr),("코스피 11~4",kr.where(wm,0)),("코스피 5~10",kr.where(~wm,0))):
    c=(1+z).cumprod();print(nm,"연 %.1f 낙폭 %.0f 21~ %.1f 23~ %.1f"%(sub(c,"2016-01-01"),(c/c.cummax()-1).min()*100,sub(c,"2021-01-01"),sub(c,"2023-01-01")))
