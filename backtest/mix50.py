"""50:50 모의투자(실제 주문 없음): 강화 슈퍼퀄리티 절반 + 이더 UT 롱만 절반, 매달 첫 거래일에 반반으로 맞춘다.
상태를 쌓지 않고 시작일부터 다시 계산한다. 다만 매달 뽑은 종목은 docs/mix50.json 의 picks 에 고정한다(뒤늦게 들어온 재무 자료로 과거 종목이 바뀌지 않게).

주식(강화 슈퍼퀄리티): 소형주·🟡빼기·🔴빼기 슈퍼퀄리티 순위에서 회전율(20일 평균 거래대금÷시총) 3% 넘는 종목을 빼고 60위까지 남긴 뒤,
  52주 고점에서 가장 많이 떨어진 20종목. 매달 첫 거래일 시가 교체, 종가 +20%면 다음 시가 익절 → 현금, 5~10월은 전부 현금.
코인: coin/mix50.mjs (이더 2시간봉 UT 키값 11 롱만, 25%씩 4번, 현물 비용 0.1%). 한국 거래일마다 오후 3시 가격으로 평가. 달러 시세라 환율은 뺌.

store/ (data 브랜치)와 node가 있어야 한다.
  python -m backtest.mix50          # 계산 → docs/mix50.json + ntfy
  python -m backtest.mix50 --dry    # 저장·알림 없이 출력만
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from backtest import listing_risk
from backtest import smallcap as S
from backtest import smallcap_app as A

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "mix50.json"
SITE = "https://himk9094-png.github.io/hwandong-quant/#mix50"
START, BT = "20270101", "20180101"            # 모의투자 시작(그 뒤 첫 거래일) · 백테스트 시작(이더 자료가 있는 첫해)
CAPITAL, WEIGHT, MOVE = 10_000_000, 0.5, 0.001     # MOVE = 반반으로 맞출 때 옮기는 돈에 드는 비용
STRAT, TOP, POOL, N, TURN, TP = 6, 100, 60, 20, 0.03, 0.20
WD = "월화수목금토일"
ymd = lambda d: f"{d[:4]}-{d[4:6]}-{d[6:]}"


# ---------------------------------------------------------------- 주식
def load(today: str):
    S.SLIP = 0.005
    m = S.load()
    if "052670" in m["codes"] and "20260209" in m["dates"]:       # 감자 뒤 첫날 등락률이 +300% 넘게 잘못 들어온 자료
        for k, v in (("ret", -0.7997), ("gap", -0.7147)):
            if m[k].at["20260209", "052670"] > 3:
                m[k].at["20260209", "052670"] = v
    m["cumidx"] = (1 + m["ret"]).cumprod()
    F = S.fundamentals(m)
    m["risk"] = S.risk_matrix(m)
    m["listing_state"] = listing_risk.build(S.STORE, m["dates"], m["codes"], m["dates"][-1],
                                            traded=((m["val"] > 0) & m["alive"]).to_numpy())
    m["tradable"] = (m["intra"].notna() & m["gap"].notna() & (m["val"] > 0)).to_numpy()
    m["guard_live"], m["guard_bt"] = listing_risk.guard(m, today), listing_risk.rank_guard(m, today)[0]
    m["turn"] = m["val"].fillna(0).astype("float64").rolling(20).mean() / m["mcap"].clip(lower=1)
    m["fall"] = m["cumidx"] / m["cumidx"].rolling(250).max() - 1
    A.band_cfg("S")
    return m, F


def pick(m, F, i: int, guard) -> list[str]:
    """i번째 거래일 시가에 살 종목(직전 거래일 종가 기준). i = len(dates) 이면 다음 거래일 후보."""
    X = S.factors(m, F, i - 1, trade_ok=None, risk=True)
    if X is None:
        return []
    bad = pd.Series((m["listing_state"][i] > 0) | (guard[i] > 0), index=m["codes"])
    X = X.loc[~bad.reindex(X.index)]
    turn, fall = m["turn"].iloc[i - 1], m["fall"].iloc[i - 1]
    L = [c for c in S.score(X, STRAT).dropna().sort_values().index[:TOP] if not turn[c] > TURN][:POOL]
    return sorted(L, key=lambda c: fall[c])[:N]


def stock(m, F, days: list[int], targets: dict, trace=None) -> pd.Series:
    return S.simulate(m, F, STRAT, "M", N, rebalance_days=days, close_tp=TP, targets=targets, red=True, winter=True, trace=trace)["curve"]


# ---------------------------------------------------------------- 코인·지수
def cut(d: str) -> int:
    return int(pd.Timestamp(d, tz="Asia/Seoul").timestamp() * 1000) + 15 * 3600_000


def coin(live: str) -> dict:
    iso = lambda d: pd.Timestamp(d, tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "eth.json"
        subprocess.run(["node", str(ROOT / "coin" / "mix50.mjs"), iso(BT), iso(live), str(f)], check=True)
        return json.loads(f.read_text())


def at_close(eq: list, dates: list[str]) -> np.ndarray:
    """2시간봉 자산곡선 → 한국 거래일 오후 3시 값(시작 전은 1)."""
    if not eq:
        return np.ones(len(dates))
    a = np.array(eq)
    j = np.searchsorted(a[:, 0], [cut(d) for d in dates], "right") - 1
    return np.where(j >= 0, a[np.maximum(j, 0), 1], 1.0)


def kodex200(dates: list[str]) -> np.ndarray:
    r = requests.get("https://fchart.stock.naver.com/sise.nhn", headers={"User-Agent": "Mozilla/5.0"}, timeout=30,
                     params={"symbol": "069500", "timeframe": "day", "count": 3000, "requestType": 0})
    r.raise_for_status()
    p = {a: (float(o), float(c)) for a, o, c in re.findall(r'data="(\d{8})\|([\d.]+)\|[\d.]+\|[\d.]+\|([\d.]+)\|', r.text)}
    if dates[0] not in p:
        raise RuntimeError("KODEX200 일봉이 부족함")
    base = p[dates[0]][0]
    s = pd.Series([p[d][1] if d in p else np.nan for d in dates]).ffill()
    return (s / base).to_numpy()


# ---------------------------------------------------------------- 합치기
def mix(dates: list[str], s: np.ndarray, c: np.ndarray, w: float = WEIGHT) -> list[tuple]:
    """매달 첫 거래일 아침에 전날 값으로 w : 1-w 로 맞춤 → [(합계, 주식 몫, 코인 몫)]"""
    a, b, ps, pc, mo, out = w, 1 - w, 1.0, 1.0, dates[0][:6], []
    for d, x, y in zip(dates, s, c):
        if d[:6] != mo:
            t = a + b
            t -= abs(a - t * w) * MOVE
            a, b, mo = t * w, t * (1 - w), d[:6]
        a, b, ps, pc = a * x / ps, b * y / pc, x, y
        out.append((a + b, a, b))
    return out


def stat(dates: list[str], v) -> dict:
    v = np.asarray(v, dtype=float)
    y = max((pd.Timestamp(dates[-1]) - pd.Timestamp(dates[0])).days, 1) / 365.25
    return {"cagr": (v[-1] ** (1 / y) - 1) * 100, "mdd": (v / np.maximum.accumulate(np.r_[1, v])[1:] - 1).min() * 100}


def yearly(dates: list[str], v) -> dict:
    last = {}
    for d, x in zip(dates, v):
        last[d[:4]] = float(x)
    out, p = {}, 1.0
    for y, x in last.items():
        out[y], p = round((x / p - 1) * 100), x
    return out


def events(m, trace: list, swaps: set) -> list[dict]:
    """날마다의 보유 변화 → 산 종목·판 종목(이유, 산 가격 대비)."""
    out, prev = [], {}
    di = {d: i for i, d in enumerate(m["dates"])}
    for d, hold, _cash in trace:
        i, name = di[d], lambda c: str(m["names"].get(c, c))
        for c in prev.keys() - hold.keys():
            gap = m["gap"][c].iloc[i]
            g = prev[c][1] * (1 + (0 if pd.isna(gap) else gap))
            why = ("익절" if prev[c][1] >= 1 + TP - 1e-9 else "위험 공시" if m["listing_state"][i][m["col"][c]]
                   else "쉬는 철" if "05" <= d[4:6] <= "10" else "교체" if d in swaps else "정리")
            out.append({"d": ymd(d), "a": "sell", "n": name(c), "g": g - 1, "why": why})
        out += [{"d": ymd(d), "a": "buy", "n": name(c)} for c in sorted(hold.keys() - prev.keys(), key=name)]
        prev = hold
    return out


def build(m, F, old: dict | None, today: str) -> dict:
    dates = m["dates"]
    reb = S.reb_days(dates, "M")
    m["col"] = {c: k for k, c in enumerate(m["codes"])}
    # 백테스트(앱 기준: 매달 첫 거래일 교체)
    bt = [i for i in reb if dates[i] >= BT]
    bs = stock(m, F, bt, {i: [] if "05" <= dates[i][4:6] <= "10" else pick(m, F, i, m["guard_bt"]) for i in bt})
    bd = dates[bt[0]:]
    live = [i for i in range(len(dates)) if dates[i] >= START]
    first = dates[live[0]] if live else next_day(max(START, today))
    E = coin(first)
    bc = at_close(E["bt"]["eq"], bd)
    btv = {"mix": [x[0] for x in mix(bd, bs.values, bc)], "stock": bs.values, "coin": bc, "k200": kodex200(bd)}
    J = {"start": ymd(first) if live else None, "from": ymd(first), "capital": CAPITAL, "last": ymd(dates[-1]), "bt_from": ymd(BT)[:7],
         "bt": {k: {**stat(bd, v), "y": yearly(bd, v)} for k, v in btv.items()}, "picks": dict((old or {}).get("picks", {})),
         "coin": {**E["now"], "T": E["now"]["T"] + 1}, "hold": [], "ev": [], "log": [], "v": {k: 1.0 for k in btv}, "mdd": {k: 0.0 for k in btv}, "pot": [WEIGHT, 1 - WEIGHT]}
    if live:
        ld = dates[live[0]:]
        days = sorted({live[0]} | {i for i in reb if i > live[0]})
        for i in days:
            if ymd(dates[i]) not in J["picks"] and not "05" <= dates[i][4:6] <= "10":
                shown = (old or {}).get("next", {})                  # 거래 전에 앱에 보여 준 후보가 있으면 그대로 산 것으로 봄
                J["picks"][ymd(dates[i])] = ([x["code"] for x in shown["list"]] if shown.get("sig") == ymd(dates[i - 1])
                                             else pick(m, F, i, m["guard_live"]))
        trace = []
        s = stock(m, F, days, {i: J["picks"].get(ymd(dates[i]), []) for i in days}, trace).values
        c, k = at_close(E["live"]["eq"], ld), kodex200(ld)
        M = mix(ld, s, c)
        v = {"mix": [x[0] for x in M], "stock": s, "coin": c, "k200": k}
        J["v"], J["mdd"], J["pot"] = {n: float(x[-1]) for n, x in v.items()}, {n: stat(ld, x)["mdd"] / 100 for n, x in v.items()}, list(M[-1][1:])
        J["log"] = [{"d": ymd(d), "v": x[0], "s": x[1], "c": x[2]} for d, x in zip(ld, M)][-60:]
        _, hold, cash = trace[-1]
        J["hold"] = [{"n": str(m["names"].get(c_, c_)), "code": c_, "g": g - 1} for c_, (_w, g) in sorted(hold.items(), key=lambda z: -z[1][1])]
        J["cash"] = cash / (cash + sum(x[0] for x in hold.values()))
        J["ev"] = (events(m, trace, {dates[i] for i in days}) + [
            {"d": kst(e["T"])[:10], "a": "coin", "k": e["a"], "px": e["px"], "n": e["n"], "g": e.get("r")} for e in E["live"]["ev"]])
        J["ev"] = sorted(J["ev"], key=lambda e: e["d"])[-80:]
    nxt = pick(m, F, len(dates), m["guard_live"])
    J["next"] = {"sig": ymd(dates[-1]), "list": [{"n": str(m["names"].get(c, c)), "code": c, "f": float(m["fall"][c].iloc[-1])} for c in nxt]}
    return J


def next_day(d: str) -> str:
    """d 이후 첫 평일(새해 첫날 제외). 시작 전 안내용이라 다른 공휴일은 따지지 않는다."""
    x = pd.Timestamp(d)
    while x.weekday() >= 5 or (x.month, x.day) == (1, 1):
        x += pd.Timedelta(days=1)
    return x.strftime("%Y%m%d")


kst = lambda T: (dt.datetime(1970, 1, 1) + dt.timedelta(milliseconds=T, hours=9)).strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- 알림
pc = lambda x: f"{x * 100:+.1f}%"
won = lambda v: f"{v * CAPITAL / 1e4:,.0f}만원"
day_name = lambda s: f"{int(s[5:7])}/{int(s[8:])}({WD[dt.date.fromisoformat(s).weekday()]})"


def message(J: dict, after: str | None) -> tuple[str, str] | None:
    """after 뒤 새 거래일에 매매가 있었거나 그 주 마지막 날이면 (제목, 본문)."""
    new = [r["d"] for r in J["log"] if after is None or r["d"] > after]
    if not new:
        return None
    ev = [e for e in J["ev"] if (after is None or e["d"] > after) and e["d"] <= new[-1]]
    if not ev and dt.date.fromisoformat(new[-1]).weekday() != 4:
        return None
    names = lambda q: ", ".join(q[:5]) + (f" 외 {len(q) - 5}종목" if len(q) > 5 else "")
    lines = []
    tp = [f"{e['n']} {pc(e['g'])}" for e in ev if e["a"] == "sell" and e["why"] == "익절"]
    etc = [f"{e['n']} {pc(e['g'])}({e['why']})" for e in ev if e["a"] == "sell" and e["why"] != "익절"]
    buy = [e["n"] for e in ev if e["a"] == "buy"]
    if tp:
        lines.append("익절: " + names(tp))
    if etc:
        lines.append("매도: " + names(etc))
    if buy:
        lines.append(f"매수 {len(buy)}종목: " + names(buy))
    for e in ev:
        if e["a"] == "coin":
            lines.append(f"이더 전량 매도 {pc(e['g'])} · ${e['px']:,.0f}" if e["k"] == "close" else f"이더 {e['n']}차 매수 · ${e['px']:,.0f}")
    lines += [f"합계 {won(J['v']['mix'])} ({pc(J['v']['mix'] - 1)})", f"주식 {won(J['pot'][0])} · 이더 {won(J['pot'][1])}", f"KODEX200 보유 {pc(J['v']['k200'] - 1)}"]
    return f"50:50 모의투자 {day_name(new[-1])} {pc(J['v']['mix'] - 1)}", "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(hours=9)
    old = json.loads(OUT.read_text()) if OUT.exists() else None
    m, F = load(now.strftime("%Y%m%d"))
    J = build(m, F, old, now.strftime("%Y%m%d"))
    J["generated"] = now.strftime("%Y-%m-%d %H:%M")
    for k, v in J["bt"].items():
        print(f"{k:6s} 지금 {won(J['v'][k])} · 백테스트 연 {v['cagr']:.1f}% 낙폭 {v['mdd']:.0f}%", v["y"])
    print("마지막 거래일", J["last"], "| 후보", ", ".join(x["n"] for x in J["next"]["list"]), "| 이더", J["coin"])
    if old is None:
        msg = ("50:50 모의투자 준비 완료", f"강화 슈퍼퀄리티 {won(WEIGHT)} + 이더 UT 롱만 {won(1 - WEIGHT)}\n{day_name(J['from'])} 시가부터 시작합니다. 실제 주문은 없습니다.\n매매가 있는 날과 매주 금요일 결과를 다음 거래일 아침에 알려드립니다.")
    else:
        msg = message(J, old["last"] if old.get("start") else None)
    print(msg)
    if a.dry:
        return
    OUT.write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")))
    if msg:
        from pipeline import ntfy
        ntfy.send(msg[0], msg[1], click=SITE, tags=["scales"])


if __name__ == "__main__":
    main()
