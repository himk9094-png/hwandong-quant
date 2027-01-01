s=open("new.py").read().split('if __name__')[0];exec(s)
RK=pickle.load(open("rkn.pkl","rb"))
g=(1+m["gap"].values)*(1+m["intra"].values)-1
al=AL;bad=np.argwhere((np.nan_to_num(g)>.32)&al)
print("일간 +32% 넘는 날",len(bad))
sel={}
for (bk,i),d_ in RK.items():
    for s_ in ("accr","rev5"):
        for c in d_[s_][:20]: sel.setdefault((bk,c),[]).append((dates[i],s_))
ix={c:k for k,c in enumerate(m["codes"])}
z=[(dates[i],m["codes"][k],m["names"].iloc[k],round(g[i,k]*100),CL[i-1,k],m["open"].values[i,k],CL[i,k],MC[i-1,k]/1e8,MC[i,k]/1e8) for i,k in bad]
Z=pd.DataFrame(z,columns="d code name pct prev open close mc0 mc1".split());Z["mcr"]=Z.mc1/Z.mc0
print(Z.d.str[:4].value_counts().sort_index().to_dict());print(Z.sort_values("pct",ascending=False).head(15).to_string())
print(Z[(Z.d>="2026")].sort_values("pct",ascending=False).head(10).to_string())
print("그 중 시총은 그대로(오류 의심)",((Z.mcr<1.35)&(Z.pct>40)).sum())
