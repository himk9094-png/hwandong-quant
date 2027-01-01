s=open("filt.py").read();s=s[:s.index("def sub")];s=s.replace("A.NS=[60]","A.NS=[100]");exec(s)
import pickle
ls=Ls if "Ls" in globals() else None
np.savez("sq.npz",ret=ret,gap=Gp,intra=In,al=Al,tr=Tr,ls=Ls,TO=TO,H=H/P,L=L/P,P=P,R14=R14,v20=v20,tax=np.array([S.sell_tax(x) for x in d]))
pickle.dump(dict(d=list(d),kc=kc,RK={i:[ci[c] for c in RK[i,1][6]] for i in days},Mo=Mo),open("sq.pkl","wb"))
# 앱 엔진 기준값
def base(fr,n,tp,win):
    rd=S.reb_days(d,fr);R2_=A.rank_days(m,F,[6],rd,True);t={i:R2_[i,1][6][:n] for i in rd};x=S.simulate(m,F,6,fr,n,rebalance_days=rd,close_tp=tp,targets=t,red=True,winter=win);e=x["curve"];return e
out={}
for fr,n,tp,win in(("M",20,.2,False),("M",20,0,False),("Q",20,.2,False),("Q",30,.15,True),("Q",30,.15,False),("M",10,.2,False)):
    e=base(fr,n,tp,win);out[(fr,n,tp,win)]=e;y=(e.index[-1]-e.index[0]).days/365.25;print(fr,n,tp,win,e.index[0].date(),"연 %.1f 낙폭 %.0f"%((e.iloc[-1]**(1/y)-1)*100,(e/e.cummax()-1).min()*100),"21~ %.1f"%((e.iloc[-1]/e[:"2020"].iloc[-1])**(365.25/(e.index[-1]-pd.Timestamp("2020-12-30")).days)*100-100))
pickle.dump(out,open("sqapp.pkl","wb"));print(len(kc),"종목",[len(RK[i,1][6]) for i in days[:3]])
