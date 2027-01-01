import pickle,pandas as pd,json,urllib.request,time,sys
from concurrent.futures import ThreadPoolExecutor
R,S,D=pickle.load(open("m5kr/d.pkl","rb"));K=pd.read_parquet("../../store/krx/2026.parquet",columns=["code","mkt"]);mk=dict(zip(K.code.astype(str),K.mkt.astype(str)))
ALL=sorted({y for s in S.values() for _,y in s});print("후보 전체",len(ALL),"이미",len(R),flush=True)
def g(a):
    t,iv,rg=a;s=t+(".KS" if mk.get(t)=="P" else ".KQ")
    for k in range(4):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval={iv}&range={rg}",headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0];q=r["indicators"]["quote"][0]
            return t,pd.DataFrame({x:q[x] for x in("open","high","low","close","volume")},index=pd.to_datetime(r["timestamp"],unit="s")+pd.Timedelta(hours=9)).dropna()
        except Exception:time.sleep(2*(k+1))
    return t,None
with ThreadPoolExecutor(4) as ex:
    N=dict(ex.map(g,[(t,"5m","60d") for t in ALL if t not in R]));R.update({a:b for a,b in N.items() if b is not None and len(b)>200});pickle.dump((R,S,D),open("m5kr/d2.pkl","wb"));print("5분봉",len(R),flush=True)
    # 3년 시간봉: 시점별 거래대금 상위를 고르기 위해 넓게 (최근 3년 중 거래대금 상위 60에 5일 이상 든 종목 + 위 후보)
    F=pd.concat([pd.read_parquet(f"../../store/krx/{y}.parquet",columns=["date","code","name","mkt","val"]) for y in(2023,2024,2025,2026)]);F=F.astype({"code":str,"name":str,"mkt":str,"date":str});F=F[(F.date>="20231228")&F.code.str.endswith("0")&~F.name.str.contains("스팩|리츠|KODEX|TIGER|ETN|호스팩|인버스|레버리지")];F["r"]=F.groupby("date").val.rank(ascending=False);mk.update(dict(zip(F.code,F.mkt)))
    c=F[F.r<=60].code.value_counts();H=list(c[c>=1].index);print("시간봉 대상",len(H),flush=True)
    N=dict(ex.map(g,[(t,"60m","730d") for t in H]));N={a:b for a,b in N.items() if b is not None and len(b)>100};pickle.dump((N,F[F.r<=60][["date","code","r"]]),open("m5kr/h.pkl","wb"));print("시간봉",len(N),flush=True)
