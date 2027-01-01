s=open("tr.py").read().split('EN=[("그냥')[0];exec(s)
T=pd.read_pickle("T.pkl");T=T[(T.e==0)&(T.bw==20)].copy();T["en"]=T.i-T.days
T["y"]=T.i.map(lambda i:int(dates[i][:4]))
pf={};T["p"]=[pf.setdefault((a,c),prof(a,col[c],120)) for a,c in zip(T.en,T.c)]
T["vp"]=[None if p is None else {-1:"아래",0:"안",1:"위"}[p[0]] for p in T.p];T["heavy"]=[np.nan if p is None else p[2] for p in T.p]
for bw in BBs:T["b%d"%bw[0]]=[BBs[bw][0][a-1,col[c]] for a,c in zip(T.en,T.c)]
def g(x):
    w=x.r>0;return pd.Series({"건":len(x),"승률":w.mean()*100,"평균":x.r.mean()*100,"중앙":x.r.median()*100,"이긴":x.r[w].mean()*100,"진":x.r[~w].mean()*100,"익절":(x.why=="tp").mean()*100,"-20↓":(x.r<-.2).mean()*100,"일수":x.days.mean(),"하루bp":x.r.sum()/x.days.clip(lower=1).sum()*1e4,"승~20":w[x.y<2021].mean()*100,"승21~":w[x.y>=2021].mean()*100,"평~20":x.r[x.y<2021].mean()*100,"평21~":x.r[x.y>=2021].mean()*100})
pd.set_option("display.width",220)
for f in "QM":
    t=T[T.f==f];print("==",f);print(g(t).round(1).to_frame().T.to_string());print(t.groupby("vp").apply(g).round(1).to_string())
    for b in ("b20","b30"):print(b);print(t.groupby(pd.cut(t[b],[-9,0,.2,.5,.8,1,9])).apply(g).round(1).to_string())
    t=t.assign(both=np.where((t.vp=="아래")&(t.b20<.2),"매물대아래+하단근처",np.where((t.vp=="아래"),"매물대아래만","나머지")));print(t.groupby("both").apply(g).round(1).to_string())
    q=t.groupby(["ph","k","both"]).r.agg(lambda x:(x>0).mean()).unstack();print((q["매물대아래+하단근처"]>q["나머지"]).sum(),"/",len(q))
