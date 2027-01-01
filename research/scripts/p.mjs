import {run,PLANS,build} from "./ethls.mjs";
let k=[],t=Date.UTC(2017,11,1);for(;;){const a=await(await fetch(`https://data-api.binance.vision/api/v3/klines?symbol=ETHUSDT&interval=4h&startTime=${t}&limit=1000`)).json();for(const x of a)k.push({t:x[0],T:x[6],o:+x[1],h:+x[2],l:+x[3],c:+x[4]});if(a.length<1000)break;t=a.at(-1)[0]+1}
k=k.filter(x=>x.T<Date.now());const e=build(k,Date.UTC(2026,11,28,4),Date.UTC(2018,0,1));
console.log(k.length,e.px,e.lv);for(const a of e.acc)console.log(a.name,a.lev,"연",a.bt.cagr.toFixed(1),a.bt.mdd.toFixed(0),"승",a.bt.win.toFixed(0),a.bt.n,a.bt.liq,"모의",a.v,a.d);
for(const p of PLANS){const r=run(k,p,1,Date.UTC(2020,0,1));console.log(p.name,"2020~",((r.v**(1/((r.eq.at(-1)[0]-r.eq[0][0])/31557600e3))-1)*100).toFixed(1),(r.mdd*100).toFixed(0))}
