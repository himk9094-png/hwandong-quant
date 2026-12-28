import test from "node:test";
import assert from "node:assert/strict";
import { run, lines, build, utOf, RULE } from "./paper.mjs";
const H = 2 * 3600e3, T0 = Date.UTC(2026, 0, 1), cis = { kind: "cis", lev: 1 };
const bars = cs => cs.map((c, i) => { const o = i ? cs[i - 1] : c; return { t: T0 + i * H, T: T0 + (i + 1) * H - 1, o, h: Math.max(o, c), l: Math.min(o, c), c }; });
const flat = Array(130).fill(100), from = T0 + 130 * H;

test("cis: 신고가에 25% 롱, 3%마다 추가, 최대 4번", () => {
  const r = run(bars([...flat, 101, 102, 104.1, 107.3, 110.6, 120]), cis, from);
  assert.deepEqual(r.ev.map(e => [e.a, e.n]), [["open", 1], ["add", 2], ["add", 3], ["add", 4]]);
});
test("cis: 신저가에 숏, 평균단가 5% 불리하면 손절하고 신고가면 바로 롱", () => {
  const r = run(bars([...flat, 99, 104]), cis, from);
  assert.deepEqual(r.ev.map(e => [e.a, e.d]), [["open", -1], ["close", -1], ["open", 1]]);
  assert.ok(Math.abs(r.ev[1].r - (-(104 / 99 - 1) * RULE.unit - RULE.unit * RULE.cost * (1 + 104 / 99))) < 1e-9);
});
const wave = bars(Array.from({ length: 400 }, (_, i) => 100 + 30 * Math.sin(i / 25)));
test("ut: 롱만은 신호대로 롱·현금, 롱숏은 바로 뒤집고 쉬지 않음", () => {
  const p = utOf(wave, 5).pos, f = T0 + 100 * H;
  const a = run(wave, { kind: "ut", key: 5, lev: 1, longOnly: true }, f), b = run(wave, { kind: "ut", key: 5, lev: 1 }, f);
  assert.ok(a.ev.every(e => e.d === 1) && b.ev.some(e => e.d === -1));
  assert.equal(a.d, p[399] === 1 ? 1 : 0);
  assert.equal(b.d, p[399]);
  const cl = b.ev.filter(e => e.a === "close");
  assert.ok(cl.length > 2 && cl.every(c => b.ev.some(e => e.a === "open" && e.T === c.T && e.d === -c.d)));
});
test("시작 전 봉은 매매 안 함, 처음 보는 묶음과 이미 본 봉은 알림 없음", () => {
  const A = [{ id: "x", sym: "ETH", tf: "2h", name: "x", sub: "", kind: "cis", lev: 1, start: new Date(T0 + 133 * H).toISOString(), bt: "2026-01-01T00:00:00Z" }];
  const P = build(A, { "ETH-2h": bars([...flat, 101, 100, 100, 105]) }), last = P.last["ETH-2h"];
  assert.equal(P.acc[0].ev.length, 1);
  assert.equal(lines(P, { "ETH-2h": last }).length, 0);
  assert.equal(lines(P, { "ETH-2h": last - H }).length, 1);
  assert.equal(lines(P, {}).length, 0);
});
