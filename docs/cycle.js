/* 원자재 사이클 탭(참고용, 자동매매 없음). 데이터 = cycle.json (backtest/cycle.py, 한 달에 한 번 갱신) */
(function(){
"use strict";
var J=null,loading=false,err=false,cur=null,LB=["많이 쌈","조금 쌈","보통","비쌈","많이 비쌈"];
function sg(v){return (v>0?"+":"")+v+"%"}
function usd(v){return "$"+v.toLocaleString("en-US",{maximumFractionDigits:v<100?2:0})}
function ym(s){return s.slice(0,4)+"년 "+ +s.slice(5)+"월"}
function dur(m){var y=Math.floor(m/12),r=m%12;return (y?y+"년":"")+(y&&r?" ":"")+(r||!y?r+"달":"")}
function addM(s,n){var t=+s.slice(0,4)*12+ +s.slice(5)-1+n;return Math.floor(t/12)+"-"+("0"+(t%12+1)).slice(-2)}
function avg10(p){var o=[],s=0;p.forEach(function(v,i){s+=v;if(i>=120)s-=p[i-120];o.push(i>=83?s/Math.min(i+1,120):null)});return o}
function jo(w,a,b){return w+((w.charCodeAt(w.length-1)-44032)%28?a:b)}
function left(x){return x.zone<2?"싼 구간":x.buy_gap>-1?"싼 구간 바로 위":"싼 구간까지 "+x.buy_gap+"%"}
function where(x){return x.turns.length?(x.dir>0?"저점에서 오른 지 ":"고점에서 내린 지 ")+dur(x.since):"방향 확인 안 됨"}

function chart(x){
  var el=HQ.el,ns="http://www.w3.org/2000/svg",W=340,H=210,T=14,B=22,A=avg10(x.px),n=x.px.length,all=x.px.concat(A.filter(Boolean));
  var lo=Math.log(Math.min.apply(null,all)),hi=Math.log(Math.max.apply(null,all));
  function X(i){return i/(n-1)*(W-2)+1}function Y(v){return T+(hi-Math.log(v))/(hi-lo)*(H-T-B)}
  function S(t,a,txt){var e=document.createElementNS(ns,t);Object.keys(a).forEach(function(k){e.setAttribute(k,a[k])});if(txt!=null)e.textContent=txt;svg.appendChild(e);return e}
  function path(v){var d="",on=false;v.forEach(function(y,i){if(y==null){on=false;return}d+=(on?"L":"M")+X(i).toFixed(1)+" "+Y(y).toFixed(1);on=true});return d}
  var box=el("div"),svg=document.createElementNS(ns,"svg");svg.setAttribute("viewBox","0 0 "+W+" "+H);svg.setAttribute("role","img");svg.setAttribute("class","pfchart");svg.style.height="auto";svg.style.touchAction="pan-y";
  svg.setAttribute("aria-label",x.k+" 월평균 가격과 10년 평균, "+ym(x.start)+"부터 "+ym(J.last)+"까지");
  var y0=+x.start.slice(0,4);for(var y=Math.ceil((y0+1)/10)*10;y<=+J.last.slice(0,4)-3;y+=10){var i=(y-y0)*12-(+x.start.slice(5)-1);S("line",{x1:X(i),x2:X(i),y1:T,y2:H-B,stroke:"var(--line)","stroke-width":1});S("text",{x:X(i),y:H-6,"font-size":10,"text-anchor":"middle",fill:"var(--mut)"},y)}
  S("path",{d:path(A),fill:"none",stroke:"var(--l2)","stroke-width":1.6,"stroke-dasharray":"4 3"});
  S("path",{d:path(x.px),fill:"none",stroke:"var(--l1)","stroke-width":1.6,"stroke-linejoin":"round"});
  x.turns.forEach(function(t){var i=(+t[1].slice(0,4)-y0)*12+ +t[1].slice(5)- +x.start.slice(5),c=X(i),d=Y(t[2]),up=t[0]==="고",q=up?-1:1;
    S("path",{d:"M"+(c-4)+" "+(d+q*10)+"h8l-4 "+(-q*7)+"z",fill:up?"var(--up)":"var(--dn)",stroke:"var(--bg)","stroke-width":1})});
  var cross=S("line",{y1:T,y2:H-B,stroke:"var(--mut)","stroke-width":1,visibility:"hidden"}),dot=S("circle",{r:4,fill:"var(--l1)",stroke:"var(--bg)","stroke-width":2,visibility:"hidden"});
  var tip=el("div","small");tip.setAttribute("aria-live","off");
  function rest(){tip.textContent="실선은 가격, 점선은 10년 평균, ▼는 고점, ▲는 저점입니다. 그래프를 짚으면 그달 값이 나옵니다.";cross.setAttribute("visibility","hidden");dot.setAttribute("visibility","hidden")}
  function move(e){var r=svg.getBoundingClientRect(),i=Math.max(0,Math.min(n-1,Math.round((e.clientX-r.left)/r.width*(n-1))));
    cross.setAttribute("x1",X(i));cross.setAttribute("x2",X(i));dot.setAttribute("cx",X(i));dot.setAttribute("cy",Y(x.px[i]));cross.setAttribute("visibility","visible");dot.setAttribute("visibility","visible");
    tip.textContent=ym(addM(x.start,i))+" "+usd(x.px[i])+(A[i]?", 10년 평균의 "+(x.px[i]/A[i]).toFixed(2)+"배":"")}
  svg.addEventListener("pointermove",move);svg.addEventListener("pointerdown",move);svg.addEventListener("pointerleave",rest);rest();
  box.appendChild(svg);box.appendChild(tip);return box;
}
function table(L,h,rows){
  var el=HQ.el,t=el("table"),r=el("tr");h.forEach(function(x){r.appendChild(el("th",null,x))});t.appendChild(r);
  rows.forEach(function(c){r=el("tr");c.forEach(function(x){var d=el("td");if(Array.isArray(x)){d.appendChild(el("div",x[2]||"",x[0]));if(x[1])d.appendChild(el("div","small",x[1]))}else d.textContent=x;r.appendChild(d)});t.appendChild(r)});
  var f=el("div","table-frame");f.tabIndex=0;f.appendChild(t);L.appendChild(f);
}
function cell(z){return z?[sg(z.r),"오른 비율 "+z.up+"%",HQ.cls(z.r)]:"–"}
function p(L,s){L.appendChild(HQ.el("p","desc",s))}

function detail(L,x){
  var el=HQ.el,b=el("button","unfold","← 원자재 전체");b.type="button";b.onclick=function(){cur=null;HQ.render();window.scrollTo(0,0)};L.appendChild(b);
  L.appendChild(el("div","sec",x.k+": "+LB[x.zone]));
  var g=el("div","grid");[["가격 (1"+x.unit+")",usd(x.now)],["10년 평균의",x.ratio.toFixed(2)+"배"],["싼 구간 시작",usd(x.buy)]].forEach(function(z){var c=el("div","cell");c.appendChild(el("div","k",z[0]));c.appendChild(el("div","v",z[1]));g.appendChild(c)});L.appendChild(g);
  p(L,x.zone<2?"지금이 과거 기준으로 싼 구간입니다. "+(x.cheap?"그래도 과거에 쌀 때 산 달의 "+(100-x.cheap.up)+"%는 3년 뒤 손해였고, ":"")+"하락이 몇 년 더 이어질 수도 있습니다.":(x.buy_gap>-1?"싼 구간 바로 위에 있습니다.":"지금보다 "+Math.abs(x.buy_gap)+"% 내려가야 싼 구간입니다.")+(x.zone>2?" 지금은 새로 사기에 비싼 자리입니다.":""));
  L.appendChild(chart(x));
  L.appendChild(el("div","sec","지금은 사이클 어디쯤"));
  if(x.turns.length){
    var med=x.dir>0?x.up:x.down;
    p(L,where(x)+"째이고, 그때보다 "+sg(x.move)+"입니다."+(med?" 과거에는 "+(x.dir>0?"오름":"내림")+"이 보통 "+dur(med)+" 이어졌습니다. 그 기간을 넘겼다고 곧 방향이 바뀐다는 뜻은 아닙니다.":""));
    if(x.span)p(L,"저점에서 다음 저점까지 짧으면 "+x.span[0]+"년, 길면 "+x.span[1]+"년, 평균 "+x.span[2]+"년이었습니다("+x.span[3]+"번).");
    L.appendChild(el("div","small","간격이 들쭉날쭉해서 햇수만 보고 사면 안 됩니다."));
  }
  L.appendChild(el("div","sec",jo(x.k,"을","를")+" 그때 샀다면 3년 뒤"));
  table(L,["산 때","3년 뒤 평균","살펴본 달"],[["쌀 때 (0.9배 아래)",cell(x.cheap),x.cheap?x.cheap.n+"달":"–"],["비쌀 때 (1.2배 이상)",cell(x.dear),x.dear?x.dear.n+"달":"–"]]);
  if(x.cheap&&x.dear&&x.cheap.r<=x.dear.r)L.appendChild(el("div","banner",jo(x.k,"은","는")+" 이 방법이 잘 맞지 않았습니다. 싸게 산다고 결과가 더 좋지 않았으니 쌈·비쌈 표시로 살 때를 정하지 마세요. 비쌀 때 사라는 뜻도 아닙니다."));
  L.appendChild(el("div","sec","살 수 있는 상품"));
  if(x.etf){
    p(L,x.etf.n+" ("+x.etf.c+")"+(x.etf.gap?": "+ym(x.etf.gap.from)+"부터 ETF는 연 "+x.etf.gap.etf+"%, 현물은 연 "+x.etf.gap.spot+"%였습니다.":""));
    if(x.etf.gap&&x.etf.gap.etf<x.etf.gap.spot-1)L.appendChild(el("div","banner","이 ETF는 현물보다 해마다 "+(x.etf.gap.spot-x.etf.gap.etf).toFixed(1)+"%p씩 뒤처졌습니다. 길게 들고 갈수록 차이가 커집니다."));
  }else p(L,x.k==="천연가스"?"길게 들고 갈 상품이 없습니다. 미국 천연가스 ETF(UNG)는 선물을 갈아타는 비용 때문에 2007년부터 해마다 약 30%씩 줄었습니다.":"이 화면에서 비교하는 국내 ETF는 없습니다.");
  L.appendChild(el("div","sec","지난 사이클"));
  var R=[];x.turns.forEach(function(t,i){var q=x.turns[i+1];if(q)R.push([t[0]==="저"?"오름":"내림",[ym(t[1]),"→ "+ym(q[1])],dur((+q[1].slice(0,4)-t[1].slice(0,4))*12+ +q[1].slice(5)-t[1].slice(5)),[sg(Math.round((q[2]/t[2]-1)*100)),"",HQ.cls(q[2]-t[2])]])});
  table(L,["방향","기간","걸린 시간","변화"],R.reverse());
  L.appendChild(el("div","small","저점에서 "+(x.k==="금"?"35%":"50%")+" 넘게 오르거나 고점에서 "+(x.k==="금"?"25%":"33%")+" 넘게 내렸을 때만 방향이 바뀐 것으로 셉니다. 고점과 저점은 지나고 나서야 알 수 있습니다."));
}
function draw(L){
  var el=HQ.el,x=J.items.find(function(z){return z.k===cur});if(x)return detail(L,x);
  var I=J.items.slice().sort(function(a,b){return a.ratio-b.ratio}),C=I.filter(function(z){return z.zone<2});
  L.appendChild(el("div","sec","원자재 사이클"));
  p(L,"길게 들고 갈 원자재를 언제 사면 좋은지 보는 참고 화면입니다. 자동매매는 하지 않습니다.");
  L.appendChild(el("div","banner",C.length?"지금 싼 구간: "+C.map(function(z){return z.k}).join(", "):"지금 싼 구간에 들어온 원자재가 없습니다."));
  I.forEach(function(z){L.appendChild(HQ.line({name:z.k,sub:["10년 평균의 "+z.ratio.toFixed(2)+"배, "+where(z)],e1:LB[z.zone],e2:left(z),go:function(){cur=z.k;HQ.render();window.scrollTo(0,0)}}))});
  L.appendChild(el("div","sec","몇 년 주기였나"));
  p(L,"저점에서 다음 저점까지 걸린 햇수와, 한 번 오르고 내릴 때 보통 걸린 시간입니다.");
  table(L,["원자재","주기 평균","오름","내림"],J.items.map(function(z){return [z.k,z.span?[z.span[2]+"년",z.span[0]+"~"+z.span[1]+"년"]:"–",z.up?dur(z.up):"–",z.down?dur(z.down):"–"]}));
  L.appendChild(el("div","sec","싸게 사면 정말 나았나"));
  p(L,"원자재 17개를 1960년부터 보면, 10년 평균보다 쌀 때 산 쪽이 3년 뒤 더 좋았습니다. 수익은 1년치가 아니라 그 기간을 모두 합친 것입니다. 17개 중 "+J.wins[0]+"개에서 그랬고"+(J.against.length?" "+jo(J.against.join(", "),"은","는")+" 반대였습니다.":" 반대인 것은 없었습니다."));
  table(L,["산 때 가격","1년 뒤","3년 뒤"],J.zones.map(function(z){return [[z.label,z.hi>9?z.lo+"배 이상":z.lo?z.lo+"~"+z.hi+"배":z.hi+"배 아래"],cell(z.y1),cell(z.y3)]}).concat([["아무 때나",cell(J.base.y1),cell(J.base.y3)]]));
  table(L,["나눠 본 기간","쌀 때 → 3년 뒤","비쌀 때 → 3년 뒤"],J.halves.map(function(h){return [h.name,cell(h.cheap),cell(h.dear)]}));
  L.appendChild(el("div","sec","햇수만 보고 사도 되나"));
  p(L,"코인 4년 주기처럼 정해진 햇수는 찾지 못했습니다. 저점 사이 간격이 얼마나 일정한지 17개를 시험했더니, 무작위로 섞은 가격보다 뚜렷하게 규칙적인 것은 밀 하나뿐이었습니다. 17개를 시험하면 하나쯤은 우연히도 나옵니다. 그래서 햇수가 아니라 가격이 싼지로 판단합니다.");
  L.appendChild(el("div","small","달러 현물 가격 기준입니다. 선물 ETF는 선물을 갈아타는 비용 때문에 오래 들수록 이보다 덜 벌 수 있습니다. 세금, 수수료, 환율, 물가도 빠져 있습니다. 같은 시기에 여러 원자재가 함께 움직여서 실제 근거는 표에 보이는 달 수보다 적습니다. 앞으로도 같다는 보장은 없습니다."));
  L.appendChild(el("div","small","자료 World Bank Commodity Price Data (CC BY 4.0), "+ym(J.last)+" 평균까지, 갱신 "+J.generated));
}
function render(L){
  if(J)return draw(L);
  if(err)return HQ.retry(L,"원자재 자료를 불러오지 못했습니다.",function(){err=false});
  L.appendChild(HQ.el("div","empty","불러오는 중…"));
  if(loading)return;loading=true;
  fetch("cycle.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(j){
    if(j.items.some(function(x){return x.ratio==null}))throw 0;J=j;
    J.items.forEach(function(x){x.zone=Math.max(0,Math.min(4,x.zone))})}).catch(function(){err=true}).then(function(){loading=false;HQ.render()});
}
window.CY={render:render,home:function(){cur=null}};
})();
