"""KODEX 반도체 낮밤 모의투자(실제 주문 없음). 상태를 따로 쌓지 않고 시작일부터 일봉으로 다시 계산한다 → 같은 시세면 항상 같은 결과.

규칙
- 낮: 한국 직전 거래일 이후 새로 마감한 미국 정규장에서 S&P500(SPY)이 모두 합쳐 0.5% 넘게 내렸으면 시가에 사서 종가에 판다.
- 밤: 금요일만 빼고 종가에 사서 다음 거래일 시가에 판다. ('낮만' 계좌는 밤에 현금)
- 이어지는 구간은 팔았다 다시 사지 않고 들고 간다. 체결 = 시가·종가 단일가, 비용 = 사고팔 때마다 수수료 0.015% + 1틱(5원).
시세: 네이버 일봉(KODEX 반도체), 야후 일봉(SPY, 안 되면 네이버).
  python -m backtest.daynight          # 계산 + 새 거래일이 있으면 ntfy
  python -m backtest.daynight --dry    # 알림·저장 없이 출력만
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path

import requests

OUT = Path(__file__).resolve().parent.parent / "docs" / "daynight.json"
CODE, NAME, SITE = "091160", "KODEX 반도체", "https://himk9094-png.github.io/hwandong-quant/#daynight"
START, BT = "2027-01-01", "2016-10-01"        # 모의투자 시작 · 백테스트 시작
CAPITAL = 10_000_000
DROP, COMM, TICK = -0.005, 0.00015, 5
ACCS = [("both", "낮+밤", "밤은 금요일만 빼고", True), ("day", "낮만", "미국 하락 다음 날만", False)]
WD = "월화수목금토일"
UA = {"User-Agent": "Mozilla/5.0"}


# ---------------------------------------------------------------- 시세
def kr_bars(now: dt.datetime) -> list[dict]:
    r = requests.get("https://fchart.stock.naver.com/sise.nhn", headers=UA, timeout=30,
                     params={"symbol": CODE, "timeframe": "day", "count": 3000, "requestType": 0})
    r.raise_for_status()
    out = []
    for ymd, o, _h, _l, c, v in re.findall(r'data="(\d{8})\|([\d.]+)\|([\d.]+)\|([\d.]+)\|([\d.]+)\|(\d+)"', r.text):
        d = dt.date(int(ymd[:4]), int(ymd[4:6]), int(ymd[6:]))
        if d == now.date() and now.time() < dt.time(15, 40):      # 장중 봉은 아직 확정이 아님
            continue
        if float(o) > 0 and float(c) > 0 and int(v) > 0:
            out.append({"d": d, "o": float(o), "c": float(c)})
    if len(out) < 1000:
        raise RuntimeError(f"{NAME} 일봉이 부족함: {len(out)}개")
    return out


def _us_yahoo(p1: int) -> list[tuple]:
    r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/SPY", headers=UA, timeout=30,
                     params={"period1": p1, "period2": 9999999999, "interval": "1d"})
    r.raise_for_status()
    j = r.json()["chart"]["result"][0]
    ny = lambda t: (dt.datetime(1970, 1, 1) + dt.timedelta(seconds=t + j["meta"]["gmtoffset"])).date()
    m = {ny(t): c for t, c in zip(j["timestamp"], j["indicators"]["quote"][0]["close"]) if c}
    m.setdefault(ny(j["meta"]["regularMarketTime"]), j["meta"]["regularMarketPrice"])   # 막 마감한 날이 비어 있으면 채움
    return sorted(m.items())


def _us_naver() -> list[tuple]:
    r = requests.get("https://api.stock.naver.com/etf/SPY/price", headers=UA, timeout=30, params={"page": 1, "pageSize": 60})
    r.raise_for_status()
    return sorted((dt.date.fromisoformat(x["localTradedAt"][:10]), float(x["closePrice"].replace(",", ""))) for x in r.json())


def us_closes() -> tuple[list[tuple], str]:
    try:
        return _us_yahoo(1_460_000_000), "yahoo"
    except Exception as e:                                   # noqa: BLE001 - 어떤 이유든 예비 자료로
        print("야후 실패 → 네이버:", e)
        return _us_naver(), "naver"


# ---------------------------------------------------------------- 계산
def us_moves(days: list[dt.date], us: list[tuple]) -> list[float | None]:
    """한국 거래일마다: 직전 거래일 아침에 이미 알던 미국 종가 → 오늘 아침에 아는 마지막 미국 종가."""
    out, j, known = [], -1, None
    for d in days:
        while j + 1 < len(us) and us[j + 1][0] < d:
            j += 1
        cur = us[j][1] if j >= 0 else None
        out.append(cur / known - 1 if known and cur else None)
        known = cur
    return out


def cost(px: float) -> float:
    return COMM + TICK / px


def run(bars: list[dict], mv: list, start: dt.date, night: bool) -> dict:
    """자산 배수 v와 날마다 한 일. 밤 수익은 다음 거래일 줄에 적는다."""
    v, held, pk, mdd, trades, prev, log = 1.0, False, 1.0, 0.0, 0, None, []
    wins = {"day": [0, 0], "night": [0, 0]}
    for b, u in zip(bars, mv):
        if b["d"] < start:
            continue
        row, v0 = {"d": b["d"].isoformat(), "us": u, "o": b["o"], "c": b["c"], "night": None, "day": None}, v
        if held:
            row["night"] = b["o"] / prev - 1
            v *= 1 + row["night"]
            wins["night"][0] += row["night"] > 0
            wins["night"][1] += 1
        go = u is not None and u < DROP
        if go != held:
            v *= 1 - cost(b["o"])
            trades += 1
        if go:
            row["day"] = b["c"] / b["o"] - 1
            v *= 1 + row["day"]
            wins["day"][0] += row["day"] > 0
            wins["day"][1] += 1
        held = night and b["d"].weekday() != 4
        if held != go:
            v *= 1 - cost(b["c"])
            trades += 1
        prev, pk = b["c"], max(pk, v)
        mdd = min(mdd, v / pk - 1)
        row["r"], row["v"], row["hold"] = v / v0 - 1, v, held
        log.append(row)
    return {"v": v, "mdd": mdd, "held": held, "trades": trades, "wins": wins, "log": log}


def cagr(v: float, a: dt.date, b: dt.date) -> float:
    return (v ** (365.25 / max((b - a).days, 1)) - 1) * 100


def build(bars: list[dict], us: list[tuple], start: dt.date, bt: dt.date | None) -> dict:
    mv = us_moves([b["d"] for b in bars], us)
    live, L = [b for b in bars if b["d"] >= start], bars[-1]
    acc = []
    for i, name, sub, night in ACCS:
        r = run(bars, mv, start, night)
        a = {"id": i, "name": name, "sub": sub, **{k: r[k] for k in ("v", "mdd", "held", "trades", "wins")}, "log": r["log"][-60:]}
        if bt:
            z = run(bars, mv, bt, night)
            a["bt"] = {"cagr": cagr(z["v"], bt, L["d"]), "mdd": z["mdd"] * 100}
        acc.append(a)
    hold = {"v": L["c"] / live[0]["o"] if live else 1.0}
    if bt:
        c = [b["c"] for b in bars if b["d"] >= bt]
        pk, m = c[0], 0.0
        for x in c:
            pk = max(pk, x)
            m = min(m, x / pk - 1)
        hold["bt"] = {"cagr": cagr(c[-1] / c[0], bt, L["d"]), "mdd": m * 100}
    return {"start": live[0]["d"].isoformat() if live else None, "capital": CAPITAL, "last": {"d": L["d"].isoformat(), "c": L["c"]}, "acc": acc, "hold": hold}


# ---------------------------------------------------------------- 알림
pc = lambda x: f"{x * 100:+.1f}%"
won = lambda v: f"{v * CAPITAL / 1e4:,.0f}만원"
day_name = lambda s: f"{int(s[5:7])}/{int(s[8:])}({WD[dt.date.fromisoformat(s).weekday()]})"


def message(J: dict, after: str | None) -> tuple[str, str] | None:
    """after 뒤에 새로 끝난 거래일 → (제목, 본문). 없으면 None."""
    both, day = J["acc"]
    new = [r for r in both["log"] if after is None or r["d"] > after]
    if not new:
        return None
    lines = []
    for r in new[-3:]:
        head = f"{day_name(r['d'])} " if len(new) > 1 else ""
        if r["night"] is not None:
            lines.append(f"{head}지난밤 {pc(r['night'])}")
        us = "자료 없음" if r["us"] is None else pc(r["us"])
        lines.append(f"{head}낮 {pc(r['day'])} (미국 {us}라서 매매)" if r["day"] is not None else f"{head}낮은 쉼 (미국 {us})")
    lines.append(f"오늘 밤: {new[-1]['c']:,.0f}원에 들고 갑니다" if both["held"] else "오늘 밤: 금요일이라 현금")
    lines += [f"낮+밤 {won(both['v'])} ({pc(both['v'] - 1)})", f"낮만 {won(day['v'])} ({pc(day['v'] - 1)})", f"그냥 보유 {pc(J['hold']['v'] - 1)}"]
    return f"낮밤 모의투자 {day_name(new[-1]['d'])} {pc(new[-1]['r'])}", "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(hours=9)
    old = json.loads(OUT.read_text()) if OUT.exists() else None
    bars, (us, src) = kr_bars(now), us_closes()
    J = build(bars, us, dt.date.fromisoformat(START), dt.date.fromisoformat(BT) if src == "yahoo" else None)
    if src != "yahoo" and old:                               # 예비 자료는 60일뿐이라 백테스트 숫자는 지난 값을 그대로 둠
        for n, o in zip(J["acc"] + [J["hold"]], old["acc"] + [old["hold"]]):
            n["bt"] = o.get("bt")
    J.update(name=NAME, us_last={"d": us[-1][0].isoformat(), "src": src}, bt_from=BT[:7], generated=now.strftime("%Y-%m-%d %H:%M"))
    for x in J["acc"]:
        print(x["name"], won(x["v"]), "백테스트", x.get("bt"))
    print("보유", J["hold"], "마지막", J["last"], J["us_last"])
    if old is None:
        msg = (f"낮밤 모의투자 준비 완료", f"{NAME} · 계좌 2개(낮+밤, 낮만), 각 {won(1)}\n새해 첫 거래일 시가부터 시작합니다. 실제 주문은 없습니다.\n거래일마다 장 마감 뒤 결과를 알려드립니다.")
    else:
        msg = message(J, old["last"]["d"] if old.get("start") else None)
    print(msg)
    if a.dry:
        return
    if old and old["last"] == J["last"]:
        print("새 거래일 없음")
        return
    OUT.write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")))
    if msg:
        from pipeline import ntfy
        ntfy.send(msg[0], msg[1], click=SITE, tags=["test_tube"])


if __name__ == "__main__":
    main()
