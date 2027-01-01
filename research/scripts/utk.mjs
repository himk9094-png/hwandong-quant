import fs from "node:fs";import {run,RULE} from "../../coin/paper.mjs";
const o={};for(const s of ["ETH","SOL"]){const k=JSON.parse(fs.readFileSync(`k2h_${s}.json`));const bf=Date.parse(s==="ETH"?"2017-10-01T00:00:00Z":"2020-09-01T00:00:00Z");
 for(const key of [6,7,8,9,10,11,12,13,14,15,16])for(const lo of [true,false])o[`${s}|${key}|${lo?"롱만":"롱숏"}`]=run(k,{kind:"ut",key,longOnly:lo,lev:1},bf,{...RULE,cost:.001,fund:lo?0:RULE.fund}).eq;
 o[`${s}|보유`]=k.filter(b=>b.T>=bf).map(b=>[b.T,b.c]);}
fs.writeFileSync("utk.json",JSON.stringify(o));
