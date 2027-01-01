import json
j=json.load(open("docs/seasonality/S.json"))
N={3:"슈퍼가치",2:"파마",5:"F",4:"신마법",6:"슈퍼퀄",7:"짬뽕",1:"저PBR",12:"초소+흑",0:"초소"}
for f in"MQ":print(f,"겨울 플러스 시즌수(30종목,익절15)",{N[s]:(sum(x>0 for x in j["rows"][f"{f}/30/1/1/15/{s}"]["winter"]["returns"]),j["rows"][f"{f}/30/1/1/15/{s}"]["winter"]["cagr"],j["rows"][f"{f}/30/1/1/15/{s}"]["winter"]["dd"]) for s in N})
s=open("slchk.py").read();a=s.index("for k in range(5):");exec(s[:a])
days=[i+k for i in M for k in range(5) if i+k<len(d) and not "05"<=d[i][4:6]<="10"]
rk=A.rank_days(m,F,[6,3],days,True)
def go(s_,mo,k,n=30):
    D=[i+k for i in M if i+k<len(d) and d[i][4:6] in mo]
    if D[0]>M[0]+k:pass
    x=S.simulate(m,F,s_,"M",n,rebalance_days=D,winter=True,close_tp=.15,targets={i:v[s_] for (i,q),v in rk.items() if q==1},red=True);e=x["curve"]
    c=e[(e.index>="2020-02-15")&(e.index<="2020-03-31")]
    return x["cagr"]*100,x["mdd"]*100,sub(e,"2021-01-01"),(c.min()/c.iloc[0]-1)*100
for s_ in(6,3):
  for nm,mo in(("매월",("11","12","01","02","03","04")),("11·12·4월(앱 분기)",("11","12","04")),("11·1·4월",("11","01","04")),("11·2·4월",("11","02","04")),("11·3월",("11","03")),("11월만",("11",))):
    z=np.array([go(s_,mo,k) for k in range(5)]);print(N[s_],nm,"연",z[:,0].round(1),"낙폭",z[:,1].round(0),"평균 %.1f/%.0f 21~%.1f 코로나%.0f"%tuple(z.mean(0)))
