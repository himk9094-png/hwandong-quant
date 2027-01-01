s=open("new2.py").read().split('if __name__')[0];exec(s)
RK=pickle.load(open("rkn2.pkl","rb"));Qb=base["Q"]
R_=m["ret"].fillna(0).values;v=np.nan_to_num(MC)
def idx(msk):
    q=[0.]
    for i in range(1,len(dates)):
        w=v[i-1]*msk[i-1]*AL[i-1];q.append((w*R_[i]).sum()/max(w.sum(),1))
    return pd.Series(q,index=pd.to_datetime(dates))
kp,kq=idx(KO),idx(~KO)
def st(r,nm,c=0):
    r=r[r.index>="2016-04-01"];e=(1+r).cumprod();y=e.resample("YE").last().pct_change()
    print(f"{nm:34s} 연 {sub(e,'2016-01-01'):+.1f} 낙폭 {(e/e.cummax()-1).min()*100:.0f} ~20 {sub(e[e.index<'2021'],'2016-01-01'):+.1f} 21~ {sub(e,'2021-01-01'):+.1f} 23~ {sub(e,'2023-01-01'):+.1f} 26 {y.iloc[-1]*100:+.1f}",flush=True)
def cur(s_,k):
    d=[i+k for i in Qb if i+k<len(dates)]
    return S.sim(m,F,3,"Q",20,close_tp=.2,targets={i:RK[("S",i)][s_] for i in d},red=True,rebalance_days=d)["curve"].pct_change().fillna(0)
sv=pd.concat([cur("oldval",k) for k in range(3)],axis=1).mean(axis=1).fillna(0);vl=pd.concat([cur("valvol",k) for k in range(3)],axis=1).mean(axis=1).fillna(0)
def trend(r,on,cost):
    p=on.shift(1).reindex(r.index).fillna(False).astype(float);return r*p-p.diff().abs().fillna(0)*cost
P_=lambda r:(1+r).cumprod()
ma=lambda r,n:P_(r)>P_(r).rolling(n).mean()
def mix(ws,rs):
    A=pd.concat(rs,axis=1).fillna(0);A=A[A.index>="2016-04-01"];w=np.array(ws);cu=w.copy();o=[];pm=None
    for t,x in zip(A.index,A.values):
        if pm is not None and t.quarter!=pm: cu=w*cu.sum()
        b=cu.sum();cu=cu*(1+x);o.append(cu.sum()/b-1);pm=t.quarter
    return pd.Series(o,index=A.index)
st(sv,"슈퍼가치 분기 +20");st(kp,"코스피");st(kq,"코스닥")
mo=lambda on:on.groupby([on.index.year,on.index.month]).transform("last").where(on.index.to_series().dt.month.ne(on.index.to_series().shift(-1).dt.month)).ffill().fillna(False)
for n in (120,200): st(trend(kp,mo(ma(kp,n)).astype(bool),.001),f"코스피 추세추종(월말 {n}일선)")
for n in (120,200): st(trend(sv,mo(ma(kq,n)).astype(bool),.006),f"슈퍼가치+코스닥 {n}일선")
for n in (120,200): st(trend(sv,mo(ma(sv,n)).astype(bool),.006),f"슈퍼가치+자기곡선 {n}일선")
kt=trend(kp,mo(ma(kp,200)).astype(bool),.001)
for a in (.7,.5,.3): st(mix([a,1-a],[sv,kp]),f"슈퍼가치{a*100:.0f}+코스피{100-a*100:.0f}")
for a in (.7,.5): st(mix([a,1-a],[sv,kt]),f"슈퍼가치{a*100:.0f}+코스피추세{100-a*100:.0f}")
z=pd.concat([sv,vl,kp,kt],axis=1).loc["2016-04":];z=(1+z).resample("ME").prod()-1;z.columns=["슈퍼가치","가치저변동","코스피","코스피추세"];print(z.corr().round(2))
