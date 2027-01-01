s=open("trade.py").read();exec(s[:s.index("M=S.reb_days")])
W=S.reb_days(d,"W");days=sorted({i+k for i in W for k in range(5) if i+k<len(d)});RK=A.rank_days(m,F,[3],days,True);sl0=S.SLIP
def sub(e,a):e=e[e.index>=a];return (e.iloc[-1]/e.iloc[0])**(365.25/(e.index[-1]-e.index[0]).days)*100-100
for slip in(.005,.0025,0.):
  S.SLIP=slip
  for tp,sl in((.10,.05),(.10,0),(0,.05),(0,0),(.20,0),(.10,.10)):
    r=[]
    for k in range(5):
        D=[i+k for i in W if i+k<len(d)];x=S.simulate(m,F,3,"W",10,rebalance_days=D,close_tp=tp,close_sl=sl,targets={i:RK[i,1][3] for i in D},red=True);r.append([x["cagr"]*100,x["mdd"]*100,sub(x["curve"],"2021-01-01"),x["turnover"],x["cost"]*100])
    r=np.array(r);print("슬립",slip,"익절",tp,"손절",sl,"첫날",r[0].round(1),"요일평균",r.mean(0).round(1),flush=True)
