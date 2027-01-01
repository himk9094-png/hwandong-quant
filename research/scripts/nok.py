import pickle,numpy as np,combo3 as C3
z=pickle.load(open("robust.pkl","rb"))[0];y=C3.Ys();ys=C3.Ys("_밀림");yr=C3.yr
def ex(t,no):
    m=~np.isin(yr,no);return (np.prod(1+t[m])**(1/(m.sum()/len(yr)*C3.Yt))-1)*100
for nm,k,s in(("현금","현금",y),("KODEX200","KODEX200",y),("낮만","낮만",y),("낮만 밀림","낮만",ys),("낮밤","낮밤",y),("낮밤 밀림","낮밤",ys)):
    t=C3.mix(z,s[k],1);a=C3.st(t);Y={int(v):round((np.prod(1+t[yr==v])-1)*100) for v in np.unique(yr)}
    print("%-10s %.1f/%.0f (~20 %.1f, 21~ %.1f) | 2025 빼고 %.1f, 2025·26 빼고 %.1f | 손실 해 %d"%(nm,a[0],a[1],a[2],a[4],ex(t,[2025]),ex(t,[2025,2026]),sum(v<0 for v in Y.values())),Y)
print("KODEX200만",*(round(x,1) for x in C3.st(y["KODEX200"])[:2]),"2025 빼고 %.1f"%ex(y["KODEX200"],[2025]))
r,c,_=C3.sq(z);print("주식 비중 평균 %.0f%%"%((1-c.mean())*100))
