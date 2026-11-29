"""아침용 초소형주 목록 → server/micro_now.json (토스 봇이 매월 첫 거래일 08:35에 읽음).

전 거래일 시세(KRX는 아침 8시에 올림)를 받은 직후 돌려서, 소형주 탭과 같은 규칙으로
'초소형주(시총 하위) · 🟡 포함 · 🔴 빼기' 순위를 만든다. 밤 작업(00:07)만 쓰면 신호가 하루 더 늦어지는데,
백테스트상 하루 늦으면 연 4%p 안팎 손해라서 따로 만든다.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from backtest import listing_risk
from backtest import smallcap as S
from backtest import smallcap_app as A

OUT = Path(__file__).resolve().parents[1] / "server" / "micro_now.json"   # docs/ 밖: 화면 재배포를 안 일으키게
STRAT, KEY = 0, "2"          # 0 = 초소형주(시총 하위), "2" = 🟡 포함 · 🔴 빼기


def main():
    m = S.load()
    m["cumidx"] = (1 + m["ret"]).cumprod()
    F = S.fundamentals(m)
    m["risk"] = S.risk_matrix(m)
    m["listing_state"] = listing_risk.build(S.STORE, m["dates"], m["codes"], m["dates"][-1])
    m["tradable"] = (m["intra"].notna() & m["gap"].notna() & (m["val"] > 0)).to_numpy()
    last = len(m["dates"]) - 1
    A.band_cfg("S")
    x = A.snapshot(m, F, last, None, A.risk_events(), last, strats=[STRAT])
    lst = x["lists"][str(STRAT)][KEY]
    red_now = m["listing_state"][last + 1] & m["alive"].iloc[last].to_numpy()     # 지금 상장된 종목만
    out = {
        "made": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M"),
        "sig": x["sig"], "key": f"S/{STRAT}/{KEY}", "list": lst,
        "names": {c: x["stocks"][c]["n"] for c in lst if c in x["stocks"]},
        # 🔴 상장폐지·거래정지 공시가 걸린 종목 전체(봇이 산 종목이 여기 들면 다음 시가에 판다)
        "red": sorted(c for c, v in zip(m["codes"], red_now) if v),
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print(f"micro_now: 신호 {out['sig']} · {len(lst)}종목 · 🔴 {len(out['red'])}개 → {OUT}")


if __name__ == "__main__":
    main()
