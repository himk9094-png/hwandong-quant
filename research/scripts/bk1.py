from bk import *
print("기간",d[st],d[-1],"종목",len(K_));U=uni.copy();U[:st]=False;U[-1]=False
def two(x,w):
    a=np.nanmean(x[:Y21][w[:Y21]])*100;b=np.nanmean(x[Y21:][w[Y21:]])*100;return a,b
def line(nm,w):
    w0=sh(w);w0[0]=False;w0=w0&uni   # 낮 매매는 전날 종가까지의 정보
    a=two(ON,w);b=two(ID,w0);print("%-24s 밤 %+.3f / %+.3f   낮 %+.3f / %+.3f   건 %d"%(nm,*a,*b,w.sum()))
print("하루 평균 %, 비용 전, (2016~20 / 2021~26)")
for nm,w in(("전체",U),("코스피",U&kp),("코스닥",U&~kp)):line(nm,w)
c=np.nanmean(np.stack([rk(FA[k],U) for k in("저PER","저PBR","저PSR","저PCR")]),axis=0);FA["콤보(PER+PBR+PSR+PCR)"]=c
print("-- 책의 유형");
for k,v in BO.items():line(k,U&v)
print("-- 지표 상위 10% / 하위 10%")
RK={}
for k,v in FA.items():
    r=rk(v,U);line(k+" 상위",U&(r>.9));line("   반대쪽",U&(r<=.1))
print("-- 달력(전체 종목 평균)")
for nm,q in [(f"{m}월",mo==m) for m in range(1,13)]+[(x+"요일",wd==i) for i,x in enumerate("월화수목금")]+[("연휴·휴장 전날",pre),("연휴·휴장 다음날",post)]+[(f"월말 {-i}번째 전",rev_==-i) for i in(5,4,3,2,1)]+[(f"월초 {i}일째",pos==i) for i in(1,2,3,4,5)]:
    w=U&q[:,None];w2=uni&q[:,None];w2[:st]=False;a=two(ON,w);b=two(ID,w2);print("%-16s 밤 %+.3f / %+.3f   낮 %+.3f / %+.3f  날 %d"%(nm,*a,*b,q[st:].sum()))
