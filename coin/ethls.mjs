// 이더 롱·숏 모의투자(cis식 추세). 상태를 따로 저장하지 않고, 시작 시각부터 4시간봉을 다시 계산한다 → 같은 봉이면 항상 같은 결과.
//  진입: 종가가 직전 20일(120봉) 고가 위면 롱, 저가 아래면 숏. 첫 투입은 자산×배수의 25%
//  추가: 불타기 = 마지막 매수가보다 3% 유리해질 때마다 / 물타기 = 1% 불리해질 때마다. 한 번에 25%씩, 최대 4번(100%)
//  청산: 종가가 10일(60봉) 반대쪽 끝을 넘거나, 평균단가보다 5% 불리하면 전량. 그 봉에서 새 돌파가 있으면 바로 반대로 진입
//  가격은 바이낸스 현물 종가(선물 시세는 GitHub 서버에서 막힘), 비용 편도 0.07%, 롱만 펀딩비 8시간 0.01% 부담(숏이 받는 건 0으로 둠)
export const RULE = { hi: 120, lo: 60, unit: 0.25, max: 4, stop: 0.05, cost: 0.0007, fund: 0.0001, mm: 0.01 };
export const PLANS = [{ id: "up", name: "불타기", gap: 0.03, dir: 1 }, { id: "down", name: "물타기", gap: 0.01, dir: -1 }];
export const LEVS = [1, 2];

const ext = (k, i, n, key, f) => { let v = k[i - 1][key]; for (let j = Math.max(0, i - n); j < i; j++) v = f(v, k[j][key]); return v; };

// k: 완성된 4시간봉 [{t,T,o,h,l,c}], from: 이 시각보다 뒤에 마감한 봉부터 매매
export function run(k, plan, lev, from, R = RULE) {
  let E = 1, d = 0, q = 0, avg = 0, last = 0, n = 0, E0 = 1, pk = 1, mdd = 0, wins = 0, closed = 0, liq = 0, openT = 0;
  const ev = [], eq = [];
  for (let i = R.hi; i < k.length; i++) {
    const b = k[i];
    if (b.T < from) continue;
    if (d) {
      const bad = d > 0 ? b.l : b.h;                                                   // 봉 안에서 가장 불리한 가격으로 강제청산 확인
      if (E + q * d * (bad - avg) <= q * bad * R.mm) {
        ev.push({ T: b.T, a: "liq", d, px: bad, n, r: -1 }); E = 0; d = 0; q = 0; liq = 1; closed++;
        eq.push([b.T, 0]); mdd = -1; break;
      }
      if (d > 0 && new Date(b.t).getUTCHours() % 8 === 0) E -= R.fund * q * b.o;
      const out = d > 0 ? b.c < ext(k, i, R.lo, "l", Math.min) : b.c > ext(k, i, R.lo, "h", Math.max);
      const stop = d * (b.c / avg - 1) <= -R.stop;
      if (out || stop) {
        E += q * d * (b.c - avg) - q * b.c * R.cost;
        const r = E / E0 - 1; closed++; if (r > 0) wins++;
        ev.push({ T: b.T, a: "close", d, px: b.c, n, r, why: stop ? "평균단가 -5% 손절" : "10일 반대쪽 돌파", from: openT });
        d = 0; q = 0;
      } else if (n < R.max && d * plan.dir * (b.c / last - 1) >= plan.gap) {
        const z = E0 * lev * R.unit / b.c;
        E -= z * b.c * R.cost; avg = (avg * q + b.c * z) / (q + z); q += z; n++; last = b.c;
        ev.push({ T: b.T, a: "add", d, px: b.c, n, avg });
      }
    }
    if (!d) {
      const s = b.c > ext(k, i, R.hi, "h", Math.max) ? 1 : b.c < ext(k, i, R.hi, "l", Math.min) ? -1 : 0;
      if (s) { d = s; E0 = E; q = E0 * lev * R.unit / b.c; E -= q * b.c * R.cost; avg = last = b.c; n = 1; openT = b.T; ev.push({ T: b.T, a: "open", d, px: b.c, n, avg }); }
    }
    const v = d ? E + q * d * (b.c - avg) : E;
    eq.push([b.T, v]); pk = Math.max(pk, v); mdd = Math.min(mdd, v / pk - 1);
  }
  const v = eq.length ? eq[eq.length - 1][1] : 1;
  return { eq, ev, v, mdd, d, n, avg, last, wins, closed, liq, openT };
}

export function levels(k, R = RULE) {          // 다음 봉 마감 때 볼 가격
  const i = k.length;
  return { hi: ext(k, i, R.hi, "h", Math.max), lo: ext(k, i, R.hi, "l", Math.min), xhi: ext(k, i, R.lo, "h", Math.max), xlo: ext(k, i, R.lo, "l", Math.min) };
}
const yr = (e, a = e[0][0]) => (e[e.length - 1][0] - a) / 31557600e3;
export function build(k, startMs, btFrom) {
  const out = { start: startMs, last: k[k.length - 1].T + 1, px: k[k.length - 1].c, lv: levels(k), acc: [] };
  for (const p of PLANS) for (const lev of LEVS) {
    const r = run(k, p, lev, startMs), b = run(k, p, lev, btFrom);
    out.acc.push({ id: p.id, name: p.name, lev, v: r.v, mdd: r.mdd, d: r.d, n: r.n, avg: r.avg, last: r.last, gap: p.gap * p.dir, wins: r.wins, closed: r.closed, liq: r.liq, ev: r.ev.slice(-20),
      bt: { cagr: (Math.pow(Math.max(b.v, 1e-9), 1 / yr(b.eq)) - 1) * 100, mdd: b.mdd * 100, win: b.closed ? b.wins / b.closed * 100 : 0, n: b.closed, liq: b.liq } });
  }
  return out;
}
const S = d => (d > 0 ? "롱" : "숏"), pc = x => (x > 0 ? "+" : "") + (x * 100).toFixed(1) + "%", usd = v => "$" + Math.round(v).toLocaleString("en-US");
export function lines(els, after) {            // 지난 실행 뒤에 생긴 매매 → 알림 문장. 1배·2배는 매매가 같아서 한 줄로 묶는다
  const L = [];
  for (const p of PLANS) {
    const a = els.acc.filter(x => x.id === p.id), one = a[0];
    for (const e of one.ev) {
      if (!(e.T + 1 > after)) continue;
      if (e.a === "open") L.push(`${p.name}: ${S(e.d)} 1차 진입 25% · ${usd(e.px)}`);
      else if (e.a === "add") L.push(`${p.name}: ${S(e.d)} ${e.n}차 추가 (모두 ${e.n * 25}%) · ${usd(e.px)} · 평균 ${usd(e.avg)}`);
      else L.push(`${p.name}: ${S(e.d)} 전량 청산 · ${usd(e.px)} · ${a.map(x => { const y = x.ev.find(z => z.T === e.T && (z.a === "close" || z.a === "liq")); return y ? `${x.lev}배 ${pc(y.r)}` : ""; }).filter(Boolean).join(" / ")} (${e.why || "강제청산"})`);
    }
    for (const x of a.slice(1)) for (const e of x.ev) if (e.a === "liq" && e.T + 1 > after && !one.ev.some(z => z.a === "liq" && z.T === e.T)) L.push(`${p.name} ${x.lev}배: 강제청산 · ${usd(e.px)}`);
  }
  return L;
}
