import pandas as pd
pd.set_option("display.width",230,"display.max_rows",300);R=pd.read_pickle("flex.pkl");sh=lambda x:print(x.round(1).to_string(index=False))
for b in("소형","중형","대형"):
    q=R[R["크기"]==b];print("####",b,len(q),"플러스 %.0f%%"%((q["연"]>0).mean()*100),">14.1",(q["연"]>14.1).sum(),"전후둘다플러스 %.0f%%"%(((q["전"]>0)&(q["후"]>0)).mean()*100));sh(q.nlargest(8,"연"));t=q.nlargest(10,"전");print("전 상위10 %.1f → 후 %.1f 낙폭 %.0f"%(t["전"].mean(),t["후"].mean(),t["후낙폭"].mean()))
print(R.pivot_table(index="매도",columns="크기",values=["연","후","승률","보유"],aggfunc="median").round(1).to_string())
print(R.pivot_table(index="후보",columns="크기",values=["연","후","낙폭"],aggfunc="median").round(1).to_string());print(R.pivot_table(index="신호",columns="크기",values=["연","후"],aggfunc="median").round(1).to_string())
