from combo import *
SL=pickle.load(open("sleeves.pkl","rb"));cal=pd.DatetimeIndex(pd.to_datetime(d))
c2={}
for to,fr,win,od,tp,n in itertools.product((0,1),("M","Q"),(0,1),(0,1),(.15,.2),(20,30)):
    nm="·".join(["회전율빼기"]*to+["매월" if fr=="M" else "분기"]+["11~4월"]*win+["많이빠진순"]*od+[f"익절{int(tp*100)}",f"{n}종목"]);kw=dict(freq=fr,n=n,tp=tp,win=bool(win),flt=TO>.03 if to else None,order=(ra_,60) if od else None);c2[nm]=[run(**kw,k=k) for k in(0,2,4)]
pickle.dump(c2,open("sqv2.pkl","wb"));R=pd.DataFrame([(n,*st4(z[0][0]),*np.mean([st4(a) for a,_ in z],0),z[0][1].mean()*100) for n,z in c2.items()],columns="이름 연 낙폭 앞 뒤 평균연 평균낙폭 평균앞 평균뒤 비중".split());R["점수"]=R.평균앞/-R.평균낙폭
pd.set_option("display.width",230);pd.set_option("display.max_colwidth",60);pd.set_option("display.unicode.east_asian_width",True)
print("종목 단계 조합",len(R),"| 기본보다 평균 연↑",(R.평균연>11.7).sum());print("\n평균연 상위 8");print(R.sort_values("평균연",ascending=False).head(8).round(1).to_string(index=False));print("\n2020까지 성적순 8 → 이후");print(R.sort_values("평균앞",ascending=False).head(8).round(1).to_string(index=False))
for c_ in("회전율빼기","분기","11~4월","많이빠진순","익절15","30종목"):
    a=R.이름.str.contains(c_);print("%-8s 있음/없음 평균: 연 %.1f/%.1f 낙폭 %.0f/%.0f 21~ %.1f/%.1f"%(c_,R[a].평균연.mean(),R[~a].평균연.mean(),R[a].평균낙폭.mean(),R[~a].평균낙폭.mean(),R[a].평균뒤.mean(),R[~a].평균뒤.mean()))
