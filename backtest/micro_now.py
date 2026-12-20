"""아침용 초소형주 목록 → server/micro_now.json (토스 봇이 매월 첫 거래일 08:35에 읽음).

전 거래일 시세(KRX는 아침 8시에 올림)를 받은 직후 돌려서, 소형주 탭과 같은 규칙으로
'초소형주(시총 하위) · 🟡 포함 · 🔴 빼기' 순위를 만든다. 밤 작업(00:07)만 쓰면 신호가 하루 더 늦어지는데,
백테스트상 하루 늦으면 연 4%p 안팎 손해라서 따로 만든다.

🔴 빼기 = 상장폐지·거래정지·경고 공시(불성실공시·횡령배임·감사의견·관리종목, 1년) 종목 제외 +
퇴출 기준 미달(직전 종가 1,000원 미만, 코스닥 시총 기준 미만 — 2027.1.1부터 300억) 종목 제외.
red 목록(봇이 산 종목이 들면 다음 시가에 팜) = 상장폐지·거래정지·경고 공시. 1,000원·시총 미달만으로는 팔지 않음.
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
WARN_SELL_FROM = "20261221"   # 이 날 이후 새로 나온 경고 공시만 '보유 중 매도' 사유


def main():
    m = S.load()
    m["cumidx"] = (1 + m["ret"]).cumprod()
    F = S.fundamentals(m)
    m["risk"] = S.risk_matrix(m)
    m["listing_state"] = listing_risk.build(S.STORE, m["dates"], m["codes"], m["dates"][-1],
                                            traded=((m["val"] > 0) & m["alive"]).to_numpy())
    m["guard"] = listing_risk.guard(m, dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y%m%d"))
    m["tradable"] = (m["intra"].notna() & m["gap"].notna() & (m["val"] > 0)).to_numpy()
    last = len(m["dates"]) - 1
    A.band_cfg("S")
    x = A.snapshot(m, F, last, None, A.risk_events(), last, strats=[STRAT])
    lst = x["lists"][str(STRAT)][KEY]
    # 팔 목록: 상장폐지·거래정지 + '새로 뜬' 경고 공시(규칙 도입 12/21 이후). 도입 전에 산 종목의 묵은 경고는
    # 1월 교체 때 목록에서 빠지며 정리되도록 둔다(도입 다음 날 아침에 한꺼번에 팔지 않게).
    new_warn = listing_risk.warnings(S.STORE, m["dates"], m["codes"], m["dates"][-1], since=WARN_SELL_FROM)
    red_now = (((m["listing_state"][last + 1] & 3) > 0) | new_warn[last + 1]) & m["alive"].iloc[last].to_numpy()
    out = {
        "made": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M"),
        "sig": x["sig"], "key": f"S/{STRAT}/{KEY}", "list": lst,
        "names": {c: x["stocks"][c]["n"] for c in lst if c in x["stocks"]},
        # 🔴 상장폐지·거래정지·경고 공시가 걸린 종목 전체(봇이 산 종목이 여기 들면 다음 시가에 판다)
        "red": sorted(c for c, v in zip(m["codes"], red_now) if v),
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print(f"micro_now: 신호 {out['sig']} · {len(lst)}종목 · 🔴 {len(out['red'])}개 → {OUT}")


if __name__ == "__main__":
    main()
