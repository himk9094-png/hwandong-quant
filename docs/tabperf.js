/* 목록 탭 위의 '이 탭대로 샀다면' 백테스트 카드. 데이터 = tabperf.json (매일 밤 collect 작업이 갱신). */
(function(){
"use strict";
var J=null,loading=false,err=false,KEY="hq_tp_open2",FJ=null,floading=false,ferr=false;
var ALLMKT={total:1,value:1,quality:1,mom:1,mf:1};
var COL=["var(--l1)","var(--l3)","var(--l2)","var(--l4)","var(--l5)"],GREY="var(--mut)";
function colr(L,i){return L.b?GREY:COL[i%COL.length]}
function X(){return window.HQ}
function pc(v,sign){return v==null?"–":(sign&&v>0?"+":"")+v.toFixed(1)+"%"}
function isOpen(){try{return localStorage.getItem(KEY)==="1"}catch(e){return false}}
function setOpen(v){try{localStorage.setItem(KEY,v?"1":"0")}catch(e){}}
function chart(lines,M){
  var W=600,H=230,pl=70,pr=8,pt=12,pb=32,ns="http://www.w3.org/2000/svg",lo=Infinity,hi=-Infinity;
  lines.forEach(function(L){L.c.forEach(function(v){if(v>0){lo=Math.min(lo,v);hi=Math.max(hi,v)}})});
  lo=Math.min(lo,1);var a=Math.log(lo),b=Math.log(hi),rg=(b-a)||1;
  function xx(i){return pl+i/(M.length-1)*(W-pl-pr)}
  function yy(v){return pt+(1-(Math.log(v)-a)/rg)*(H-pt-pb)}
  var svg=document.createElementNS(ns,"svg");svg.setAttribute("viewBox","0 0 "+W+" "+H);svg.style.width="100%";svg.style.height="auto";svg.style.display="block";
  svg.setAttribute("role","img");svg.setAttribute("aria-label","백테스트 자산 곡선");
  function mk(t,at){var e=document.createElementNS(ns,t);Object.keys(at).forEach(function(k){e.setAttribute(k,at[k])});svg.appendChild(e);return e}
  [0.25,0.5,1,2,4,8,16,32].forEach(function(v){if(v<lo*0.98||v>hi*1.02)return;var y=yy(v);if(v!==1&&(Math.abs(y-yy(1))<26||(v<1?Math.log2(1/v):Math.log2(v))%Math.ceil(26/Math.max(1,yy(1)-yy(2)))))return;mk("line",{x1:pl,x2:W-pr,y1:y,y2:y,stroke:"var(--line)","stroke-width":1});var t=mk("text",{x:pl-6,y:y+7,"text-anchor":"end","font-size":21,fill:"var(--mut)"});t.textContent=v+"배"});
  M.forEach(function(m,i){var y=m.slice(0,4);if(m.slice(5)==="01"&&(+y)%2===0){var t=mk("text",{x:xx(i),y:H-6,"text-anchor":"middle","font-size":21,fill:"var(--mut)"});t.textContent="'"+y.slice(2)}});
  lines.slice().reverse().forEach(function(L,ri){var i=lines.length-1-ri,d="",pen=false;L.c.forEach(function(v,k){if(v>0){d+=(pen?"L":"M")+xx(k).toFixed(1)+","+yy(v).toFixed(1);pen=true}else pen=false});
    var p=mk("path",{d:d,fill:"none",stroke:colr(L,i),"stroke-width":i===0?2.5:L.b?1.5:1.8,"stroke-linejoin":"round"});if(L.b)p.setAttribute("stroke-dasharray","4 4")});
  return svg;
}
function card(k){
  var T=J.tabs[k];if(!T)return null;var el=X().el,cls=X().cls;
  var fl=X().filt?X().filt():{mkt:"",cap:"",tv:"0",label:""},fkey=fl.mkt+"|"+fl.cap+"|"+fl.tv,note="";
  if(fkey!=="||0"){
    if(ALLMKT[k]&&FJ&&FJ.f[fkey]){var FF=FJ.f[fkey];T={cond:T.cond,lines:FF.tabs[k].concat([FF.bench]),months:FJ.months};note="필터("+fl.label+") 적용: 그 조건 안에서 점수 상위 20종목 · 비교선은 같은 조건 전체 동일비중."}
    else if(ALLMKT[k]&&!ferr){loadF();note="필터 적용 결과 불러오는 중…"}
    else note="이 카드는 필터("+fl.label+")를 반영하지 않습니다.";
  }
  var on=!!(X().sig&&X().sig()),si=-1;T.lines.forEach(function(l,i){if(l.sig)si=i});
  // '매수신호만'을 켜면 그 경우(신호 줄)를 맨 앞·제목으로, 끄면 신호 줄은 빼고 보여줌
  var lines=si<0?T.lines:on?[T.lines[si]].concat(T.lines.filter(function(l,i){return i!==si})):T.lines.filter(function(l,i){return i!==si});
  T={cond:T.cond,lines:lines,months:T.months};
  var box=el("details","tpcard");box.open=isOpen();
  box.addEventListener("toggle",function(){setOpen(box.open)});
  var L0=T.lines[0],y=L0.y||{};
  var sm=el("summary"),Y0=J.asof.slice(0,4),ys=[Y0,String(Y0-1)];
  var fon=fkey!=="||0"&&ALLMKT[k]&&FJ&&FJ.f[fkey];
  sm.innerHTML="<span class='tt'>"+(fon?"이 조건"+(on&&si>=0?"과 매수신호로":"으로"):on&&si>=0?"매수신호만 켜고":"이 탭대로")+" 샀다면<i>"+(box.open?"접기":"펼치기")+"</i></span>"+
    [["연수익",L0.cagr,0,cls(L0.cagr)],["최대낙폭",L0.mdd,0,""],[Y0.slice(2)+"년",y[Y0],1,cls(y[Y0])]].map(function(v){return "<span class='st'>"+v[0]+"<b class='"+v[3]+"'>"+pc(v[1],v[2])+"</b></span>"}).join("");
  box.addEventListener("toggle",function(){sm.querySelector("i").textContent=box.open?"접기":"펼치기"});
  box.appendChild(sm);
  var body=el("div");body.style.marginTop="8px";
  body.appendChild(chart(T.lines,T.months||J.months));
  if(note){var nt=el("div","small",note);nt.style.color="var(--warn)";body.appendChild(nt)}
  var tb=el("table","scrollt");tb.style.marginTop="6px";var hr=el("tr");["","연수익","최대낙폭"].concat(ys.map(function(q){return q.slice(2)+"년"})).forEach(function(h){hr.appendChild(el("th",null,h))});tb.appendChild(hr);
  T.lines.forEach(function(Ln,i){var tr=el("tr"),yy=Ln.y||{};var td=el("td");var sw=el("span");sw.style.cssText="display:inline-block;width:12px;height:0;border-top:3px "+(Ln.b?"dotted ":"solid ")+colr(Ln,i)+";margin-right:6px;vertical-align:middle";td.appendChild(sw);var nm=Ln.name.match(/^(.*?)\s*(?:\((.*)\))?$/);td.appendChild(document.createTextNode(nm[1]));if(nm[2])td.appendChild(el("div","small",nm[2]));tr.appendChild(td);
    [[Ln.cagr,0],[Ln.mdd,0]].concat(ys.map(function(q){return [yy[q],1]})).forEach(function(v,j){tr.appendChild(el("td",j===1?"":cls(v[0]),pc(v[0],!!v[1])))});tb.appendChild(tr)});
  var w=el("div","table-frame");w.tabIndex=0;w.style.borderTop="0";w.appendChild(tb);body.appendChild(w);
  body.appendChild(el("div","small",T.cond+" "+J.start.replace("-",".")+"~"+J.asof.slice(0,7).replace("-",".")+" · 상장폐지 포함 · 재무는 공시 다음 날부터 · 다음 날 시가 체결 · 수수료+세금+슬리피지 "+J.slip.toFixed(1)+"% 반영. 과거 성과이며 보장 아님."));
  box.appendChild(body);return box;
}
function loadF(){
  if(FJ||floading||ferr)return;floading=true;
  fetch("tabperf_f.json",{cache:"no-cache"}).then(function(r){if(!r.ok)throw new Error(r.status);return r.json()}).then(function(j){FJ=j;X().render()}).catch(function(){ferr=true;X().render()});
}
function mount(L,k){
  if(J){var c=card(k);if(c)L.appendChild(c);return}
  if(err||loading)return;loading=true;
  fetch("tabperf.json",{cache:"no-cache"}).then(function(r){if(!r.ok)throw new Error(r.status);return r.json()}).then(function(j){J=j;X().render()}).catch(function(){err=true});
}
window.TP={mount:mount};
})();
