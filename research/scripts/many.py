import warnings;warnings.filterwarnings("ignore")
import pickle,numpy as np,pandas as pd,sys
from multiprocessing import Pool
s=open("p15.py").read();exec(s[s.index("def pats("):s.index("def build(")].replace("a/b-1<.03","a/b-1<BOX"));BOX=.03
def extra(o,h,l,c,v,s0,p0,nb):
    """p0=전날 첫 봉 번호. 전날·당일 봉으로 보는 추가 패턴"""
    n=len(c);out=[];done=set();av=np.array([v[max(0,i-12):i].mean() if i else 0 for i in range(n)])
    ph,pl,pc=h[p0:s0].max(),l[p0:s0].min(),c[s0-1];gap=o[s0]/pc-1
    def add(k,i):
        if k not in done:done.add(k);out.append((k,i,c[i]*.97))
    for i in range(max(s0,14),n-1):
        d0=i-s0;x,y=c[i],c[i-1];dl=l[s0:i+1].min()
        if y<=ph<x:add("전날 고가 돌파",i)
        if d0>=1 and l[s0:i].min()<pl and y<=pl<x:add("전날 저가 이탈 뒤 회복",i)
        if d0>=1 and gap>.02 and dl>pc and x>h[s0:i].max():add("갭상승 유지 뒤 고점 돌파",i)
        if d0>=1 and gap<-.02 and y<=pc<x:add("갭하락 메우기",i)
        if d0>=1 and gap<-.02 and x>o[s0]*1.01 and y<=o[s0]*1.01:add("갭하락 뒤 반등",i)
        if all(c[i-k]>o[i-k] and c[i-k]>c[i-k-1] for k in range(3)) and x/o[i-2]-1>.01:add("적삼병(연속 양봉 3개)",i)
        if h[i-1]<h[i-2] and l[i-1]>l[i-2] and x>h[i-2]:add("잉태형 돌파",i)
        if c[i-2]<o[i-2] and abs(c[i-1]-o[i-1])<abs(c[i-2]-o[i-2])*.3 and x>o[i] and x>(o[i-2]+c[i-2])/2 and l[i-1]<=l[max(0,i-12):i].min()*1.001 and o[i-2]/c[i-2]-1>.007:add("샛별형",i)
        w=l[i-12:i];q=int(np.argmin(w));t=h[i-12:i-12+q+1].max()
        if 3<=q<=10 and t/w[q]-1>.05 and x>w[q]+(t-w[q])*.6 and y<=w[q]+(t-w[q])*.6:add("V자 반등",i)
        a,b=h[i-12:i-6],h[i-6:i];e,f=l[i-12:i-6],l[i-6:i]
        if b.max()<a.max()*.993 and f.min()<e.min()*.998 and (a.max()/e.min())>(b.max()/f.min())*1.006 and x>b.max():add("하락쐐기 돌파",i)
        if h[i-1]/l[i-1]<h[i-4]/l[i-4] and max(h[i-3:i])/min(l[i-3:i])-1<.012 and v[i]>av[i]*2 and x>max(h[i-3:i]):add("변동폭 축소 돌파",i)
        if i>=14 and h[i-14:i-8].max()*.99<=h[i-4:i].max()<=h[i-14:i-8].max()*1.01 and 1-l[i-9:i-3].min()/h[i-14:i-8].max()>.025 and x>h[i-14:i].max()>=y:add("컵 모양 돌파",i)
        if x>o[i] and x/o[i]-1>.03 and v[i]>av[i]*4 and h[i]-x<(h[i]-l[i])*.2:add("거래량 실린 장대양봉",i)
        if d0>=1 and dl<=pc*1.003 and dl>=pc*.99 and gap>.005 and x>o[i] and x>y and x>pc*1.007 and l[i-1]<=pc*1.005:add("전날 종가 지지",i)
    return out
def job(a):
    t,z,mins,El,prv,nx=a;q={k:g for k,g in z.groupby(z.index.strftime("%Y%m%d")) if len(g)>=(300//mins if mins<60 else 5)};ds=sorted(q);rows=[]
    global BOX;BOX={5:.02,15:.03,60:.05}[mins]
    for n_,dy in enumerate(ds):
        if n_<3 or (prv.get(dy),t) not in El or n_+1>=len(ds) or ds[n_+1]!=nx.get(dy):continue
        L=[q[ds[n_-k]] for k in ((3,2,1,0) if mins==60 else (2,1,0))];g=pd.concat(L);s0=len(g)-len(L[-1]);p0=s0-len(L[-2]);o,h,l,c,v=[g[k].values for k in("open","high","low","close","volume")];nd=q[ds[n_+1]]
        if (np.abs(o[1:]/c[:-1]-1)>.31).any():continue
        hh=g.index.hour*100+g.index.minute+mins if mins<60 else g.index.hour*100+100
        for k,i,_ in pats(o,h,l,c,v,s0,max(1,30//mins))+extra(o,h,l,c,v,s0,p0,mins):
            if i+1>=len(c):continue
            e=o[i+1];x=nd.open.values[0]/e-1
            if abs(x)<.31:rows.append((t,dy,k,i-s0,int(g.index[i].strftime("%H%M")),c[i]/o[s0]-1,x,c[-1]/e-1,nd.close.values[-1]/e-1))
    return rows
if __name__=="__main__":
    R,S,D=pickle.load(open("m5kr/d2.pkl","rb"));H,E=pickle.load(open("m5kr/h.pkl","rb"));Eh=set(zip(E.date,E.code));Es=set().union(*S.values());C="t d 패턴 i 시각 시가대비 다음시가 당일종가 다음종가".split()
    for mins,src,El in((5,R,Es),(15,R,Es),(60,H,Eh)):
        J=[];M={}
        al=sorted({x for z in list(src.values())[:60] for x in z.index.strftime("%Y%m%d").unique()});prv=dict(zip(al[1:],al));nx=dict(zip(al,al[1:]))
        for t,z in src.items():
            z=z[(z.index.hour<15)&(z.index.hour>=9)]
            if mins==15:z=z.groupby(z.index.floor("15min")).agg(open=("open","first"),high=("high","max"),low=("low","min"),close=("close","last"),volume=("volume","sum"))
            J.append((t,z,mins,El,prv,nx));dd=z.index.strftime("%Y%m%d").values;hm=z.index.strftime("%H%M").values.astype(int);op=pd.Series(z.open.values).groupby(dd).transform("first").values
            ok=np.array([(prv.get(a),t) in El for a in dd])
            if ok.any():
                for a,b,r in zip(dd[ok],hm[ok],(z.close.values/op-1)[ok]):
                    m=M.setdefault((a,b),[0.,0]);m[0]+=r;m[1]+=1
        with Pool(2) as p:rows=sum(p.imap_unordered(job,J,chunksize=20),[])
        X=pd.DataFrame(rows,columns=C);X["시장"]=[M[a,b][0]/M[a,b][1] if (a,b) in M else np.nan for a,b in zip(X.d,X["시각"])];X.to_pickle(f"m5kr/many{mins}.pkl");print(mins,len(X),X.d.min(),X.d.max(),X.d.nunique(),flush=True)
