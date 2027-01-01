import warnings;warnings.filterwarnings("ignore")
from fs import *
from multiprocessing import Pool
for v in("m","F","Hi","Lw","C"):globals().pop(v,None)
gc.collect();S60=P<ma[60];S20=ma[20]<ma[60]
def run2(sig,pool,slip,n=10,tp=None,sl=None,mx=9999,tr_=None,ex=None,out=False):
    fee=S.COMM+slip;cash=1.;w={};g={};pk={};age={};pend=set();eq=[];TT=[];AG=[];inv=[];st=M[0]
    for i in range(st,T):
        for k in list(w):
            if al[i,k]:w[k]*=1+gap[i,k];g[k]*=1+gap[i,k]
            elif not al[i:i+250,k].any():TT.append(-1.);AG.append(age[k]);w.pop(k);pend.discard(k)
        tx=S.sell_tax(d[i])
        for k in list(pend):
            if k in w and tr[i,k] and gap[i,k]>-.29:v=w.pop(k);cash+=v*(1-fee-tx);TT.append(g[k]*(1-fee-tx)/(1+fee)-1);AG.append(age[k]);pend.discard(k)
        if len(w)<n:
            c=[k for k in np.flatnonzero(sig[i-1]) if k not in w and tr[i,k] and not ls[i,k] and gap[i,k]<.28];tot=cash+sum(w.values());c.sort(key=lambda k:-V[i-1,k])
            for k in c[:n-len(w)]:
                a=min(tot/n,cash/(1+fee))
                if a<=tot*.02:break
                cash-=a*(1+fee);w[k]=a;g[k]=pk[k]=1.;age[k]=0
        for k in w:
            if al[i,k]:w[k]*=1+intra[i,k];g[k]*=1+intra[i,k];pk[k]=max(pk[k],g[k])
            age[k]+=1
            if ls[i,k] or (tp and g[k]>=1+tp) or (sl and g[k]<=1-sl) or (tr_ and g[k]<=pk[k]*(1-tr_)) or age[k]>=mx or (ex is not None and ex[i,k]) or (out and not pool[i,k]):pend.add(k)
        t=cash+sum(w.values());eq.append(t);inv.append(1-cash/t)
    e=pd.Series(eq,pd.to_datetime(d[st:]));f=lambda x:(x.iloc[-1]/x.iloc[0])**(365.25/(x.index[-1]-x.index[0]).days)*100-100;dd=lambda x:(x/x.cummax()-1).min()*100
    t=np.array(TT) if TT else np.zeros(1);return [f(e),dd(e),f(e[:"2020"]),f(e["2021":]),dd(e["2021":]),f(e["2021":"2024"]),(t>0).mean()*100,t.mean()*100,len(TT)/10.7,np.mean(AG or [0]),np.mean(inv)*100]
EX={"20일":dict(mx=20),"60일":dict(mx=60),"+20/-10/60일":dict(tp=.20,sl=.10,mx=60),"+20/120일":dict(tp=.20,mx=120),"고점-15%":dict(tr_=.15),"60일선이탈":dict(ex=S60),"20위 이탈시":dict(out=True)}
SG2={"신호없음":np.ones(P.shape,bool),**SG}
def job(n):
    R=[]
    for a,q in SG2.items():
        sg=mask[n]&good&q
        for x,kw in EX.items():
            if a=="정배열+20선눌림반등" or x!="60일선이탈" or True:R.append([n,a,x,*run2(sg&(P>ma[60]) if x=="60일선이탈" else sg,mask[n],.005 if n.startswith("소") else .001,**kw)])
    return R
if __name__=="__main__":
    with Pool(2) as p:R=sum(p.imap_unordered(job,list(mask)),[])
    R=pd.DataFrame(R,columns="풀 신호 청산 연 낙폭 ~20 21~ 낙폭21 21~24 승률 건당 건/년 보유일 투자".split());R.to_pickle("sw.pkl")
