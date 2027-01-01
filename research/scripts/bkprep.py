import warnings;warnings.filterwarnings("ignore")
s=open("trade.py").read();exec(s[:s.index("M=S.reb_days")])
import gc
print("재무",list(F.keys()));print("행렬",[k for k in m if not k.startswith("_")][:40]);T=len(d);print(T,d[0],d[-1],len(m["codes"]))
f32=lambda a:np.asarray(a,dtype=np.float32)
al=np.asarray(m["alive"]).astype(bool);tr=np.asarray(m["tradable"]).astype(bool);ls=np.asarray(m["listing_state"])[:T]>0
g=np.asarray(m["guard"])[:T]>0;st=np.asarray(m["static_ok"]).astype(bool);fl=np.asarray(m["flags"]).astype(bool);v20=f32(m["val20"]);kp=np.asarray(m["kospi"]).astype(bool)
uni=al&~ls&~g&~fl&(v20>=1e8)
uni&=st if st.ndim==2 else st[None,:]
O={k:f32(F[k]) for k in F if hasattr(F[k],"shape") and getattr(F[k],"ndim",0)==2}
px=None
for k in("close","px","price"):
    if k in m:px=f32(m[k]);print("가격키",k)
np.savez("bk.npz",d=np.array(d),c=np.array(list(m["codes"])),ret=f32(m["ret"]),gap=f32(m["gap"]),intra=f32(m["intra"]),mcap=f32(m["mcap"]),shares=f32(m["shares"]),v20=v20,val=f32(m["val"]),kp=kp,uni=uni,tr=tr,al=al,**{"F_"+k:v for k,v in O.items()})
print("유니버스 하루 평균",uni[250:].sum(1).mean(),"저장")
