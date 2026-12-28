// 코인 모의투자(실제 주문 없음). 상태를 따로 저장하지 않고 시작 시각부터 봉을 다시 계산한다 → 같은 봉이면 항상 같은 결과.
//  공통: 첫 투입은 자산×배수의 25%, 마지막 매수가보다 3% 유리해질 때마다 25%씩 추가(불타기), 최대 4번(100%)
//  cis : 4시간봉 종가가 직전 20일(120봉) 고가 위면 롱, 저가 아래면 숏. 10일(60봉) 반대쪽 끝을 넘거나 평균단가보다 5% 불리하면 전량 청산
//  ut  : 2시간봉 UT Bot 매수면 롱, 매도로 바뀌면 전량 청산(long:false면 바로 숏)
//  가격은 바이낸스 현물 종가(선물 시세는 GitHub 서버에서 막힘), 비용 편도 0.07%, 롱만 펀딩비 8시간 0.01% 부담(숏이 받는 건 0으로 둠)
import { createRequire } from "node:module";
const CE = createRequire(import.meta.url)("../docs/coin-engine.js");
export const RULE = { hi: 120, lo: 60, unit: 0.25, max: 4, gap: 0.03, stop: 0.05, cost: 0.0007, fund: 0.0001, mm: 0.01, atr: 20 };
export const NAME = { ETH: "이더", SOL: "솔라나" };

const ext = (k, i, n, key, f) => { let v = k[i - 1][key]; for (let j = Math.max(0, i - n); j < i; j++) v = f(v, k[j][key]); return v; };
export const utOf = (k, key, R = RULE) => CE.utbot(k.map(b => b.c), k.map(b => b.h), k.map(b => b.l), key, R.atr);

// 전략 = 봉 i 마감 때 할 일. out(i, 방향, 평균단가) → 청산 이유 또는 "", dir(i) → 새로 들어갈 방향(0이면 안 들어감)
function rules(k, a, R, ut) {
  if (a.kind === "ut") {
    const p = (ut || utOf(k, a.key, R)).pos, w = i => (p[i] === 1 ? 1 : p[i] === -1 && !a.longOnly ? -1 : 0);
    return { warm: R.atr, dir: w, out: (i, d) => (w(i) !== d ? `UT ${d > 0 ? "매도" : "매수"} 신호` : "") };
  }
  return {
    warm: R.hi,
    dir: i => (k[i].c > ext(k, i, R.hi, "h", Math.max) ? 1 : k[i].c < ext(k, i, R.hi, "l", Math.min) ? -1 : 0),
    out: (i, d, avg) => (d * (k[i].c / avg - 1) <= -R.stop ? "평균단가 -5% 손절" : (d > 0 ? k[i].c < ext(k, i, R.lo, "l", Math.min) : k[i].c > ext(k, i, R.lo, "h", Math.max)) ? "10일 반대쪽 돌파" : ""),
  };
}

// k: 완성된 봉 [{t,T,o,h,l,c}], from: 이 시각보다 뒤에 마감한 봉부터 매매
export function run(k, a, from, R = RULE, ut = null) {
  const S = rules(k, a, R, ut), lev = a.lev;
  let E = 1, d = 0, q = 0, avg = 0, last = 0, n = 0, E0 = 1, pk = 1, mdd = 0, wins = 0, closed = 0, liq = 0;
  const ev = [], eq = [];
  for (let i = S.warm; i < k.length; i++) {
    const b = k[i];
    if (b.T < from) continue;
    if (d) {
      const bad = d > 0 ? b.l : b.h;                                                   // 봉 안에서 가장 불리한 가격으로 강제청산 확인
      if (E + q * d * (bad - avg) <= q * bad * R.mm) {
        ev.push({ T: b.T, a: "liq", d, px: bad, n, r: -1, why: "강제청산" }); E = 0; d = 0; q = 0; liq = 1; closed++;
        eq.push([b.T, 0]); mdd = -1; break;
      }
      if (d > 0 && b.t % 28800e3 === 0) E -= R.fund * q * b.o;
      const why = S.out(i, d, avg);
      if (why) {
        E += q * d * (b.c - avg) - q * b.c * R.cost;
        const r = E / E0 - 1; closed++; if (r > 0) wins++;
        ev.push({ T: b.T, a: "close", d, px: b.c, n, r, why }); d = 0; q = 0;
      } else if (n < R.max && d * (b.c / last - 1) >= R.gap) {
        const z = E0 * lev * R.unit / b.c;
        E -= z * b.c * R.cost; avg = (avg * q + b.c * z) / (q + z); q += z; n++; last = b.c;
        ev.push({ T: b.T, a: "add", d, px: b.c, n, avg });
      }
    }
    if (!d) {
      const s = S.dir(i);
      if (s) { d = s; E0 = E; q = E0 * lev * R.unit / b.c; E -= q * b.c * R.cost; avg = last = b.c; n = 1; ev.push({ T: b.T, a: "open", d, px: b.c, n, avg }); }
    }
    const v = d ? E + q * d * (b.c - avg) : E;
    eq.push([b.T, v]); pk = Math.max(pk, v); mdd = Math.min(mdd, v / pk - 1);
  }
  return { eq, ev, v: eq.length ? eq[eq.length - 1][1] : 1, mdd, d, n, avg, last, wins, closed, liq };
}

// accs: 설정(coin/config.json paper), bars: {"ETH-4h":[…], "ETH-2h":[…]}
export function build(accs, bars, R = RULE) {
  const out = { last: {}, px: {}, acc: [] }, uts = {};
  for (const a of accs) {
    const g = `${a.sym}-${a.tf}`, k = bars[g], L = k[k.length - 1];
    out.last[g] = L.T + 1; out.px[g] = L.c;
    const ut = a.kind === "ut" ? (uts[g + a.key] ??= utOf(k, a.key, R)) : null, from = Date.parse(a.start), bf = Date.parse(a.bt);
    const r = run(k, a, from, R, ut), b = run(k, a, bf, R, ut), yrs = (b.eq[b.eq.length - 1][0] - b.eq[0][0]) / 31557600e3;
    const i = k.length;
    const lv = ut ? { stop: ut.stop[i - 1], sig: ut.pos[i - 1] }
      : { hi: ext(k, i, R.hi, "h", Math.max), lo: ext(k, i, R.hi, "l", Math.min), xhi: ext(k, i, R.lo, "h", Math.max), xlo: ext(k, i, R.lo, "l", Math.min) };
    out.acc.push({ id: a.id, g, name: a.name, sub: a.sub, kind: a.kind, longOnly: !!a.longOnly, lev: a.lev, start: from, lv,
      v: r.v, mdd: r.mdd, d: r.d, n: r.n, avg: r.avg, last: r.last, wins: r.wins, closed: r.closed, liq: r.liq, ev: r.ev.slice(-20),
      bt: { from: a.bt.slice(0, 7), cagr: (Math.pow(Math.max(b.v, 1e-9), 1 / yrs) - 1) * 100, mdd: b.mdd * 100, liq: b.liq } });
  }
  return out;
}

const D = d => (d > 0 ? "롱" : "숏"), pc = x => (x > 0 ? "+" : "") + (x * 100).toFixed(1) + "%";
const usd = v => "$" + (v >= 1000 ? Math.round(v).toLocaleString("en-US") : v.toFixed(v >= 100 ? 1 : 2));
export function lines(P, prev) {              // prev = {묶음: 지난번에 본 마지막 봉 마감 시각}. 그 뒤에 생긴 매매 → 알림 문장
  const L = [];
  for (const a of P.acc) {
    const after = prev?.[a.g]; if (after == null) continue;
    for (const e of a.ev) {
      if (!(e.T + 1 > after)) continue;
      if (e.a === "open") L.push(`${a.name}: ${D(e.d)} 1차 진입 25% · ${usd(e.px)}`);
      else if (e.a === "add") L.push(`${a.name}: ${D(e.d)} ${e.n}차 추가 (모두 ${e.n * 25}%) · ${usd(e.px)} · 평균 ${usd(e.avg)}`);
      else L.push(`${a.name}: ${D(e.d)} 전량 청산 ${pc(e.r)} · ${usd(e.px)} (${e.why})`);
    }
  }
  return L;
}
export const intro = P => P.acc.map(a => `${a.name} · ${a.sub}`);
