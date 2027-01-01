s=open("bb2.py").read().split('V=[("그냥"')[0]
s=s.replace('ns.update(BX=None,BB_IN=None,RBB=None,TH=0,DL=999);exec(','''
src=src.replace("TR.append((d, ","TR.append((i, c, ENT.pop(c, i), ");rp("        eq.append(cash + sum(w.values()))","        for c in w: ENT.setdefault(c, i)\\\\n        eq.append(cash + sum(w.values()))")
ns.update(BX=None,BB_IN=None,RBB=None,TH=0,DL=999,ENT={});exec(''',1)
exec(s)
v=open("vp.py").read();exec(v[v.index("VAL=m["):v.index("col={c:k")]);exec(v[v.index("def prof("):v.index("def rank(i)")])
EN=[("그냥 슈퍼가치",None,None,None),
("매물대 아래",None,None,-1),("매물대 위·안",None,None,9),
("볼린저 중심선 아래",.5,None,None),("볼린저 하단 근처",.2,None,None),("볼린저 하단 이탈",0,None,None),
("하단 근처 기다림",.2,"w",None),("하단 이탈 기다림",0,"w",None),
("매물대 아래+중심선 아래",.5,None,-1),("매물대 아래+하단 근처 기다림",.2,"w",-1),("매물대 아래+하단 이탈 기다림",0,"w",-1)]
def one(a):
    e_,bw,f,ph,k=a;nm,th,wt,vp=EN[e_];B=BBs[bw][0];D=M[ph::3] if f=="Q" else M;d=[i+k for i in D if i+k<len(dates)]
    ns.update(BB_IN=B if wt else None,TH=th or 0,DL=999);ns["TR"].clear();ns["ENT"].clear();ns["SOLD"].clear()
    t={}
    for i in d:
        L=RKV[i][0][:20];P=RKV[i][1]
        if vp==-1:L=[c for c in L if P[c] and P[c][0]==-1]
        if vp==9:L=[c for c in L if P[c] and P[c][0]>=0]
        if th is not None and not wt:L=[c for c in L if B[i-1,col[c]]<th]
        t[i]=L
    r=S.sim(m,F,3,"Q",20,close_tp=.2,targets=t,red=True,rebalance_days=d)
    return [(e_,bw[0],f,ph,k,i,c,i-j,(1+x)*(1-S.COMM-.005-S.sell_tax(dates[i]))/(1+S.COMM+.005)-1,y) for i,c,j,x,y in ns["TR"]],(e_,bw[0],f,ph,k,r["cagr"]*100,r["mdd"]*100,r["invested"]*100)
if __name__=="__main__":
    r0=rank
    def rk(i):
        i,L=r0(i);return i,(L[:20],{c:prof(i,col[c],120) for c in L[:20]})
    globals()["rk"]=rk
    ds=sorted({i+k for i in M for k in range(3) if i+k<len(dates)})
    with Pool(2) as p:RKV=dict(p.imap_unordered(rk,ds,chunksize=8))
    jb=[(e_,bw,f,ph,k) for e_ in range(len(EN)) for bw in BBs for f in "QM" for ph in (range(3) if f=="Q" else [0]) for k in range(3)]
    with Pool(2) as p:R=p.map(one,jb,chunksize=6)
    T=pd.DataFrame([x for r in R for x in r[0]],columns="e bw f ph k i c days r why".split());C=pd.DataFrame([r[1] for r in R],columns="e bw f ph k cagr mdd inv".split());T.to_pickle("T.pkl");C.to_pickle("C.pkl")
    T["y"]=T.i.map(lambda i:int(dates[i][:4]));pd.set_option("display.width",220)
    def g(x):
        w=x.r>0;return pd.Series({"건수/년":len(x)/x.groupby(["ph","k"]).ngroups/10.7,"승률":w.mean()*100,"평균":x.r.mean()*100,"중앙":x.r.median()*100,"이긴":x.r[w].mean()*100,"진":x.r[~w].mean()*100,"익절%":(x.why=="tp").mean()*100,"-20↓":(x.r<-.2).mean()*100,"일수":x.days.mean(),"하루당bp":x.r.sum()/x.days.clip(lower=1).sum()*1e4,"승~20":w[x.y<2021].mean()*100,"승21~":w[x.y>=2021].mean()*100,"평21~":x.r[x.y>=2021].mean()*100})
    for f in "QM":
        for bw in (20,30):
            q=T[(T.f==f)&(T.bw==bw)].groupby("e").apply(g).round(1);q.index=[EN[i][0] for i in q.index];z=C[(C.f==f)&(C.bw==bw)].groupby("e")[["cagr","mdd","inv"]].mean().round(1);q["계좌연"]=z.cagr.values;q["낙폭"]=z.mdd.values;q["투자"]=z.inv.values
            print(f,bw);print(q.to_string())
    for bw in (20,30):
        q=T[(T.f=="Q")&(T.bw==bw)].groupby(["ph","k","e"]).r.agg(lambda x:(x>0).mean()).unstack();print(bw,"승률이 기본보다 높은 횟수",{EN[c][0]:f"{int((q[c]>q[0]).sum())}/9" for c in q.columns})
        q=T[(T.f=="Q")&(T.bw==bw)].groupby(["ph","k","e"]).r.mean().unstack();print(bw,"평균수익이 높은 횟수",{EN[c][0]:f"{int((q[c]>q[0]).sum())}/9" for c in q.columns})
