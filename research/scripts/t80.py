from fut80 import *
f={c:A[c].first_valid_index().year for c in A};print(sorted(f.items(),key=lambda x:x[1]))
def yr(e,a,b):
    x=e[a:b];return "%.1f/%.0f"%st(x) if len(x)>200 else "-"
for lab,U in(("1983년부터 있던 것",[c for c in A if f[c]<=1983]),("전체",list(A))):
    print(lab,len(U),U)
    for a,b in((20,10),(55,20),(100,50),(200,100)):
        for rk in(.001,.005):
            for lag in(1,0):
                e,T,l=run(U,a,b,risk=rk,start="1980-01-01",lag=lag);print(" ",a,b,"위험%.1f%%"%(rk*100),"다음날" if lag else "당일",*[f"{x[0][2:4]}~{x[1][2:4]} {yr(e,*x)}" for x in(("1980","1982"),("1983","1988"),("1989","2000"),("2001","2010"),("2011","2020"),("2021","2024"))])
e=run(list(A),20,10,risk=.005,start="1983-01-01",lag=0)[0];print("20/10 0.5% 연도별",(e.resample("YE").last().pct_change()*100).round(0)[:8].tolist(),(e[:"1983"].iloc[-1]-1)*100)
