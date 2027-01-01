from mr import *
import json,warnings;warnings.filterwarnings("ignore")
k6=pd.read_parquet("../../store/krx/2016.parquet");x=k6[(k6.date=="20160930")&(k6.mkt=="P")&k6.code.str.endswith("0")]
x=x[~x.name.str.contains("리츠|스팩|KODEX|TIGER|우$|우B|호스팩|펀드|선박|투자회사")].sort_values("mcap",ascending=False).reset_index(drop=True);x["r"]=x.index+1
nm=dict(zip(x.name,x.code));ix={c:i for i,c in enumerate(cs)}
PK=[("건설","현대건설","태영건설"),("증권","NH투자증권","유안타증권"),("은행","BNK금융지주","JB금융지주"),("보험","동부화재","한화손해보험"),("자동차부품","현대위아","한국단자"),("조선","삼성중공업","한진중공업"),("철강",None,"세아베스틸"),("화학","OCI","SKC"),("제약","유한양행","부광약품"),("식품","오리온","삼양사"),("화장품","한국콜마","잇츠스킨"),("전자부품","삼성전기","일진머티리얼즈"),("반도체",None,"동부하이텍"),("유통","이마트","롯데하이마트"),("방산","한화테크윈",None),("전기장비","LS","일진홀딩스"),("항공","대한항공","아시아나항공"),("해운","팬오션","대한해운"),("의류","영원무역","한세실업"),("가스","한국가스공사","SK가스"),("게임·IT","NHN엔터테인먼트",None),("여행·레저","GKL","하나투어")]
RL={"보유":None,"20/60골든":GC(20,60),"120일선":(P>M[120],P<M[120]),"RSI30→70":RULES["RSI30 상향돌파→70"],"200선+RSI35→55":RULES["200선위+RSI35이하→RSI55"],"RSI50↑+20>60":(up(R,50+0*R)&(M[20]>M[60]),(M[20]<M[60]))}
def acct(k,rl):    # 한 종목 전용 계좌. 종가 신호 → 다음날 시가 체결
    e=1.;h=rl is None;eq=np.empty(T-i0);n=0;c=S.COMM+.001;tr=[];b=1.;want=h
    for i in range(i0,T):
        if ok[i,k]:
            if h:e*=1+gap[i,k]
            if want!=h:
                if want:e*=1-c;b=e;n+=1
                else:e*=1-c-tax[i];tr.append(e/b/(1-c)*(1-c)-1)
                h=want
            if h:e*=1+intra[i,k]
        if rl is not None:
            if h and rl[1][i,k]:want=False
            elif not h and rl[0][i,k] and al[i,k]:want=True
        eq[i-i0]=e
    return eq,n,tr
def run_(ks):return {r:np.array([acct(k,v)[0] for k in ks]) for r,v in RL.items()}
kx=pd.read_pickle("etf/069500.pkl").c.reindex(d).ffill().values[i0:]
if __name__=="__main__":
    print("KODEX200",np.round([float(z) for z in stat(kx)],1));rk0=dict(zip(x.code,x.r));sel=[]
    print("업종 | 종목(2016순위) | "+" | ".join(RL))
    for s,a,b in PK:
        for t,n in(("중상",a),("중하",b)):
            if not n:continue
            c=nm[n];k=ix[c];sel.append((t,k));o=[]
            for r,v in RL.items():z=stat(acct(k,v)[0]);o.append("%5.1f/%4.0f"%(z[0],z[1]))
            last=K[K.code==c].name.iloc[-1] if "name" in K else n
            print(s,t,n,rk0[c],"생존" if al[-1,k] else "상폐·합병 "+d[np.flatnonzero(al[:,k])[-1]],"|"," | ".join(o),flush=True)
    def agg(lab,ks):
        Z=run_(ks);H=np.array([stat(e)[0] for e in Z["보유"]]);Hm=np.array([stat(e)[1] for e in Z["보유"]]);print("##",lab,len(ks))
        for r,E in Z.items():
            c=np.array([stat(e)[0] for e in E]);mm=np.array([stat(e)[1] for e in E]);q=stat(E.mean(0));print("  %-14s 균등합산 연%5.1f 낙폭%4.0f [~20 %5.1f 21~24 %5.1f 25 %5.1f 26 %5.1f] | 종목 중앙 연%5.1f 낙폭%4.0f 플러스%3.0f%% 보유이김%3.0f%%"%(r,*q,np.median(c),np.median(mm),(c>0).mean()*100,(c>H+1e-9).mean()*100),flush=True)
    agg("대표 중상",[k for t,k in sel if t=="중상"]);agg("대표 중하",[k for t,k in sel if t=="중하"]);agg("대표 전체",[k for t,k in sel])
    f=lambda a,b:[ix[c] for c,r in zip(x.code,x.r) if a<=r<=b and c in ix]
    agg("코스피 51~150위 전부",f(51,150));agg("코스피 151~300위 전부",f(151,300))
