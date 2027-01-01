import {createRequire} from "node:module";import {run,PLANS,RULE} from "./ethls.mjs";
const CE=createRequire(import.meta.url)("../../docs/coin-engine.js");
const j=await(await fetch("https://himk9094-png.github.io/hwandong-quant/coin.json?x="+Date.now())).json();console.log("앱 ETH UT",JSON.stringify(j.bt4h.ETH));
let k=[],t=Date.UTC(2017,11,1);for(;;){const a=await(await fetch(`https://data-api.binance.vision/api/v3/klines?symbol=ETHUSDT&interval=4h&startTime=${t}&limit=1000`)).json();for(const x of a)k.push({t:x[0],T:x[6],o:+x[1],h:+x[2],l:+x[3],c:+x[4]});if(a.length<1000)break;t=a.at(-1)[0]+1}
k=k.filter(x=>x.T<Date.now());const F=Date.UTC(2018,0,1);
function rep(n,eq,tr){let pk=1,m=0,pv=1,y={},cur=null;for(const[T,v]of eq){pk=Math.max(pk,v);m=Math.min(m,v/pk-1);const Y=new Date(T).getUTCFullYear();(y[Y]??=[pv,v])[1]=v;pv=v}
 const N=(eq.at(-1)[0]-eq[0][0])/31557600e3,c=(Math.max(eq.at(-1)[1],1e-9)**(1/N)-1)*100;
 console.log(n.padEnd(26),"연",c.toFixed(1),"낙폭",(m*100).toFixed(0),"비",(c/-m/100).toFixed(2),"연매매",(tr/N).toFixed(0),Object.entries(y).map(([a,b])=>a.slice(2)+":"+((b[1]/b[0]-1)*100).toFixed(0)).join(" "));return c}
const C=k.map(b=>b.c),H=k.map(b=>b.h),L=k.map(b=>b.l);
// UT: 신호봉 종가 체결, 수량 고정(진입 때 자산×lev), 롱 펀딩
function ut(key,atr,short,lev,cost,sz=1){const p=CE.utbot(C,H,L,key,atr).pos;let E=1,d=0,q=0,a=0,n=0,eq=[];
 for(let i=1;i<k.length;i++){const b=k[i];if(b.T<F)continue;if(d>0&&new Date(b.t).getUTCHours()%8===0)E-=.0001*q*b.o;
  let w=p[i]===1?1:p[i]===-1?(short?-1:0):0;
  if(w!==d){if(d){E+=q*d*(b.c-a)-q*b.c*cost;q=0}d=w;if(d&&E>0){q=E*lev*sz/b.c;E-=q*b.c*cost;a=b.c;n++}}
  const v=d?E+q*d*(b.c-a):E;eq.push([b.T,Math.max(v,0)]);if(v<=0)break}return[eq,n]}
for(const cost of[.0007,.0015]){console.log("== 비용",cost);const R={...RULE,cost};
 for(const lev of[1,2]){
 rep(`UT 7·20 롱만 ${lev}배`,...ut(7,20,0,lev,cost));rep(`UT 7·20 롱숏 ${lev}배`,...ut(7,20,1,lev,cost));
 for(const p of PLANS){const r=run(k,p,lev,F,R);rep(`cis ${p.name} ${lev}배`,r.eq,r.closed)}
 const r=run(k,PLANS[0],lev,F,{...R,unit:1,max:1});rep(`cis 한번에100 ${lev}배`,r.eq,r.closed)}}
console.log("== UT 설정 민감도 1배 비용0.07 (키: 롱만/롱숏)");
for(const key of[2,3,4,5,6,7,8,9,10,12]){rep(`UT ${key}·20 롱만`,...ut(key,20,0,1,.0007));rep(`UT ${key}·20 롱숏`,...ut(key,20,1,1,.0007))}
console.log("== cis 민감도 1배 불타기");
for(const hi of[60,90,120,150,180,240])for(const lo of[30,60,90])if(lo<hi){const r=run(k,PLANS[0],1,F,{...RULE,hi,lo});rep(`cis ${hi/6}일/${lo/6}일`,r.eq,r.closed)}
console.log("== UT + 첫25% 불타기3% / 물타기1% (롱숏, 1배·2배, 비용0.07) + 낮춘 비중");
function uts(key,short,lev,gap,dir,unit=.25,mx=4){const p=CE.utbot(C,H,L,key,20).pos;let E=1,E0=1,d=0,q=0,a=0,ls=0,m=0,n=0,eq=[],liq=0;
 for(let i=1;i<k.length;i++){const b=k[i];if(b.T<F)continue;
  if(d){const x=d>0?b.l:b.h;if(E+q*d*(x-a)<=q*x*.01){liq=1;eq.push([b.T,0]);break}if(d>0&&new Date(b.t).getUTCHours()%8===0)E-=.0001*q*b.o}
  const w=p[i]===1?1:p[i]===-1?(short?-1:0):0;
  if(w!==d){if(d){E+=q*d*(b.c-a)-q*b.c*.0007;q=0}d=w;if(d){E0=E;q=E*lev*unit/b.c;E-=q*b.c*.0007;a=ls=b.c;m=1;n++}}
  else if(d&&m<mx&&d*dir*(b.c/ls-1)>=gap){const z=E0*lev*unit/b.c;E-=z*b.c*.0007;a=(a*q+b.c*z)/(q+z);q+=z;m++;ls=b.c}
  eq.push([b.T,d?E+q*d*(b.c-a):E])}
 return[eq,n,liq]}
for(const lev of[1,2])for(const key of[5,6,7,8,9,10])for(const[nm,g,D]of[["불타기",.03,1],["물타기",.01,-1]]){const r=uts(key,1,lev,g,D);rep(`UT${key} 롱숏 ${nm} ${lev}배${r[2]?" 청산":""}`,...r)}
for(const lev of[1,2])for(const[nm,g,D]of[["불타기",.03,1],["물타기",.01,-1]]){const r=uts(7,0,lev,g,D);rep(`UT7 롱만 ${nm} ${lev}배${r[2]?" 청산":""}`,...r)}
