/* 낮밤 모의투자 탭. 데이터 = daynight.json (backtest/daynight.py, 평일 장 마감 뒤 갱신) */
(function(){
"use strict";
var J=null,loading=false,err=false,all=false;
function pc(v,d){return v==null?"–":(v>0?"+":"")+(v*100).toFixed(d==null?1:d)+"%"}
function draw(L){
  var Q=window.HQ,el=Q.el,cls=Q.cls,K=J.capital;
  function won(v){return Math.round(v*K/1e4).toLocaleString("ko-KR")+"만원"}
  function dd(s){return +s.slice(5,7)+"/"+ +s.slice(8)+"("+"일월화수목금토"[new Date(s+"T00:00:00Z").getUTCDay()]+")"}
  function td(a,b,c,c2){var x=el("td");x.appendChild(el("div",c||"",a));if(b)x.appendChild(el("div","small "+(c2||""),b));return x}
  function table(h){var t=el("table","scrollt"),r=el("tr");h.forEach(function(x){r.appendChild(el("th",null,x))});t.appendChild(r);return t}
  function wrap(t){var f=el("div","table-frame");f.tabIndex=0;f.appendChild(t);return f}
  function bt(z){return z?td("연 "+z.cagr.toFixed(1)+"%","낙폭 "+z.mdd.toFixed(0)+"%"):td("–")}
  var both=J.acc[0],G=both.log,on=!!J.start;
  L.appendChild(el("div","sec",J.name+" 낮밤 모의투자"));
  var d=el("p","desc");d.innerHTML="<b>실제 주문은 없습니다.</b> 계좌마다 "+won(1)+"으로 "+(on?dd(J.start)+"에 시작했습니다.":"새해 첫 거래일 시가부터 시작합니다.")+"<br><b>낮</b>: 간밤 S&amp;P500이 0.5% 넘게 내렸으면 시가에 사서 종가에 팝니다.<br><b>밤</b>: 금요일만 빼고 종가에 사서 다음 거래일 시가에 팝니다.";L.appendChild(d);
  var t=table(["계좌","평가액","지금","최대낙폭","백테스트"]);
  J.acc.forEach(function(a){var r=el("tr");
    r.appendChild(td(a.name,a.sub));r.appendChild(td(won(a.v),pc(a.v-1),"",cls(a.v-1)));
    r.appendChild(on?(a.held?td("보유 중","다음 시가까지"):td("현금","신호 대기")):td("시작 전"));
    r.appendChild(td(pc(a.mdd)));r.appendChild(bt(a.bt));t.appendChild(r)});
  var h=el("tr");h.appendChild(td("그냥 보유","비교용"));h.appendChild(td(won(J.hold.v),pc(J.hold.v-1),"",cls(J.hold.v-1)));h.appendChild(td(on?"보유 중":"시작 전"));h.appendChild(td("–"));h.appendChild(bt(J.hold.bt));t.appendChild(h);
  L.appendChild(wrap(t));
  var w=both.wins,x=[];if(w.night[1])x.push("밤 "+w.night[1]+"번 중 "+w.night[0]+"번 이익");if(w.day[1])x.push("낮 "+w.day[1]+"번 중 "+w.day[0]+"번 이익");
  if(x.length)L.appendChild(el("div","small",x.join(" · ")));
  if(G.length){
    L.appendChild(el("div","sec","날짜별 매매"));
    var t2=table(["날짜","미국","밤","낮","낮+밤 평가액"]),R=G.slice().reverse();
    R.slice(0,all?60:15).forEach(function(z){var r=el("tr");r.appendChild(td(dd(z.d)));r.appendChild(td(pc(z.us),"",cls(z.us)));
      r.appendChild(td(z.night==null?"현금":pc(z.night),"",cls(z.night)));r.appendChild(td(z.day==null?"쉼":pc(z.day),"",cls(z.day)));
      r.appendChild(td(won(z.v),pc(z.r),"",cls(z.r)));t2.appendChild(r)});
    L.appendChild(wrap(t2));
    if(!all&&R.length>15){var m=el("button","more","더 보기");m.onclick=function(){all=true;Q.render()};L.appendChild(m)}
  }
  L.appendChild(el("p","desc","백테스트는 "+J.bt_from.replace("-","년 ").replace(/ 0?/," ")+"월부터 "+dd(J.last.d)+"까지의 연수익과 최대낙폭입니다. 과거에 잘 맞은 조합을 골라낸 것이라 앞으로는 이보다 낮게 봐야 합니다. 시가·종가 단일가에 그대로 체결됐다고 보고, 사고팔 때마다 수수료 0.015%와 1틱(5원)을 뺐습니다. 실제로 한쪽에 0.05%씩 더 밀리면 낮+밤 백테스트는 연 40%에서 18%로 떨어집니다."));
  L.appendChild(el("div","small","갱신 "+J.generated));
}
function render(L){
  var Q=window.HQ;
  if(J)return draw(L);
  if(err)return L.appendChild(Q.el("div","empty","모의투자 데이터를 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요."));
  L.appendChild(Q.el("div","empty","불러오는 중…"));
  if(loading)return;loading=true;
  fetch("daynight.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(j){J=j}).catch(function(){err=true}).then(function(){loading=false;Q.render()});
}
window.DN={render:render};
})();
