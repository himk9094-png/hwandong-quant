src=open("etf.py").read();exec(src[:src.index("def rules(c)")])
def rs(x,n=14):g=x.diff();u=g.clip(lower=0).ewm(alpha=1/n,adjust=False).mean();q=(-g.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean();return 100*u/(u+q)
for c in("069500","122630","229200","233740"):
    x=D[c].c;b=D[{"122630":"069500","233740":"229200"}.get(c,c)].c.reindex(x.index).ffill();r=rs(b);M=lambda n:b.rolling(n).mean()
    Z={"보유":np.ones(len(x)),"20>60 정배열":(M(20)>M(60)).values,"20>120":(M(20)>M(120)).values,"120선 위":(b>M(120)).values,"RSI>50":(r>50).values,
    "RSI30상향→70":hold(((r>30)&(r.shift()<=30)).values,(r>=70).values),"RSI<30→50":hold((r<30).values,(r>50).values),"120선위+RSI<40→60":hold(((b>M(120))&(r<40)).values,((r>60)).values),
    "120선위 & RSI<75":((b>M(120))&(r<75)).values,"120선위 또는 RSI<30":((b>M(120))|(r<30)).values,"RSI55상향→45하향":hold((r>55).values,(r<45).values)}
    print("==",N[c])
    for k,v in Z.items():e,t,q=bt(c,v);print("%-20s 연%5.1f 낙폭%4.0f ~20 %5.1f 21~24 %5.1f 25~ %5.1f"%(k,*st(e)),"매매",len(t),"투자%.0f%%"%(q*100))
