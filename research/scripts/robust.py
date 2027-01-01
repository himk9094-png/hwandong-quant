from combo import *
import combo3 as C3
OFFSET=(0,2,4)
src2=src.replace("def simulate","def simulate3").replace('"05" <= d[4:6] <= "10"','d[4:6] in OFFM');S.__dict__["OFFM"]=set();exec(src2,S.__dict__)
def r2(freq="M",n=20,tp=.2,to=.03,pool=60,off=("05","06","07","08","09","10"),order=True,rnd=None,k=0,uni_=None):
    S.__dict__["OFFM"]=set(off);qm=("04","06","09","12") if freq=="Q" else None;rd=[i+k for i in Mo if (qm is None or d[i][4:6] in qm) and i+k<T];t={}
    for i in rd:
        L_=[c for c in RK[i,1][6] if not (to and TO[i-1,ci[c]]>to)][:pool]
        if rnd is not None:L_=list(np.random.default_rng(rnd*1000+i).permutation(L_))
        elif order:L_=sorted(L_,key=lambda c:ra_[i-1,ci[c]])
        t[i]=L_[:n]
    x=S.simulate3(m,F,6,freq,n,rebalance_days=rd,close_tp=tp,targets=t,red=True,winter=bool(off));e=x["curve"];return e.pct_change().fillna(e.iloc[0]-1),pd.Series(x["inv_"],e.index)
y=C3.Ys();ys=C3.Ys("_밀림");Rz=[]
def show(nm,**kw):
    z=[r2(**kw,k=k) for k in OFFSET];a=C3.st(C3.mix(z,y["현금"],1));b=C3.st(C3.mix(z,y["KODEX200"],1));c=C3.st(C3.mix(z,y["낮밤반+KODEX200반"],1));e=C3.st(C3.mix(z,ys["낮밤반+KODEX200반"],1));Rz.append((nm,a,b,c,e));print("%-26s 현금 %5.1f/%4.0f(%5.1f,%5.1f) | KODEX200 %5.1f/%4.0f(%5.1f,%5.1f) | 낮밤반·K200반 %5.1f/%4.0f 밀리면 %5.1f"%(nm,a[0],a[1],a[2],a[4],b[0],b[1],b[2],b[4],c[0],c[1],e[0]),flush=True);return z
W6=("05","06","07","08","09","10")
base=show("기준(60위·3%·11~4·20)")
for p in(30,40,80,100):show(f"후보 {p}위까지",pool=p)
for t in(None,.02,.04,.05):show(f"회전율 {t}",to=t)
for nm,o in {"10~4월":("05","06","07","08","09"),"12~4월":W6+("11",),"11~3월":W6+("04",),"11~5월":("06","07","08","09","10"),"5~10월만(반대)":("11","12","01","02","03","04"),"1년 내내":()}.items():show(nm,off=o)
for n in(10,15,30):show(f"{n}종목",n=n)
for tp in(0,.1,.15,.3):show(f"익절 {tp}",tp=tp)
show("분기·익절15",freq="Q",tp=.15)
print("\n[뽑는 순서를 무작위로] 60위 안에서 아무거나 20개, 12번");q=np.array([C3.st(C3.mix([r2(rnd=s,k=k) for k in(0,2)],y["현금"],1)) for s in range(12)]);print("연 평균 %.1f (최저 %.1f 최고 %.1f) 앞 %.1f 뒤 %.1f"%(q[:,0].mean(),q[:,0].min(),q[:,0].max(),q[:,2].mean(),q[:,4].mean()))
pickle.dump((base,),open("robust.pkl","wb"))
yr=C3.yr
for nm,z,k,sl_ in(("강화SQ 현금",base,"현금",y),("강화SQ+KODEX200",base,"KODEX200",y),("강화SQ+낮밤반·K200반",base,"낮밤반+KODEX200반",y),("강화SQ+낮밤반·K200반(밀림)",base,"낮밤반+KODEX200반",ys)):
    t=C3.mix(z,sl_[k],1);print(nm,{int(v):round((np.prod(1+t[yr==v])-1)*100) for v in np.unique(yr)})
t=y["KODEX200"];print("KODEX200",{int(v):round((np.prod(1+t[yr==v])-1)*100) for v in np.unique(yr)})
