import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from etf6 import *
NO=ALL&False;x26=np.asarray((ix>=S0)&(ix<"2026"))
for n in("반도체","KODEX200","200IT"):
    z=Y[n]
    for lb,nt,dr in(("낮만(미국-0.5%↓)",NO,u<-.005),("밤만(금요일뺌)",fri,NO),("밤+낮",fri,u<-.005)):
        print(n,lb,"전체 %.1f/%.0f"%S2(run(z,nt,dr)[0],W["16.10~"]),"2026 빼고 %.1f/%.0f"%S2(run(z,nt,dr)[0],x26),"한쪽+0.05%% %.1f/%.0f"%S2(run(z,nt,dr,1,.0005)[0],W["16.10~"]),"한쪽+0.1%% %.1f/%.0f"%S2(run(z,nt,dr,1,.001)[0],W["16.10~"]),"매매 연 %.0f"%run(z,nt,dr)[1])
    print(n,"보유 2026 빼고 %.1f/%.0f"%S2(z["bh"],x26))
z=Y["반도체"];r=run(z,NO,u<-.005)[0];print("낮만 연도별"," ".join("%d:%+.0f"%(y,(np.prod(1+r[yv==y])-1)*100) for y in range(2015,2027)))
r=run(z,fri,u<-.005)[0];last=ix>=ix[-60];print("최근 60일 %.1f%%, 보유 %.1f%%"%((np.prod(1+r[last])-1)*100,(np.prod(1+z["bh"][last])-1)*100))
