import pandas as pd,numpy as np,os
Z=np.load("bk.npz",allow_pickle=True);H=np.load("hl.npz");d=[str(x) for x in Z["d"]];c=[str(x) for x in Z["c"]];cl=H["close"];hro,lro=H["hro"],H["lro"];di={x:i for i,x in enumerate(d)};a=[];lt=[]
for k,s in enumerate(c):
    f=f"m5s/{s}.pkl"
    if not os.path.exists(f):continue
    x=pd.read_pickle(f)
    for dd,b in x.groupby(x.index.strftime("%Y%m%d")):
        i=di.get(dd)
        if i is None or len(b)<50 or cl[i,k]<=0:continue
        lt.append(b.index[-1].strftime("%H:%M"));a.append((i,k,b.c.iloc[-1]/cl[i,k]-1,hro[i,k]/lro[i,k]-1,b.v.sum(),Z["val"][i,k]/cl[i,k]))
a=pd.DataFrame(a,columns="i k e r v V".split());a=a[a.e.abs()<.1];print(pd.Series(lt).value_counts().head(4).to_dict(),len(a));print("5분봉 마지막 가격 vs 진짜 종가: 표준편차 %.2f%% 평균 %+.2f%%, 하루폭 대비 %.3f, 거래량 비율 %.2f±%.2f"%(a.e.std()*100,a.e.mean()*100,(a.e/a.r.clip(lower=.005)).clip(-1,1).std(),(a.v/a.V).clip(0,1.2).median(),(a.v/a.V).clip(0,1.2).std()));a.to_pickle("noise2.pkl")
