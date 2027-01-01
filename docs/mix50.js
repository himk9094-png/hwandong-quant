/* 50:50 모의투자 탭(강화 슈퍼퀄리티 + 이더 UT 롱만). 데이터 = mix50.json (backtest/mix50.py, 거래일 다음 날 아침 갱신) */
(function(){
"use strict";
var J=null,loading=false,err=false,all=false;
var ROWS=[["mix","50:50","매달 반반으로 맞춤"],["stock","주식만","강화 슈퍼퀄리티"],["coin","이더만","UT 롱만"],["k200","KODEX200","그냥 보유"]];
function pc(v,d){return v==null?"–":(v>0?"+":"")+(v*100).toFixed(d==null?1:d)+"%"}
function draw(L){
  var Q=window.HQ,el=Q.el,cls=Q.cls,K=J.capital,on=!!J.start;
  function won(v){return Math.round(v*K/1e4).toLocaleString("ko-KR")+"만원"}
  function usd(v){return "$"+Math.round(v).toLocaleString("en-US")}
  function dd(s){return +s.slice(5,7)+"/"+ +s.slice(8,10)+"("+"일월화수목금토"[new Date(s.slice(0,10)+"T00:00:00Z").getUTCDay()]+")"}
  function td(a,b,c,c2){var x=el("td");x.appendChild(el("div",c||"",a));if(b)x.appendChild(el("div","small "+(c2||""),b));return x}
  function table(h,k){var t=el("table",k||""),r=el("tr");h.forEach(function(x){r.appendChild(el("th",null,x))});t.appendChild(r);return t}
  function add(t){var f=el("div","table-frame");f.tabIndex=0;f.appendChild(t);L.appendChild(f)}
  function row(t,c){var r=el("tr");c.forEach(function(x){r.appendChild(x)});t.appendChild(r)}
  L.appendChild(el("div","sec","50:50 모의투자"));
  var d=el("p","desc");d.innerHTML="<b>실제 주문은 없습니다.</b> "+won(1)+"으로 "+dd(J.from)+(on?"에 시작했습니다.":" 시가부터 시작합니다.");L.appendChild(d);d=el("p","desc");d.innerHTML=
    "<b>주식 절반</b>: 슈퍼퀄리티 상위 60종목 중 52주 고점에서 가장 많이 떨어진 20종목. 매달 첫 거래일 교체, +20% 익절, 5~10월은 현금."+
    "<br><b>이더 절반</b>: 2시간봉 UT 신호(키값 11)로 사고팝니다. 25%씩 나눠 사고 숏은 없습니다."+
    "<br>매달 첫 거래일에 다시 반반으로 맞춥니다.";L.appendChild(d);
  var t=table(["계좌","평가액","최대낙폭","백테스트"],"scrollt");
  ROWS.forEach(function(x){var b=J.bt[x[0]],v=J.v[x[0]];row(t,[td(x[1],x[2]),td(won(v),pc(v-1),"",cls(v-1)),td(on?pc(J.mdd[x[0]]):"–"),td("연 "+b.cagr.toFixed(1)+"%","낙폭 "+b.mdd.toFixed(0)+"%")])});
  add(t);
  var c=J.coin,sig=c.pos===1?"매수 신호 (아래로 "+usd(c.stop)+" 깨지면 매도)":"매도 신호 (위로 "+usd(c.stop)+" 넘으면 매수)";
  if(on)L.appendChild(el("div","small","지금 주식 "+won(J.pot[0])+" · 이더 "+won(J.pot[1])));
  L.appendChild(el("div","small","이더 "+usd(c.px)+" · "+sig+(c.d?" · "+c.n*25+"% 매수, 평균 "+usd(c.avg):"")));
  if(on){
    L.appendChild(el("div","sec","보유 종목 "+J.hold.length+"개"));
    if(J.hold.length){t=table(["종목","산 가격 대비"]);J.hold.forEach(function(h){row(t,[td(h.n),td(pc(h.g),"",cls(h.g))])});add(t);L.appendChild(el("div","small","주식 몫 중 현금 "+Math.round(J.cash*100)+"%"))}
    else L.appendChild(el("p","desc","주식은 모두 현금입니다."));
  }
  var mo=+(on?J.last:J.from).slice(5,7),rest=on?mo>=4&&mo<=9:mo>=5&&mo<=10;
  if(!rest&&J.next.list.length){
    L.appendChild(el("div","sec",(on?"다음 교체":dd(J.from))+" 매수 후보 "+J.next.list.length+"종목"));
    t=table(["종목","52주 고점 대비"]);(on&&!all?J.next.list.slice(0,10):J.next.list).forEach(function(h){row(t,[td(h.n),td(pc(h.f,0))])});add(t);
    L.appendChild(el("div","small",dd(J.next.sig)+" 종가 기준입니다. 교체 전날까지 바뀔 수 있습니다."));
  }
  if(J.ev.length){
    L.appendChild(el("div","sec","매매 기록"));t=table(["날짜","매매","수익"]);var E=J.ev.slice().reverse();
    (all?E:E.slice(0,20)).forEach(function(e){
      var a=e.a==="buy"?[e.n,"매수"]:e.a==="sell"?[e.n,e.why+" 매도"]:["이더 "+usd(e.px),e.k==="open"||e.k==="add"?e.n+"차 매수":"전량 매도"];
      row(t,[td(dd(e.d)),td(a[0],a[1]),td(e.g==null?"–":pc(e.g),"",cls(e.g))])});add(t);
    if(!all&&E.length>20){var m=el("button","more","더 보기");m.onclick=function(){all=true;Q.render()};L.appendChild(m)}
  }
  L.appendChild(el("div","sec","백테스트 연도별 수익"));
  t=table(["해"].concat(ROWS.map(function(x){return x[1]})));
  Object.keys(J.bt.mix.y).sort().reverse().forEach(function(y){row(t,[td(y)].concat(ROWS.map(function(x){var v=J.bt[x[0]].y[y];return td((v>0?"+":"")+v+"%","",cls(v))})))});add(t);
  L.appendChild(el("p","desc","백테스트는 "+J.bt_from.replace("-","년 ").replace(/ 0?/," ")+"월부터 "+dd(J.last)+"까지입니다. 과거에 잘 맞은 조합을 골라낸 것이라 앞으로는 이보다 낮게 봐야 합니다. 특히 이더는 2020년과 2021년 두 해에 크게 벌었습니다."));
  L.appendChild(el("p","desc","비용은 주식 수수료 0.015%, 슬리피지 0.5%, 매도세와 이더 0.1%를 뺐습니다. 이더는 달러 시세라 환율과 김치 프리미엄은 빠져 있고, 한국 거래일 오후 3시 가격으로 평가합니다."));
  L.appendChild(el("div","small","주식 "+dd(J.last)+" 종가까지 · 갱신 "+J.generated));
}
function render(L){
  var Q=window.HQ;
  if(J)return draw(L);
  if(err)return Q.retry(L,"모의투자 결과를 불러오지 못했습니다.",function(){err=false});
  L.appendChild(Q.el("div","empty","불러오는 중…"));
  if(loading)return;loading=true;
  fetch("mix50.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(j){J=j}).catch(function(){err=true}).then(function(){loading=false;Q.render()});
}
window.MX={render:render};
})();
