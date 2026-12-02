/* 종목·비용이 동일한 두 계좌를 비교한다. 자료는 시가총액 구간별로 필요할 때 불러온다. */
(function(){
"use strict";
var X=window.HQ, el=X.el, cache={}, errors={}, loading={};
function pct(v){return (v>0?"+":"")+v.toFixed(1)+"%"}
function points(v){return (v>0?"+":"")+v.toFixed(1)+"%p"}
function path(st,k){return [st.f,st.n,st.r,st.red,st.tp,k].join("/")}
function curve(returns){
  var values=[1];returns.forEach(function(r){values.push(values[values.length-1]*(1+r/100))});return values;
}
function render(L,st,ord,name,table,chart,select){
  var b=st.b,j=cache[b];
  if(!j){
    if(errors[b]){
      L.appendChild(el("p","desc","계절성 데이터를 불러오지 못했습니다."));
      var retry=el("button","tgl","다시 불러오기");retry.type="button";retry.onclick=function(){delete errors[b];X.render()};L.appendChild(retry);return;
    }
    L.appendChild(el("p","desc","계절성 데이터 불러오는 중…"));
    if(!loading[b]){
      loading[b]=true;
      fetch("seasonality/"+b+".json",{cache:"no-cache"}).then(function(r){if(!r.ok)throw Error(r.status);return r.json()})
        .then(function(data){cache[b]=data}).catch(function(){errors[b]=true}).finally(function(){delete loading[b];X.render()});
    }
    return;
  }
  var s=st.s, pair=j.rows[path(st,s)];
  if(!pair){s=3;pair=j.rows[path(st,s)]}
  if(!pair){L.appendChild(el("p","desc","선택한 조합의 비교 결과가 없습니다."));return}
  var n=j.years.length, a=pair.all,w=pair.winter;
  L.appendChild(el("p","desc",j.start+" ~ "+j.end+" · 완료된 "+n+"시즌 · 같은 원금, 종목 선정, 익절·공시 설정과 거래비용 · 편도 슬리피지 0.5%."));
  L.appendChild(el("div","sec",name(s)));
  var metrics=el("div","pfbar");
  [["연복리 차이",points(w.cagr-a.cagr)],["최대낙폭 차이",points(w.dd-a.dd)],["시즌 우위",pair.wins+" / "+n+"회"]].forEach(function(kv){
    var m=el("span","met",kv[0]+" ");m.appendChild(el("b",null,kv[1]));metrics.appendChild(m);
  });L.appendChild(metrics);
  L.appendChild(el("div","small","차이 = 11월~4월 − 연중. 최대낙폭 차이가 양수이면 계절 전략의 낙폭이 더 작습니다."));
  L.appendChild(el("div","sec","전략별 비교"));
  L.appendChild(table(["전략","11~4월 연복리","연중 연복리","차이","11~4월 최대낙폭","연중 최대낙폭"],ord.map(function(k){
    var p=j.rows[path(st,k)];if(!p)return null;
    var delta=p.winter.cagr-p.all.cagr;
    return {key:k,on:k===s,cells:[name(k),pct(p.winter.cagr),pct(p.all.cagr),points(delta),pct(p.winter.dd),pct(p.all.dd)],cls:{3:X.cls(delta)}};
  }).filter(Boolean),select));
  var labels=[j.start.slice(0,7)].concat(j.years.map(function(y){return (y+1)+"-10"}));
  L.appendChild(el("div","sec","시즌 말 자산 곡선"));
  L.appendChild(chart([{name:"11월~4월",c:curve(w.returns),cagr:w.cagr,col:"#f4c04e",w:2.5},
    {name:"연중",c:curve(a.returns),cagr:a.cagr,col:"#75a8ff"}],labels));
  L.appendChild(el("div","sec","11월부터 다음 해 10월까지의 수익률"));
  L.appendChild(table(["시즌","11~4월 투자","연중 투자","차이"],j.years.map(function(y,i){
    var delta=w.returns[i]-a.returns[i];return {cells:[y+".11 ~ "+(y+1)+".10",pct(w.returns[i]),pct(a.returns[i]),points(delta)],cls:{3:X.cls(delta)}};
  }).reverse()));
  var p=pair.p;
  L.appendChild(el("div","sec","시즌별 차이가 일관됐나"));
  L.appendChild(el("p","desc","계절 전략 우위 "+pair.wins+"회 · 연중 우위 "+(n-pair.wins-pair.ties)+"회 · 동률 "+pair.ties+"회. "+
    (p===null?"모든 시즌이 동률입니다.":"양측 부호검정 p="+p.toFixed(3)+". "+(p<.05?"5% 기준에서 두 전략의 승수에 차이가 나타났습니다.":"5% 기준에서 한쪽이 일관되게 앞섰다고 판단하기 어렵습니다."))));
  L.appendChild(el("div","small","부호검정은 동률을 제외하고 독립된 시즌에서 양쪽이 이길 확률이 같다고 가정합니다. 수익 차이의 크기와 여러 전략을 동시에 살펴본 데 따른 보정은 반영하지 않습니다. 최대낙폭은 일별 평가액으로 계산합니다."));
}
window.FactorSeason={render:render};
})();
