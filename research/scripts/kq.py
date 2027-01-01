s=open("kfilt.py").read().replace('Mo=S.reb_days(d,"M")','Mo=S.reb_days(d,"Q")');exec(s[:s.index('if __name__=="__main__":')])
import backtest.seasonality as SE
N={0:"초소형",12:"초소형+흑자"};C={"없음":None,"회전율3%↑ 빼기":BAD["회전율 과열(하루 3%↑)"],"60일 전고점돌파 빼기":BAD["60일 전고점돌파 10일내"],"20일+20%↑ 빼기":BAD["20일 +20%↑"],"회전율3%+20일20%":BAD["회전율 과열(하루 3%↑)"]|BAD["20일 +20%↑"],"급등신호 10일내 빼기":BAD["급등신호 4종 10일내"],"120일선 아래 빼기":BAD["120일선 아래"]}
print("코스피 분기 | 첫날 연/낙/21~ | 평균 연/낙/21~")
for s_ in(0,12):
    for n,tp in((10,.2),(20,.2),(20,.15),(20,.3),(10,.15),(10,.3)):
        for nm,b in C.items():
            a=np.array([app(s_,n,tp,b,k) for k in range(5)]);print(N[s_],n,tp,"%-16s"%nm,a[0,:3].round(1),a.mean(0)[:3].round(1),"최소 %.1f"%a[:,0].min(),flush=True)
# 교체일을 0~60일 밀어도 버티는지
print("교체일 밀기(거름망 없음, 흑자 20종목 20%)");
A.NS=[30];al=[i+k for i in Mo for k in range(0,60,6) if i+k<T];RK=A.rank_days(m,F,[0,12],al,True)
for s_,n in((0,20),(12,20),(12,10)):
    o=[]
    for k in range(0,60,6):
        D_=[i+k for i in Mo if i+k<T];x=S.simulate(m,F,s_,"Q",n,rebalance_days=D_,close_tp=.2,targets={i:RK[i,1][s_][:n] for i in D_},red=True);o.append((x["cagr"]*100,x["mdd"]*100,sub(x["curve"],"2021-01-01")))
    o=np.array(o);print(N[s_],n,"연",o[:,0].round(1),"낙",o[:,1].round(0),"21~",o[:,2].round(1),"평균",o.mean(0).round(1))
