// 숏만 UT 도 필요 → 롱숏 실행에서 방향별로 자산곡선 분리
import fs from "node:fs";import {run,RULE,utOf} from "../../coin/paper.mjs";
const o={};for(const s of ["ETH","SOL"]){const k=JSON.parse(fs.readFileSync(`k2h_${s}.json`)),bf=Date.parse(s==="ETH"?"2017-10-01T00:00:00Z":"2020-09-01T00:00:00Z");
 for(const key of [7,9,11,13,15]){const u=utOf(k,key),neg={...u,pos:u.pos.map(x=>x===-1?1:x===1?-1:0)};
  for(const [n,lo] of [["롱만",true],["롱숏",false]])o[`${s}|${key}|${n}`]=run(k,{kind:"ut",key,longOnly:lo,lev:1},bf,{...RULE,cost:.001,fund:lo?0:RULE.fund}).eq;
  // 숏만: 롱 신호 때는 쉼 (pos 1→0)
  o[`${s}|${key}|숏만`]=run(k,{kind:"ut",key,longOnly:false,lev:1},bf,{...RULE,cost:.001},{...u,pos:u.pos.map(x=>x===-1?-1:0)}).eq;}}
fs.writeFileSync("cyc2.json",JSON.stringify(o));
