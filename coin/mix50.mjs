// 50:50 모의투자의 코인 쪽: 이더 UT 롱만(현물, 2시간봉·키값 11, 25%씩 4번) 자산곡선을 파일로 내보낸다. 매매 규칙은 paper.mjs 그대로.
//   node coin/mix50.mjs <백테스트 시작> <모의투자 시작> <저장할 파일>     (시작 = ISO 시각)
import fs from "node:fs";
import { run, utOf, RULE } from "./paper.mjs";

export const A = { kind: "ut", key: 11, longOnly: true, lev: 1 };
export const R = { ...RULE, cost: 0.001, fund: 0 };        // 현물이라 펀딩비 없음, 사고팔 때 0.1%
const URL_ = "https://data-api.binance.vision/api/v3/klines?symbol=ETHUSDT&interval=2h&limit=1000&startTime=";

async function page(t) {
  for (let n = 1; ; n++) {
    try {
      const r = await fetch(URL_ + t, { signal: AbortSignal.timeout(40000) });
      if (!r.ok) throw new Error(r.status);
      return await r.json();
    } catch (e) {
      if (n >= 4) throw new Error("바이낸스 2시간봉 실패: " + e.message);
      await new Promise(s => setTimeout(s, 2000 * n));
    }
  }
}

export function build(k, bt, live) {
  const ut = utOf(k, A.key, R), i = k.length - 1, slim = r => ({ eq: r.eq, ev: r.ev });
  const b = run(k, A, bt, R, ut), l = run(k, A, live, R, ut);
  return { bt: slim(b), live: slim(l), now: { T: k[i].T, px: k[i].c, pos: ut.pos[i], stop: ut.stop[i], n: l.n, d: l.d, avg: l.avg } };
}

if (process.argv[1]?.endsWith("mix50.mjs")) {
  const [bt, live] = process.argv.slice(2, 4).map(Date.parse), k = [];
  for (let t = Date.UTC(2017, 7, 17); ;) {
    const a = await page(t);
    for (const x of a) if (x[6] < Date.now()) k.push({ t: x[0], T: x[6], o: +x[1], h: +x[2], l: +x[3], c: +x[4] });
    if (a.length < 1000) break;
    t = a[a.length - 1][6] + 1;
  }
  if (k.length < 40000 || Date.now() - k[k.length - 1].T > 6 * 3600e3) throw new Error(`이더 2시간봉이 부족하거나 늦음: ${k.length}개`);
  fs.writeFileSync(process.argv[4], JSON.stringify(build(k, bt, live)));
  console.log("이더 2시간봉", k.length, "마지막", new Date(k[k.length - 1].T).toISOString());
}
