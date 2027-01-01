import pickle,numpy as np,pandas as pd
R,S,D=pickle.load(open("m5kr/d.pkl","rb"));rng=np.random.default_rng(0);nxt=dict(zip(D,D[1:]))
days=sorted({x.strftime("%Y%m%d") for z in list(R.values())[:30] for x in z.index.normalize().unique()});prv=dict(zip(days[1:],days))
def pats(o,h,l,c,v):
    """신호가 난 봉 번호 i, 손절 가격. 판단은 i봉 종가까지의 정보만"""
    n=len(c);out=[];pv=np.cumsum((h+l+c)/3*v)/np.maximum(np.cumsum(v),1);av=np.array([v[max(0,i-12):i].mean() if i else 0 for i in range(n)])
    hh=np.maximum.accumulate(h);ll=np.minimum.accumulate(l);done=set()
    def add(k,i,s):
        if k not in done and s<c[i]*.998:done.add(k);out.append((k,i,s))
    # 확정된 꼭짓점: 양옆 2봉보다 높거나 낮음 (i-2까지 확정)
    for i in range(6,n-6):
        if c[i-1]<=h[:6].max()<c[i] and v[i]>av[i]*1.5:add("시초 30분 고점 돌파",i,max(l[:6].min(),c[i]*.97))
        if i>=12 and c[i]>pv[i] and (c[i-6:i]<pv[i-6:i]).all() and v[i]>av[i]:add("VWAP 회복",i,l[i-6:i+1].min())
        if i>=12:
            a=h[i-12:i].max();b=l[i-12:i].min()
            if a/b-1<.02 and c[i]>a and v[i]>av[i]*2:add("박스권 돌파",i,b)
        # 깃발형: 4%↑ 급등 뒤 3~8봉 동안 20~50% 되돌림, 거래량 감소, 눌림 구간 고점 돌파
        for m in range(3,9):
            j=i-m
            if j<4:break
            q=max(0,j-10);t=h[j];b=l[q:j+1].min()
            if t<h[q:i].max() or t/b-1<.04:continue
            low=l[j+1:i].min() if i>j+1 else l[i];re=(t-low)/(t-b);top=h[j+1:i].max()
            if .2<=re<=.5 and v[j+1:i].mean()<v[q:j+1].mean() and c[i]>top and c[i-1]<=top:add("깃발형(급등 후 눌림 돌파)",i,low);break
        P=[k for k in range(2,i-1) if l[k]==l[k-2:k+3].min()];H=[k for k in range(2,i-1) if h[k]==h[k-2:k+3].max()]
        if len(P)>=2:
            for a in P[-5:-1]:
                b=P[-1]
                if b-a>=6 and abs(l[a]/l[b]-1)<.007:
                    nk=h[a:b+1].max()
                    if nk/min(l[a],l[b])-1>=.015 and l[a]<=ll[b]*1.007 and c[i]>nk and c[i-1]<=nk:add("쌍바닥",i,min(l[a],l[b]));break
        if len(P)>=3:
            a,b,e=P[-3:]
            if l[b]<l[a]*.995 and l[b]<l[e]*.995 and abs(l[a]/l[e]-1)<.012:
                nk=max(h[a:b+1].max(),h[b:e+1].max())
                if c[i]>nk and c[i-1]<=nk:add("역헤드앤숄더",i,l[e])
        if len(H)>=2 and len(P)>=2:
            x,y=H[-2],H[-1];a,b=P[-2],P[-1]
            if abs(h[x]/h[y]-1)<.004 and l[b]>l[a]*1.003 and x>=3 and c[i]>max(h[x],h[y]) and c[i-1]<=max(h[x],h[y]):add("상승삼각형",i,l[b])
        if l[i]<=ll[i]*1.001 and c[i]/o[0]-1<-.02:
            bd=abs(c[i]-o[i]);r=h[i]-l[i]
            if r>0 and min(c[i],o[i])-l[i]>2*bd and (h[i]-max(c[i],o[i]))<r*.25 and r/c[i]>.006:add("바닥 망치형",i,l[i])
        if c[i]>o[i] and c[i-1]<o[i-1] and c[i]>=o[i-1] and o[i]<=c[i-1] and min(l[i],l[i-1])<=ll[i]*1.001 and c[i-1]/o[0]-1<-.02 and v[i]>v[i-1]:add("바닥 상승장악형",i,min(l[i],l[i-1]))
        if i>=12 and c[i]>hh[i-1] and v[i]>av[i]*3 and i>=18:add("당일 신고가+거래량 3배",i,l[i-3:i+1].min())
    return out
def play(o,h,l,c,i,stop,mode):   # 다음 봉 시가 진입, 마지막 봉 종가 청산. 같은 봉에서 둘 다 닿으면 손절로 처리
    e=o[i+1];n=len(c);stop=min(stop,e*.995);R_=e-stop;tp={"종가까지":1e18,"손익비2":e+2*R_,"손익비1":e+R_,"+3%":e*1.03,"+5%":e*1.05}[mode]
    for j in range(i+1,n):
        if l[j]<=stop:return min(stop,o[j]) / e-1 if j>i+1 else stop/e-1
        if h[j]>=tp:return max(tp,o[j])/e-1 if j>i+1 else tp/e-1
    return c[-1]/e-1
MD=["종가까지","손익비2","손익비1","+3%","+5%"];rows=[]
for t,z in R.items():
    for dy,g in z.groupby(z.index.strftime("%Y%m%d")):
        y=prv.get(dy);lab=[a for a,s in S.items() if (y,t) in s]
        if not lab:continue
        g=g[(g.volume>0)|(g.index.hour<15)];g=g[g.index.hour<15]
        if len(g)<60:continue
        o,h,l,c,v=[g[k].values for k in("open","high","low","close","volume")]
        for k,i,s in pats(o,h,l,c,v):
            r=[play(o,h,l,c,i,s,m) for m in MD];w=[];lo,hi=max(6,i-6),min(len(c)-7,i+6)
            for q in rng.integers(lo,hi+1,3):w.append([play(o,h,l,c,q,c[q]*(s/c[i]),m) for m in MD])
            rows.append([t,dy,"|".join(lab),k,i,*r,*np.mean(w,axis=0),1-s/c[i]])
X=pd.DataFrame(rows,columns=["t","d","lab","패턴","i"]+MD+["무"+m for m in MD]+["손절폭"]);X.to_pickle("m5kr/x.pkl")
COST=.002+.0003;pd.set_option("display.width",220);print("기간",X.d.min(),X.d.max(),X.d.nunique(),"일",len(X))
for lab in [None]+list(S):
    q=X if lab is None else X[X.lab.str.contains(lab.split("(")[0],regex=False)];print("==",lab or "전체",len(q));o=[]
    for k,g in q.groupby("패턴"):
        dm=g.groupby("d")[MD].mean();f=g.d<sorted(X.d.unique())[X.d.nunique()//2]
        o.append([k,len(g),round(g["손절폭"].mean()*100,1)]+[round(g[m].mean()*100,2) for m in MD]+[round((g[m]-g["무"+m]).mean()*100,2) for m in("종가까지","손익비2")]+[round((g["손익비2"]>COST+.002).mean()*100),round(dm["종가까지"].mean()/dm["종가까지"].std()*len(dm)**.5,1),round(g[f]["종가까지"].mean()*100,2),round(g[~f]["종가까지"].mean()*100,2)])
    print(pd.DataFrame(o,columns=["패턴","건","손절폭"]+MD+["무작위대비:종가","무:손익비2","승률(손익비2,순)","t","전반","후반"]).to_string(index=False))
