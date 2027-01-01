"""조합 봇(server/combo.py)이 아침에 읽는 신호 → server/combo_now.json. 전 거래일 시세를 받은 직후(평일 08:10쯤) 만든다.

k    KODEX200 종가가 120일 평균 위이고 20일 변동성이 연 25% 미만이면 true
go   한국 직전 거래일 뒤 새로 마감한 미국장에서 SPY가 0.5% 넘게 내렸으면 true(반도체를 낮에도 든다)
list 강화 슈퍼퀄리티 20종목(모의투자 mix50과 같은 규칙)   red 거래정지·상장폐지·경고 공시 종목(들고 있으면 판다)
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import numpy as np
import requests

from backtest import daynight as DN
from backtest import mix50 as M

OUT = Path(__file__).resolve().parents[1] / "server" / "combo_now.json"


def trend(close) -> dict:
    """마지막 종가 기준 KODEX200 추세."""
    c = np.asarray(close, dtype=float)
    if len(c) < 121 or not np.isfinite(c[-121:]).all() or (c[-121:] <= 0).any():
        raise ValueError("KODEX200 종가가 모자람")
    ma, vol = c[-120:].mean(), np.std(c[-20:] / c[-21:-1] - 1, ddof=1) * 252 ** .5
    return {"k": bool(c[-1] > ma and vol < .25), "close": float(c[-1]), "ma": round(float(ma), 1), "vol": round(float(vol), 4)}


def kodex200(last: str) -> list[float]:
    r = requests.get("https://fchart.stock.naver.com/sise.nhn", headers=DN.UA, timeout=30,
                     params={"symbol": "069500", "timeframe": "day", "count": 200, "requestType": 0})
    r.raise_for_status()
    x = [(d, float(c)) for d, c in re.findall(r'data="(\d{8})\|[\d.]+\|[\d.]+\|[\d.]+\|([\d.]+)\|', r.text) if d <= last]
    if not x or x[-1][0] != last:
        raise ValueError(f"KODEX200 {last} 종가가 아직 없음")
    return [c for _, c in x]


def us_move(last: str, today: dt.date, us: list[tuple]) -> float | None:
    day = dt.date(int(last[:4]), int(last[4:6]), int(last[6:]))
    if not us or (today - us[-1][0]).days > 5:             # 미국 시세가 낡았으면 모르는 것으로
        return None
    return DN.us_moves([day, today], us)[1]


def main():
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    m, F = M.load(now.strftime("%Y%m%d"))
    last, n = m["dates"][-1], len(m["dates"])
    lst = M.pick(m, F, n, m["guard_live"])
    try:
        u = us_move(last, now.date(), DN.us_closes()[0])
    except Exception as e:                                  # noqa: BLE001 - 미국 시세만 없으면 낮 매매만 쉰다
        print("미국 시세 실패", type(e).__name__)
        u = None
    alive = m["alive"].iloc[-1].to_numpy()
    out = {"v": 1, "made": now.strftime("%Y-%m-%d %H:%M"), "sig": M.ymd(last), **trend(kodex200(last)),
           "us": None if u is None else round(u, 5), "go": u is not None and u < DN.DROP,
           "list": lst, "names": {c: str(m["names"].get(c, c)) for c in lst},
           "red": sorted(c for c, s, a in zip(m["codes"], m["listing_state"][n], alive) if s > 0 and a)}
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    print({k: v for k, v in out.items() if k != "red"}, "red", len(out["red"]))


if __name__ == "__main__":
    main()
