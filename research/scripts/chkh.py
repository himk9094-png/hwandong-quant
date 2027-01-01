from h4 import *
for n in("현대건설","태영건설","동부하이텍","LS","OCI","일진머티리얼즈"):
    c=nm[n];x=Hd[c];dc=x.groupby(x.index.strftime("%Y%m%d")).close.last();k=ix[c];z=pd.DataFrame({"y":dc,"krx":pd.Series(C[:,k],d),"r":pd.Series(ret[:,k],d)}).dropna(subset=["y"]);z["yr"]=z.y.pct_change(fill_method=None);z["dif"]=z.yr-z.r;z["ratio"]=z.y/z.krx
    print("==",n,c,len(z));print(z[z.dif.abs()>.05].round(3).to_string());print("비율 구간",z.ratio.round(2).value_counts().head(4).to_dict(),"r결측",z.r.isna().sum())
