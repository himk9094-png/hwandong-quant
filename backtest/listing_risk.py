"""공시 제목으로 식별한 보통주 상장폐지 위험·거래정지 상태. 일봉은 접수 다음 거래일부터 반영.

비트: 1 상장폐지 위험 · 2 거래정지(지금 거래가 없을 때만) · 4 경고 공시(불성실공시법인 지정·예고, 횡령·배임, 감사의견, 관리종목 지정·우려) 뒤 1년.
4는 2026-12 추가: 크라우드웍스처럼 거래정지 전 '불성실공시법인 지정예고'가 먼저 나오는 경우를 막기 위함.
초소형 10종목 매월 백테스트(2016.4~, 상장폐지 0원)에서 보유 중 거래정지 34번 → 26번, 수익은 비슷하거나 나음.

guard(): 퇴출 기준에 걸리는 종목(직전 종가 1,000원 미만 · 코스닥 시총 기준 미달)은 새로 사지 않는다(보유분 강제 매도는 아님).
"""
import re

import numpy as np
import pandas as pd


def classify(title):
    s = re.sub(r'\s+', '', title)
    if re.search(r'우선주|\d우B?|이전상장|합병에따른상장폐지', s):
        return {}
    changes = {}
    if re.search('상장폐지|상장적격성|상장유지결정|정리매매', s):
        cleared = re.search('상장유지결정|상장적격성실질심사대상(?:에서)?제외|상장폐지(?:기준|사유)?미해당|상장폐지사유해소', s)
        changes['listing'] = not cleared or '정리매매' in s
    if '매매거래정지' in s:
        changes['halt'] = '정지해제' not in s or '정지지속' in s
    return changes


def build(store, dates, codes, through, traded=None, warn=True):
    """traded(거래일 × 종목, 그날 거래 있음)를 주면 거래정지 비트는 '직전 거래일에 거래가 없었을 때'만 켠다.
    짧은 정지(무상증자·공급계약 공시 때 30분 정지 등)는 해제 공시가 따로 없어서, 안 주면 정지 표시가 영영 안 꺼진다."""
    files = sorted((store / 'disc').glob('I_*.parquet'))
    reports = pd.concat(pd.read_parquet(p) for p in files).drop_duplicates('rcept_no')
    lookup = {c:i for i,c in enumerate(codes)}
    sessions = np.array(dates)
    # Extra row gives next-session candidates using disclosures available by 'through'.
    bits = np.zeros(len(codes), dtype=np.uint8)
    matrix = np.zeros((len(dates)+1, len(codes)), dtype=np.uint8)
    keys = {'listing':1, 'halt':2}
    cursor = 0
    for r in reports[reports.date <= through].sort_values(['date','rcept_no']).itertuples():
        changes = classify(r.report)
        if not changes or r.stock not in lookup:
            continue
        effective = sessions.searchsorted(r.date, side='right')
        if effective > cursor:
            matrix[cursor:effective] = bits
            cursor = effective
        k = lookup[r.stock]
        for kind, active in changes.items():
            bit = keys[kind]
            bits[k] = int(bits[k]) | bit if active else int(bits[k]) & ~bit
    matrix[cursor:] = bits
    if traded is not None:
        traded = np.asarray(traded, dtype=bool)
        idle = np.vstack([np.zeros((1, traded.shape[1]), dtype=bool), ~traded])   # 행 i: 직전 거래일에 거래 없음
        matrix &= ~np.where(idle, 0, 2).astype(np.uint8)
    if warn:
        matrix |= warnings(store, dates, codes, through).astype(np.uint8) << 2
    return matrix


WARN = re.compile(r'불성실공시법인지정|횡령|배임|감사의견|관리종목지정')
WARN_OFF = re.compile(r'해제|취소|미해당|철회|우선주|\d우B?')
WARN_DAYS = 365


def warnings(store, dates, codes, through, days=WARN_DAYS, since=None):
    """경고 공시 다음 거래일부터 days일 동안 True. 행 = 거래일 + 다음 거래일 1행(build와 같은 꼴).
    since(YYYYMMDD)를 주면 그날 이후 공시만 본다."""
    files = sorted((store / 'disc').glob('I_*.parquet'))
    reports = pd.concat(pd.read_parquet(p) for p in files).drop_duplicates('rcept_no')
    reports = reports[(reports.date <= through) & (reports.date >= (since or ''))]
    title = reports.report.str.replace(r'\s+', '', regex=True)
    reports = reports[title.str.contains(WARN) & ~title.str.contains(WARN_OFF)]
    lookup = {c: i for i, c in enumerate(codes)}
    sessions = np.array(dates)
    out = np.zeros((len(dates) + 1, len(codes)), dtype=bool)
    for r in reports.itertuples():
        k = lookup.get(r.stock)
        if k is None:
            continue
        end = (pd.Timestamp(r.date) + pd.Timedelta(days=days)).strftime('%Y%m%d')
        a = sessions.searchsorted(r.date, side='right')
        b = sessions.searchsorted(end, side='right')
        out[a:b, k] = True
        if end > dates[-1]:
            out[len(dates), k] = True
    return out


# 시가총액 퇴출 기준 (시행일, 코스닥, 코스피). 30거래일 연속 미달 → 관리종목.
# 금융위 2026-12-16 의결 개정 규정: 2027년 말까지 200억/300억 그대로, 300억/500억은 2028.1.1부터(두 번 미뤄짐).
CAPS = (("20280101", 300e8, 500e8), ("20260701", 200e8, 300e8), ("20260101", 150e8, 200e8), ("00000000", 40e8, 50e8))
PENNY = 1000          # 1,000원 미만 30거래일 연속도 같은 방식으로 퇴출(코스피 포함)


def cap_floor(ymd: str, kospi: bool = False) -> float:
    return next(p if kospi else q for d, q, p in CAPS if ymd >= d)


def guard(m, today: str | None = None):
    """새로 사지 않을 종목: 직전 종가 1,000원 미만 → 비트 1, 코스닥이고 시총이 그날 기준 미만 → 비트 2.
    행 i = 거래일 i(직전 거래일 종가로 판단), 마지막 행 = 다음 거래일(날짜는 today, 없으면 마지막 거래일)."""
    close = m["close"].to_numpy(dtype=float)
    mcap = m["mcap"].to_numpy(dtype=float)
    kosdaq = ~m["kospi"].fillna(False).to_numpy(dtype=bool)
    days = list(m["dates"]) + [max(today or m["dates"][-1], m["dates"][-1])]
    floors = np.array([cap_floor(d) for d in days[1:]])[:, None]
    out = np.zeros((len(days), close.shape[1]), dtype=np.uint8)
    with np.errstate(invalid="ignore"):
        out[1:] = (close < PENNY).astype(np.uint8) | ((kosdaq & (mcap < floors)).astype(np.uint8) << 1)
    return out


def rank_guard(m, today: str | None = None):
    """'지금 퇴출 기준으로 보기'용 guard. 지금 기준(코스닥·코스피 시총)에 못 미치는 종목의 비율을 시장별로 재서,
    과거에도 같은 비율의 맨 밑 종목을 뺀다(과거엔 시총 전체가 작아 200억을 그대로 대면 너무 많이 빠짐). 행은 guard와 같다."""
    close = m["close"].to_numpy(dtype=float)
    mcap = m["mcap"].to_numpy(dtype=float)
    kospi = m["kospi"].fillna(False).to_numpy(dtype=bool)
    alive = m["alive"].to_numpy(dtype=bool) & np.isfinite(mcap)
    now = max(today or m["dates"][-1], m["dates"][-1])
    share = {}
    out = np.zeros((len(m["dates"]) + 1, close.shape[1]), dtype=np.uint8)
    with np.errstate(invalid="ignore"):
        out[1:] = (close < PENNY).astype(np.uint8)
        for name, side in (("kosdaq", ~kospi), ("kospi", kospi)):
            last = mcap[-1][alive[-1] & side[-1]]
            share[name] = float((last < cap_floor(now, name == "kospi")).mean()) if len(last) else 0.0
            for i in range(len(mcap)):
                pool = mcap[i][alive[i] & side[i]]
                if len(pool):
                    out[i + 1] |= (side[i] & (mcap[i] < np.quantile(pool, share[name]))).astype(np.uint8) << 1
    return out, share
