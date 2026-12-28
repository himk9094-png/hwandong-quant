import test from "node:test";
import assert from "node:assert/strict";
import { run, lines, build, PLANS, RULE } from "./ethls.mjs";
const H4 = 4 * 3600e3, T0 = Date.UTC(2026, 0, 1);
const bars = cs => cs.map((c, i) => { const o = i ? cs[i - 1] : c; return { t: T0 + i * H4, T: T0 + (i + 1) * H4 - 1, o, h: Math.max(o, c), l: Math.min(o, c), c }; });
const flat = Array(130).fill(100), from = T0 + 130 * H4, [up, down] = PLANS;

test("신고가에 25% 롱, 3%마다 추가, 최대 4번", () => {
  const r = run(bars([...flat, 101, 102, 104.1, 107.3, 110.6, 120]), up, 1, from);
  assert.deepEqual(r.ev.map(e => [e.a, e.n]), [["open", 1], ["add", 2], ["add", 3], ["add", 4]]);
  assert.equal(r.d, 1);
  assert.ok(r.v > 1);
});
test("신저가에 숏, 평균단가 5% 불리하면 손절", () => {
  const r = run(bars([...flat, 99, 104]), up, 1, from);
  assert.deepEqual(r.ev.map(e => [e.a, e.d]).slice(0, 2), [["open", -1], ["close", -1]]);
  const loss = -(104 / 99 - 1) * RULE.unit - RULE.unit * RULE.cost * (1 + 104 / 99);
  assert.ok(Math.abs(r.ev[1].r - loss) < 1e-9);
  assert.equal(r.ev[2].a, "open");                       // 같은 봉에서 신고가 → 바로 롱
});
test("물타기는 1% 불리해질 때마다, 2배는 손익도 2배", () => {
  const k = bars([...flat.map((x, i) => (i % 5 ? x : 90)), 102, 100.9, 99.8, 98.7, 93]);
  const a = run(k, down, 1, from), b = run(k, down, 2, from);
  assert.deepEqual(a.ev.map(e => e.a), ["open", "add", "add", "add", "close"]);
  assert.ok(Math.abs(b.ev[4].r / a.ev[4].r - 2) < 0.01);
});
test("시작 전 돌파는 무시, 새 매매만 알림", () => {
  const k = bars([...flat, 101, 100, 100, 105]), els = build(k, T0 + 133 * H4, T0);
  assert.equal(els.acc[0].ev.length, 1);
  assert.equal(lines(els, els.last).length, 0);
  assert.equal(lines(els, els.last - H4).length, 2);
});
