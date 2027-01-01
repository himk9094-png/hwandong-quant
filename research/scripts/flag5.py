import re
s=open("cond5.py").read();exec(s[:s.index("rows=[]\nfor t in R:")])
X=pd.read_pickle("m5kr/c.pkl");X=X[X["다음시가"].abs()<.31];ds=sorted(X.d.unique());mid=ds[len(ds)//2]
# 비교군: 같은 (날짜, 봉)에 같은 후보 종목군을 패턴 없이 산 결과
base={}
def bl(dy,i):
    if (dy,i) in base:return base[dy,i]
    y=prv.get(dy);r=[]
    for (t,q) in byday.get(dy,[]):
        g=G[t,dy];nd=G.get((t,nxd.get(dy)))
        if nd is None or i+1>=len(g):continue
        e=g.open.values[i+1];z=nd.open.values[0]/e-1
        if abs(z)<.31:r.append((z,g.close.values[i]/g.open.values[0]-1,g.close.values[-1]/e-1))
    base[dy,i]=np.array(r) if r else np.zeros((0,3));return base[dy,i]
nxd=dict(zip(days,days[1:]));elig=set().union(*S.values());byday={}
for (t,dy) in G:
    if (prv.get(dy),t) in elig:byday.setdefault(dy,[]).append((t,dy))
def st(g,nm,m="다음시가"):
    if len(g)<10:return
    b=[];bs=[]
    for r in g.itertuples():
        z=bl(r.d,r.i)
        if len(z):b.append(z[:,0].mean());w=z[abs(z[:,1]-r.시가대비)<.015];bs.append(w[:,0].mean() if len(w) else z[:,0].mean())
    dm=g.groupby("d")[m].mean();top=g.groupby("d")[m].sum().sort_values(ascending=False);net=g[m]-.0043
    print("%-44s 건%4d 날%2d 평균%+.2f%% (비용뒤 %+.2f) 승률%2.0f t%.1f | 전 %+.2f 후 %+.2f | 상위3일 뺀 평균 %+.2f | 같은시각 아무종목 %+.2f 비슷하게 오른 종목 %+.2f | 당일종가 %+.2f 손익비2 %+.2f"%(nm,len(g),len(dm),g[m].mean()*100,net.mean()*100,(net>0).mean()*100,dm.mean()/dm.std()*len(dm)**.5,g[g.d<mid][m].mean()*100,g[g.d>=mid][m].mean()*100,g[~g.d.isin(top.index[:3])][m].mean()*100,np.mean(b)*100,np.mean(bs)*100,g["무손절종가"].mean()*100,g["손익비2"].mean()*100))
T_=X["시각"].astype(int);up=X["시장"]>.01;ok=X["상대거래량"].between(.5,1);nm=X["상대거래량"]<2
for p in ["깃발형(급등 후 눌림 돌파)","쌍바닥","박스권 돌파","상승삼각형","VWAP 회복","시초 30분 고점 돌파","당일 신고가+거래량 3배","바닥 망치형"]:
    q=X["패턴"]==p;st(X[q],p);st(X[q&up],p+" ·시장+1%↑");st(X[q&up&nm],p+" ·시장+1%↑·거래량 과열X")
q=X["패턴"].str.startswith("깃발");st(X[q&(T_<=1000)],"깃발 ~10시");st(X[q&up&(T_<=1000)],"깃발 ~10시·시장↑");st(X[q&up&(T_>1000)],"깃발 10시 뒤·시장↑");st(X[q&(X["시장"]<0)],"깃발 시장 하락")
for a in(.003,.005,.01,.015,.02):st(X[q&(X["시장"]>a)&nm],f"깃발 시장>{a}·과열X")
