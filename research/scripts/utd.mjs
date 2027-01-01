import fs from "node:fs";import {execFileSync} from "node:child_process";
import {run,RULE} from "../../coin/paper.mjs";
const get=u=>JSON.parse(execFileSync("curl",["-s","-m","40","-f",u],{maxBuffer:1e8}).toString());
const out={};
for(const [sym,from] of [["ETH","2017-08-17"],["SOL","2020-08-11"]]){
  const f=`k2h_${sym}.json`;let k=[];
  if(fs.existsSync(f))k=JSON.parse(fs.readFileSync(f));else{let t=Date.parse(from+"T00:00:00Z");for(;;){const j=get(`https://data-api.binance.vision/api/v3/klines?symbol=${sym}USDT&interval=2h&startTime=${t}&limit=1000`);if(!j.length)break;k.push(...j.map(x=>({t:x[0],T:x[6],o:+x[1],h:+x[2],l:+x[3],c:+x[4]})));if(j.length<1000)break;t=j[j.length-1][6]+1}
    k=k.filter(b=>b.T<Date.now());fs.writeFileSync(f,JSON.stringify(k))}
  console.log(sym,k.length,new Date(k[0].t).toISOString(),new Date(k[k.length-1].T).toISOString());
  for(const [nm,lo] of [["롱만",true],["롱숏",false]])for(const cost of [.0007,.002]){
    const a={kind:"ut",key:11,longOnly:lo,lev:1},bf=Date.parse(sym==="ETH"?"2018-01-01T00:00:00Z":"2020-09-01T00:00:00Z"),r=run(k,a,bf,{...RULE,cost,fund:nm==="롱만"?0:RULE.fund});
    const y=(r.eq[r.eq.length-1][0]-r.eq[0][0])/31557600e3;console.log(sym,nm,"비용",cost,"연",((r.v**(1/y)-1)*100).toFixed(1),"낙폭",(r.mdd*100).toFixed(0),"매매",r.closed,"년",y.toFixed(1));
    out[`${sym}_${nm}${cost===.0007?"":"_비쌈"}`]=r.eq;out[`${sym}_보유`]=k.map(b=>[b.T,b.c]);
  }
}
fs.writeFileSync("ut_eq.json",JSON.stringify(out));
