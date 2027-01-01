s=open("allin.py").read();exec(s[:s.index('if __name__=="__main__":')])
def run(sg,slp,a,nn):
    z=[]
    for o in OR[:3]:e,nt,nw,sr,ag=sx(sg,o,Gp,In,IH,VOL,Al,Tr,Ls,last,TX,M[0],S.COMM+slp,nn,*[float(v) for v in a[:4]],a[4],False,False);z.append([*met(e),nw/max(nt,1)*100])
    return np.mean(z,axis=0).round(1)
Lg=PO_["대형"]&base;Bk=PT["250일 신고가"]|PT["60일 전고점 돌파"]|PT["깃발형"]|PT["역헤드앤숄더"]
for nm,q in(("대형 신고가",PT["250일 신고가"]),("대형 신고가·깃발·역H&S·전고점",Bk)):
    for x,a in(("60일",(0,0,0,0,60)),("+15%추적",(0,0,.15,.10,250)),("고점-15%",(0,0,.001,.15,250))):print(nm,x,run(q&Lg,.001,a,10),run(q&Lg,.001,a,20))
Sm=PO_["소형"]&base;bad=PT["거래량 장대양봉"]|PT["250일 신고가"]|PT["갭상승 유지"]|PT["60일 전고점 돌파"];rec=bad.copy()
for w in range(1,10):rec|=sh(bad,w)
for nm,q in(("소형 아무거나",Sm),("소형 급등신호 최근10일 없음",Sm&~rec),("소형 급등신호 있음",Sm&rec)):print(nm,run(q,.005,(.2,0,0,0,120),10),run(q,.005,(0,0,.15,.10,250),10))
