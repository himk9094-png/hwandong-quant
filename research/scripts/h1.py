import turtle_ as t;from turtle_ import *
p0=t.prep;M=[1.]
def prep(P,a,b):
    h,l,n=p0(P,a,b);return h,l,n*M[0]
t.prep=prep;S="2018-01-01"
def y26(e):
    a=e[e.index<"2026"].iloc[-1];return (e.iloc[-1]/a-1)*100
for nm,K in(("BTC·ETH",["BTC","ETH"]),("4종",["BTC","ETH","SOL","XRP"])):
    for iv,S_ in(("1h",((20,10,1),(55,20,1),(120,60,1),(240,120,1),(480,240,1),(480,240,4.9))),("4h",((20,10,1),(55,20,1),(120,60,1))),("1d",((20,10,1),(55,20,1)))):
        P=load([f"{c}_{iv}" for c in K])
        for a,b,k in S_:
            M[0]=k
            for c in((.001,.0005) if iv=="1h" else (.001,)):
                x=turtle(P,a,b,S,cost=c);show(f"{nm} {iv} {a}/{b} 손절N×{k} 비용{c:.2%} 26년{y26(x[0]):.0f}",x)
