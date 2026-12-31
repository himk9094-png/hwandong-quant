/* 홈 '시세판': 돌고 있는 모의투자를 한 판에 모아 수익률 순으로 보여준다. 가운데 선에서 오른쪽 = 이익, 왼쪽 = 손실.
   자료 = mix50.json · daynight.json · coin.json(코인 모의투자) · paper.json(슈퍼퀄리티 20) */
(function(){
"use strict";
var A=null,loading=false,at=0;
var SRC=["mix50.json","daynight.json","coin.json","paper.json"];
var X=function(){return window.HQ};
function pc(v,d){return (v>0?"+":"")+(v*100).toFixed(d==null?1:d)+"%"}
function md(s){return +s.slice(5,7)+"/"+ +s.slice(8,10)}
function kst(ms){return new Date(ms+9*36e5).toISOString()}
function accounts(){
  var M=A[0],D=A[1],C=A[2],P=A[3],L=[];
  if(M)L.push({n:"50:50",s:"주식과 이더 반반",from:M.start,go:M.from,r:M.v.mix-1,bt:M.bt.mix,k:"mx"});
  if(D)D.acc.forEach(function(a){L.push({n:"반도체 "+a.name,s:a.id==="both"?"낮과 밤 모두 매매":"낮에만 매매",from:D.start,go:M&&M.from,r:a.v-1,bt:a.bt,k:"dn"})});
  if(C&&C.paper)C.paper.acc.forEach(function(a){L.push({n:a.name,s:a.sub.replace("·",", "),from:kst(a.start).slice(0,10),r:a.v-1,bt:a.bt,k:"coin"})});
  if(P&&P.hist.length)L.push({n:"슈퍼퀄리티 20",s:"분기 교체, +20% 익절",from:P.start,r:P.hist[P.hist.length-1][1]/P.capital-1,bt:null,k:"small"});
  return L.sort(function(a,b){return (b.from?1:0)-(a.from?1:0)||b.r-a.r});
}
function firstDay(y,m){var d=new Date(Date.UTC(y,m,1));while(d.getUTCDay()%6===0||(d.getUTCMonth()===0&&d.getUTCDate()===1))d.setUTCDate(d.getUTCDate()+1);return d}
function next(ok){              // 오늘 장이 끝나기 전이면 오늘도 포함, 다음 '달의 첫 평일'
  var now=new Date(Date.now()+9*36e5),t=now.toISOString().slice(0,10),y=now.getUTCFullYear(),m=now.getUTCMonth();
  for(var i=0;i<13;i++){var d=firstDay(y,m+i);if(ok(d.getUTCMonth()+1)&&(d.toISOString().slice(0,10)>t||(d.toISOString().slice(0,10)===t&&now.getUTCHours()<16)))return d}
}
function label(d){var s=d.toISOString();return md(s)+"("+"일월화수목금토"[d.getUTCDay()]+")"}
function plan(L){
  var el=X().el,ul=el("ul","plan"),add=function(d,t,s){var li=el("li"),w=el("div");li.appendChild(el("b",null,label(d)));w.appendChild(el("div",null,t));if(s)w.appendChild(el("div","small",s));li.appendChild(w);ul.appendChild(li);return d};
  var a=[[next(function(){return true}),"매달 교체","초소형 10종목(토스 봇), 50:50 모의투자"],[next(function(m){return m===4||m===6||m===9||m===12}),"분기 교체","팩터 전략의 분기 목록"]];
  var now=new Date(Date.now()+9*36e5).getUTCMonth()+1,on=now>=11||now<=4;
  a.push([next(function(m){return m===(on?5:11)}),on?"주식 쉬는 철 시작":"주식 사는 철 시작",on?"11~4월 전략은 이날 팔고 10월까지 현금":"11~4월 전략은 이날부터 매수"]);
  a.sort(function(x,y){return x[0]-y[0]}).forEach(function(x){add.apply(null,x)});
  L.appendChild(el("div","sec","다음 일정"));L.appendChild(ul);
  L.appendChild(el("p","small","공휴일이면 다음 거래일입니다."));
}
function mine(L){
  var Q=X(),el=Q.el;if(!window.HD)return;
  var S=window.HD.sum(),T=S.T;if(!S.rows.length)return;
  L.appendChild(el("div","sec","보유 종목"));
  if(T.val){var c=el("div","hsum");c.appendChild(el("div","big",Q.num(Math.round(T.val))+"원"));var pv=T.val-T.day;
    c.appendChild(el("div","hpl "+Q.cls(T.day),"전일 대비 "+(T.day>0?"+":"")+Q.num(Math.round(T.day))+"원 ("+Q.F.sp(pv?T.day/pv*100:0)+")"));L.appendChild(c)}
  var R=S.rows.filter(function(o){return o.r&&o.r.chg!=null}).sort(function(a,b){return Math.abs(b.r.chg)-Math.abs(a.r.chg)}).slice(0,3),w=el("div","board");
  R.forEach(function(o){var b=el("button","move");b.type="button";b.style.display="flex";b.appendChild(el("span",null,o.name));b.appendChild(el("b",Q.cls(o.r.chg),Q.F.sp(o.r.chg)));b.onclick=function(){Q.openSheet(o.r)};w.appendChild(b)});
  L.appendChild(w);
  var m=el("button","more","보유 "+S.rows.length+"종목 모두 보기");m.type="button";m.onclick=function(){Q.goTab("hold")};L.appendChild(m);
}
function state(L){              // 자동 갱신이 멈췄는지
  var Q=X(),el=Q.el,bad=[],M=Q.meta()||{},c=A[2];
  if(M.asof&&Q.missed(M.asof)>3)bad.push("주식 시세 "+md(M.asof));
  if(A[0]&&Q.missed(A[0].last)>3)bad.push("50:50 "+md(A[0].last));
  if(A[1]&&Q.missed(A[1].last.d)>3)bad.push("낮밤 "+md(A[1].last.d));
  if(c&&Date.now()-Date.parse(c.generated.replace(" ","T")+":00+09:00")>8*36e5)bad.push("코인 "+c.generated.slice(5));
  SRC.forEach(function(f,i){if(!A[i])bad.push(["50:50","낮밤","코인","슈퍼퀄리티 20"][i]+" 자료를 못 받음")});
  L.appendChild(el("div","sec","자동 갱신"));
  if(bad.length)L.appendChild(el("div","banner","멈춘 것 같습니다: "+bad.join(", ")));
  else L.appendChild(el("p","desc","모두 정상입니다. 주식은 "+md(M.asof||A[0].last)+" 종가, 코인은 "+c.generated.slice(11)+" 기준입니다."));
}
function draw(L){
  var Q=X(),el=Q.el,cls=Q.cls,Z=accounts(),mx=Math.max.apply(null,Z.map(function(z){return Math.abs(z.r)}).concat([.02]));
  L.appendChild(el("div","sec","모의투자 시세판"));
  var B=el("div","board");
  Z.forEach(function(z){
    var b=el("button"),n=el("span"),ax=el("span","axis"),v=el("span","v");b.type="button";
    n.appendChild(el("span","nm",z.n));n.appendChild(el("span","sub",z.from?md(z.from)+"부터, "+z.s:z.s));
    if(z.from&&z.r){var i=el("i",cls(z.r));i.style.width="max(2px,"+(Math.abs(z.r)/mx*48).toFixed(1)+"%)";ax.appendChild(i)}
    if(z.from)v.appendChild(el("span",cls(z.r),pc(z.r)));else{var w=el("span",null,z.go?md(z.go):"대기");v.appendChild(w)}
    v.appendChild(el("span","small",z.from?(z.bt?"과거 연 "+z.bt.cagr.toFixed(0)+"%":"60만원 시작"):"시작"));
    b.appendChild(n);b.appendChild(ax);b.appendChild(v);b.onclick=function(){Q.goTab(z.k)};B.appendChild(b)});
  L.appendChild(B);
  L.appendChild(el("p","small","모두 가상 돈입니다. 막대는 시작한 뒤 수익률이고, '과거 연'은 백테스트 연수익입니다."));
  mine(L);plan(L);state(L);
}
function render(L){
  var Q=X();
  if(A&&Date.now()-at<6e5)return draw(L);
  if(A)draw(L);else L.appendChild(Q.el("div","empty","불러오는 중…"));
  if(loading)return;loading=true;
  Promise.all(SRC.map(function(f){return fetch(f+"?t="+Math.floor(Date.now()/3e5)).then(function(r){return r.ok?r.json():null}).catch(function(){return null})})).then(function(z){
    loading=false;at=Date.now();
    if(z.every(function(x){return !x})){if(!A){L.innerHTML="";Q.retry(L,"모의투자 결과를 불러오지 못했습니다.",function(){})}return}
    A=z;if(L.isConnected&&!location.hash)Q.render();
  });
}
window.HM={render:render};
})();
