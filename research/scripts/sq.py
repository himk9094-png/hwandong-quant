s=open("slchk.py").read();a=s.index("for k in range(5):");exec(s[:a])
for k in range(5):
    D=[i+k for i in M if i+k<len(d)];rk=A.rank_days(m,F,[6,3,2,0],D,True);W=[i for i in D if not "05"<=d[i][4:6]<="10"]
    for s_ in(6,3,2,0):
        t={i:v[s_] for (i,q),v in rk.items() if q==1}
        for w in(0,1):
            x=S.simulate(m,F,s_,"M",30,rebalance_days=W if w else D,winter=bool(w),close_tp=.15,targets=t,red=True);e=x["curve"];h=e[e.index<"2021-01-01"]
            R[s_,w,k]=(x["cagr"]*100,x["mdd"]*100,sub(h,"2016"),sub(e,"2021-01-01"),x["invested"]*100 if "invested" in x else 0)
for s_ in(6,3,2,0):
    for w in(0,1):
        z=np.array([R[s_,w,k] for k in range(5)]);print({6:"슈퍼퀄",3:"슈퍼가치",2:"파마",0:"초소형"}[s_],"11~4월" if w else "연중","교체일별 연",z[:,0].round(1),"낙폭",z[:,1].round(0),"평균 %.1f/%.0f ~20 %.1f 21~ %.1f 투자%.0f"%tuple(z.mean(0)))
