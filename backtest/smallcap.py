"""강환국식 소형주 전략 7종 백테스트 (생존 편향 없음 · 공시일 이후 재무만 · 다음 날 시가 체결 · 현실 비용).

  python -m backtest.smallcap                 # store/ 데이터로 전부 → cache/smallcap_grid.json (앱 탭은 smallcap_app)
  python -m backtest.smallcap --quick         # 분기 리밸런싱만

전략 (소형주 = 거래 가능한 보통주 중 시가총액 하위 20%)
  1 저PBR            PBR 낮은 순
  2 파마+LSV 콤보    PER·PBR·PCR 순위 합
  3 슈퍼가치         PER·PBR·PSR·PCR 순위 합
  4 신마법공식 2.0   PBR(낮을수록) + GP/A(높을수록) 순위 합
  5 F-스코어         F스코어 3점(순이익>0·영업현금흐름>0·신주발행 없음) 중 PBR 낮은 순
  6 슈퍼퀄리티       F스코어 3점 중 GP/A 높은 순
  7 짬뽕             밸류콤보(PER·PBR·PSR·PCR)·퀄리티(GP/A)·모멘텀(12개월) 순위를 1/3씩
체결: 신호는 전 거래일 종가 기준, 리밸런싱 날 시가에 사고팖. 비용: 수수료 0.015%×2 + 매도세(연도별) + 슬리피지(편도).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from backtest import collect as C

STORE = C.STORE
OUT = C.ROOT / "cache" / "smallcap_grid.json"
COMM = 0.00015
SLIP = 0.0025                     # 편도 슬리피지(소형주 호가 차이·충격)
MIN_VAL = 1e8                     # 20일 평균 거래대금 1억 원 이상만
SMALL_Q = 0.20
MIN_CAP = 0.0                 # 시총 최소(원). 앱 목록 탭과 같게 하려면 300억
TOPK = 0                      # >0 이면 시총 상위 TOPK 종목만(대형주 탭: 코스피 상위 100)
KOSPI_ONLY = False
MKT = None                    # 앱 시장 필터: "P"(코스피) / "Q"(코스닥) / None
MAX_CAP = 0.0                 # >0 이면 시총 상한(원)
TP = 0.0                      # >0 이면 산 가격 대비 +TP 에 지정가 익절(그날 고가가 닿으면 체결)
RB = 0.0                      # >0 이면 익절한 종목이 판 가격 × RB 까지 내려오면 지정가로 다시 삼(다음 리밸런싱 전까지)
TP_REFILL = False             # 익절 뒤 다음 날 시가에 다음 순위 종목을 산다(False 면 다음 리밸런싱까지 현금)
MIN_N = 50                    # 후보가 이보다 적으면 그날은 고르지 않음
SEASON = False                # True 면 5~10월은 현금(11월 매수 → 2월 교체 → 5월 매도)
CAP_LO = 0.0                  # 시총 하위 CAP_LO ~ SMALL_Q 구간만(0, 0.2 = 소형주 / 0.8, 1.0 = 대형주)
START = "20160401"
EXCL_NAME = r"스팩|리츠|REIT|인프라|선박|기업인수목적|ETN|ETF|유전|\d+호|맥쿼리|투자회사"   # 펀드·투자회사형 종목


def sell_tax(ymd: str) -> float:
    """매도 증권거래세+농특세(코스피·코스닥 공통으로 근사)."""
    if ymd < "20190603":
        return 0.0030
    if ymd < "20210101":
        return 0.0025
    if ymd < "20230101":
        return 0.0023
    if ymd < "20240101":
        return 0.0020
    if ymd < "20250101":
        return 0.0018
    if ymd < "20260101":
        return 0.0015
    return 0.0020


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- 데이터 → 행렬
def load():
    px = C.krx_all()
    px = px[px.code.str.len() == 6]
    dates = sorted(px.date.unique())
    codes = sorted(px.code.unique())
    piv = lambda col: px.pivot(index="date", columns="code", values=col).reindex(index=dates, columns=codes)
    close, opn, chg = piv("close").astype("float64"), piv("open").astype("float64"), piv("chg").astype("float64")
    mcap, val, shares = piv("mcap").astype("float64"), piv("val").astype("float64"), piv("shares").astype("float64")
    last = px.drop_duplicates("code", keep="last").set_index("code")
    sect = piv("sect") if "sect" in px else None
    kospi = (piv("mkt") == "P") if "mkt" in px else pd.DataFrame(True, index=dates, columns=codes)
    # 일간 수익률(권리락·액면분할 반영: 등락률은 조정 기준가 대비)
    ret = (chg / 100.0)
    base = close / (1 + ret)
    gap = (opn / base - 1).where(opn > 0)          # 전일 기준가 → 오늘 시가
    intra = (close / opn - 1).where(opn > 0)        # 오늘 시가 → 종가
    hro = (piv("high") / opn).where(opn > 0) if "high" in px else None   # 오늘 고가 ÷ 시가(익절 지정가 체결 판단)
    lro = (piv("low") / opn).where(opn > 0) if "low" in px else None     # 오늘 저가 ÷ 시가(재매수 지정가 체결 판단)
    alive = close.notna() & (close > 0)
    flags = pd.DataFrame(False, index=dates, columns=codes)
    if sect is not None:
        flags = sect.apply(lambda c: c.astype(str).str.contains("관리|환기|SPAC", regex=True, na=False))
    common = (pd.Index(codes).str[-1] == "0") & (pd.Index(codes).str[0] != "9")   # 보통주만, 해외기업(9로 시작) 제외
    okname = ~last.reindex(codes)["name"].astype(str).str.contains(EXCL_NAME, regex=True).values
    m = dict(dates=dates, codes=codes, close=close, open=opn, ret=ret.fillna(0.0), gap=gap, intra=intra, mcap=mcap,
             val20=val.rolling(20, min_periods=10).mean(), shares=shares, alive=alive, flags=flags,
             static_ok=pd.Series(common & okname, index=codes), names=last.reindex(codes)["name"], kospi=kospi,
             val=val.astype("float32"), hro=hro, lro=lro)
    return m


RISK_Y = r"유상증자결정|전환사채권발행결정|신주인수권부사채권발행결정|교환사채권발행결정|감자결정"
RISK_FILTER = False


def risk_matrix(m):
    """종목 × 날짜: 최근 250거래일 안에 희석·감자 결정 공시가 있었으면 True (🟡)."""
    import glob
    fs = sorted(glob.glob(str(STORE / "disc" / "B_*.parquet")))
    if not fs:
        return pd.DataFrame(False, index=m["dates"], columns=m["codes"])
    b = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    b = b[b.report.str.contains(RISK_Y, regex=True)]
    b = b.drop_duplicates(["stock", "date"])
    dates = pd.Index(m["dates"])
    b["i"] = dates.searchsorted(b.date.astype(str).values, side="left")        # 공시 당일(장 마감 후 공시 포함) 이후 거래일부터
    b = b[b.i < len(dates)]
    ev = pd.DataFrame(0, index=range(len(dates)), columns=m["codes"], dtype="int8")
    for code, g in b.groupby("stock"):
        if code in ev.columns:
            ev.loc[g.i.values, code] = 1
    ev.index = dates
    r = ev.rolling(250, min_periods=1).max().astype(bool)
    log(f"위험 공시(🟡) {len(b)}건 · 종목 {b.stock.nunique()}개")
    return r


def fundamentals(m):
    """보고서별 TTM → 공시 다음 거래일부터 유효한 일별 행렬(종목 × 날짜)."""
    if not any((STORE / "fin" / n).exists() for n in ("multi.parquet", "fin.parquet", "bulk.parquet")):
        log("재무 데이터 없음 → 주가만 쓰는 전략(0)만 가능")
        empty = pd.DataFrame(np.nan, index=m["dates"], columns=m["codes"])
        return {k: empty for k in ["assets", "equity", "period", "rev", "op", "ni", "gp", "cfo"]}
    cc = C.corp_map()
    corp2code = {}
    for code, corp in cc.items():
        corp2code.setdefault(corp, code)
    frames = []
    mp = STORE / "fin" / "multi.parquet"
    fp = STORE / "fin" / "fin.parquet"
    mm = pd.read_parquet(mp) if mp.exists() else pd.DataFrame()
    ff = pd.read_parquet(fp) if fp.exists() else pd.DataFrame()
    bp = STORE / "fin" / "bulk.parquet"      # DART 일괄 파일(상장사 전체, 공시일 = 법정기한) — 우선순위 가장 낮음
    bb = pd.read_parquet(bp) if bp.exists() else pd.DataFrame()
    recs = []
    for src, df in (("m", mm), ("f", ff), ("z", bb)):
        if df.empty:
            continue
        df = df.copy()
        df["pref"] = (df["fs"] == "CFS").astype(int)
        df = df.sort_values("pref").drop_duplicates(["corp", "year", "rpt"], keep="last")
        df["src"] = src
        recs.append(df)
    if not recs:
        log("재무 데이터 없음 → 주가만 쓰는 전략(0)만 가능")
        empty = pd.DataFrame(np.nan, index=m["dates"], columns=m["codes"])
        return {k: empty for k in ["assets", "equity", "period", "rev", "op", "ni", "gp", "cfo"]}
    R = pd.concat(recs, ignore_index=True)
    # 같은 (회사, 연도, 보고서)에 요약(m)과 전체(f)가 있으면 합침: 전체 재무가 있으면 그 값 우선, 없는 항목은 요약에서
    cols = ["rev", "rev_p", "op", "op_p", "ni", "ni_p", "assets", "equity", "gp", "gp_p", "cfo", "cfo_p"]
    for c in cols:
        if c not in R:
            R[c] = np.nan
    R = R.sort_values("src")   # f < m → f가 먼저
    G = R.groupby(["corp", "year", "rpt"], as_index=False).agg({**{c: "first" for c in cols}, "rcept_no": "min"})
    G["filed"] = G["rcept_no"].astype(str).str[:8]
    fy = G[G.rpt == "11011"].set_index(["corp", "year"])
    out = []
    flows = ["rev", "op", "ni", "gp", "cfo"]
    for r in G.itertuples(index=False):
        if not isinstance(r.filed, str) or len(r.filed) != 8 or not r.filed.isdigit():
            continue
        rec = {"corp": r.corp, "filed": r.filed, "assets": r.assets, "equity": r.equity, "period": int(r.year) * 10 + {"11013": 1, "11012": 2, "11014": 3, "11011": 4}[r.rpt]}
        if r.rpt == "11011":
            for k in flows:
                rec[k] = getattr(r, k)
        else:
            key = (r.corp, r.year - 1)
            if key not in fy.index:
                continue
            f0 = fy.loc[key]
            for k in flows:
                cur, prev, base = getattr(r, k), getattr(r, k + "_p"), f0[k]
                rec[k] = base + cur - prev if pd.notna(cur) and pd.notna(prev) and pd.notna(base) else np.nan
        out.append(rec)
    T = pd.DataFrame(out)
    T["code"] = T.corp.map(corp2code)
    sc = T.corp.astype(str).str.startswith("S")                  # 회사코드 없는 상장폐지 종목(일괄 파일): S+종목코드
    T.loc[sc, "code"] = T.loc[sc, "corp"].str[1:]
    T = T.dropna(subset=["code"])
    T = T[T.code.isin(m["codes"])]
    # 같은 날 여러 보고서(정정 등)면 더 최근 기간을 씀
    T = T.sort_values(["code", "filed", "period"]).drop_duplicates(["code", "filed"], keep="last")
    dates = pd.Index(m["dates"])
    eff_idx = dates.searchsorted(T["filed"].values, side="right")      # 공시 다음 거래일부터
    T["eff"] = [dates[i] if i < len(dates) else None for i in eff_idx]
    T = T.dropna(subset=["eff"])
    # 더 이른 기간 보고서가 늦게 정정 공시되면 최신 기간을 덮어쓰지 않게: 기간이 뒤로 가는 행은 버림
    T = T.sort_values(["code", "eff"])
    T["maxp"] = T.groupby("code").period.cummax()
    T = T[T.period >= T.maxp]
    F = {}
    for k in ["assets", "equity", "period"] + flows:
        p = T.pivot_table(index="eff", columns="code", values=k, aggfunc="last")
        F[k] = p.reindex(index=dates, columns=m["codes"]).ffill(limit=400)
    log(f"재무: 보고서 {len(T)}건 · 종목 {T.code.nunique()}개 · GP 있음 {T.gp.notna().mean():.0%} · CFO 있음 {T.cfo.notna().mean():.0%}")
    return F


# ---------------------------------------------------------------- 신호
def rank(s: pd.Series, asc=True):
    return s.rank(ascending=asc, pct=True)


def factors(m, F, j: int, trade_ok=None, risk=None):
    """j번째 날 종가 기준 소형주(시총 하위 20%) 후보와 팩터 표. trade_ok: 다음 날 거래되는 종목(백테스트용)."""
    risk = RISK_FILTER if risk is None else risk
    mc = m["mcap"].iloc[j]
    ok = m["alive"].iloc[j] & m["static_ok"] & ~m["flags"].iloc[j] & (m["val20"].iloc[j] >= MIN_VAL) & (mc > 0)
    if trade_ok is not None:
        ok &= trade_ok                             # 리밸런싱 날 거래되는 종목만(정지 제외)
    if risk and "risk" in m:
        ok &= ~m["risk"].iloc[j]
    if MIN_CAP > 0:
        ok &= mc >= MIN_CAP
    if KOSPI_ONLY or MKT == "P":
        ok &= m["kospi"].iloc[j]
    elif MKT == "Q":
        ok &= ~m["kospi"].iloc[j]
    if MAX_CAP > 0:
        ok &= mc < MAX_CAP
    mc = mc[ok]
    if len(mc) < MIN_N:
        return None
    if TOPK:
        small = mc.nlargest(TOPK).index
    else:
        small = mc[(mc <= mc.quantile(SMALL_Q)) & ((mc > mc.quantile(CAP_LO)) if CAP_LO > 0 else True)].index
    g = lambda k: F[k].iloc[j].reindex(small)
    cap = mc.reindex(small)
    eq, ni, rev, cfo, gp, assets, op = g("equity"), g("ni"), g("rev"), g("cfo"), g("gp"), g("assets"), g("op")
    # 재무 단위 오류 방지: 자본·자산이 시총의 50배를 넘거나 자본 > 자산이면 버림
    bad = (eq > cap * 50) | (assets > cap * 200) | (eq > assets * 1.01)
    eq, ni, rev, cfo, gp, assets, op = (x.where(~bad) for x in (eq, ni, rev, cfo, gp, assets, op))
    sh, sh1 = m["shares"].iloc[j].reindex(small), m["shares"].iloc[max(0, j - 250)].reindex(small)
    if "cumidx" not in m:
        m["cumidx"] = (1 + m["ret"]).cumprod()
    cum = m["cumidx"]
    cj = lambda a: cum.iloc[max(0, j - a)].reindex(small)
    liab = (assets - eq).clip(lower=0)
    return pd.DataFrame({
        "op": op, "rev": rev, "liab": liab,
        "ey": op / (cap + liab), "roc": (op / assets).where(assets > 0), "roe": (ni / eq).where(eq > 0),
        "roa": (ni / assets).where(assets > 0), "opm": (op / rev).where(rev > 0), "debt": (liab / eq).where(eq > 0),
        "mom12_1": cj(21) / cj(252) - 1, "mom6_1": cj(21) / cj(126) - 1, "mom3": cum.iloc[j].reindex(small) / cj(63) - 1,
        "cap": cap, "eq": eq, "ni": ni, "cfo": cfo,
        "pbr": (cap / eq).where(eq > 0), "per": (cap / ni).where(ni > 0), "psr": (cap / rev).where(rev > 0),
        "pcr": (cap / cfo).where(cfo > 0), "gpa": (gp / assets).where(assets > 0),
        "fscore": (ni > 0).astype(int) + (cfo > 0).astype(int) + (sh <= sh1 * 1.001).astype(int),
        "mom": cum.iloc[j].reindex(small) / cum.iloc[max(0, j - 250)].reindex(small) - 1,   # 12개월 수익률(조정)
    })


def score(X: pd.DataFrame, strat: int) -> pd.Series:
    """낮을수록 좋은 점수(NaN = 대상 아님)."""
    cap, eq, ni, cfo = X["cap"], X["eq"], X["ni"], X["cfo"]          # X.eq 는 DataFrame 메서드라 [] 로
    pbr, per, psr, pcr, gpa, fscore, mom = (X[k] for k in ("pbr", "per", "psr", "pcr", "gpa", "fscore", "mom"))
    if strat == 12:                                          # 초소형주 + 흑자 + 자본잠식 아님
        return rank(cap).where((ni > 0) & (eq > 0))
    if strat == 11:                                          # 저PBR + 흑자(최근 4분기 순이익 > 0)
        return rank(pbr).where(ni > 0)
    if 21 <= strat <= 30:
        return app_score(X, strat)
    if strat == 13:                                          # 책의 신F-스코어: PBR 하위 20% 중 F 3점, PBR 낮은 순
        return rank(pbr).where((fscore == 3) & cfo.notna() & (pbr <= pbr.quantile(0.2)))
    if strat == 0:
        return rank(cap)                                     # 시가총액 가장 작은 순
    if strat == 1:
        return rank(pbr)
    if strat == 2:
        return (rank(per) + rank(pbr) + rank(pcr)).where(per.notna() & pbr.notna() & pcr.notna())
    if strat == 3:
        return (rank(per) + rank(pbr) + rank(psr) + rank(pcr)).where(per.notna() & pbr.notna() & psr.notna() & pcr.notna())
    if strat == 4:
        return (rank(pbr) + rank(gpa, asc=False)).where(pbr.notna() & gpa.notna())
    if strat == 5:
        return rank(pbr).where((fscore == 3) & cfo.notna())
    if strat == 6:
        return rank(gpa, asc=False).where((fscore == 3) & cfo.notna())
    if strat == 7:
        v = rank(per) + rank(pbr) + rank(psr) + rank(pcr)
        return (rank(v) + rank(gpa, asc=False) + rank(mom, asc=False)).where(v.notna() & gpa.notna() & mom.notna())
    raise ValueError(strat)


def _pr(x, hi=True):
    return x.rank(pct=True, ascending=hi) * 100


def app_score(X: pd.DataFrame, strat: int) -> pd.Series:
    """앱 목록 탭(pipeline/factors.py)과 같은 정의. 낮을수록 좋은 점수."""
    cap = X["cap"]
    ep, bp, sp = X["ni"] / cap, X["eq"].where(X["eq"] > 0) / cap, X["rev"].where(X["rev"] > 0) / cap
    vp = pd.concat([_pr(ep), _pr(bp), _pr(sp), _pr(X["ey"])], axis=1)
    v = vp.mean(axis=1).where(vp.notna().sum(axis=1) >= 3)
    qp = pd.concat([_pr(X["roe"]), _pr(X["roa"]), _pr(X["opm"]), _pr(X["debt"], False)], axis=1)
    q = qp.mean(axis=1).where(qp.notna().sum(axis=1) >= 3)
    mp = pd.concat([_pr(X["mom12_1"]), _pr(X["mom6_1"]), _pr(X["mom3"])], axis=1)
    mo = mp.mean(axis=1).where(mp.notna().sum(axis=1) >= 2)
    if strat == 21:                                          # 종합
        return -pd.concat([v, q, mo], axis=1).mean(axis=1).where(v.notna() & q.notna() & mo.notna())
    if strat == 22:
        return -v
    if strat == 23:
        return -q
    if strat == 24:
        return -mo
    if strat == 25:                                          # 마법공식: 이익수익률 + 자본수익률
        ok = (X["op"] > 0) & X["ey"].notna() & (X["roc"] > 0)
        return (X["ey"].where(ok).rank(ascending=False) + X["roc"].where(ok).rank(ascending=False))
    if strat == 26:                                          # 대형 모멘텀: 12-1개월
        return -X["mom12_1"]
    if strat == 27:                                          # 대형 종합: 가치(PER·이익수익률)+질(ROA·ROE)+모멘텀(12-1·6-1)
        p = pd.concat([_pr(ep.where(X["ni"] > 0)), _pr(X["ey"]), _pr(X["roa"]), _pr(X["roe"]), _pr(X["mom12_1"]), _pr(X["mom6_1"])], axis=1)
        return -p.mean(axis=1).where(p.notna().sum(axis=1) >= 4)
    if strat == 28:                                          # 대형 마법공식: 이익수익률 + ROA(흑자만)
        ok = (X["ni"] > 0) & X["ey"].notna() & X["roa"].notna()
        return X["ey"].where(ok).rank(ascending=False) + X["roa"].where(ok).rank(ascending=False)
    if strat == 29:                                          # 시총 상위
        return -cap
    if strat == 30:                                          # 동일비중 전체(비교 기준)
        return pd.Series(0.0, index=X.index)
    raise ValueError(strat)


def picks(m, F, i: int, strat: int, n: int):
    """i번째 날의 '전 거래일 종가' 기준 종목 선택."""
    if SEASON and "05" <= m["dates"][i][4:6] <= "10":
        return []                                            # 쉬는 구간: 현금
    X = factors(m, F, i - 1, trade_ok=m["alive"].iloc[i])
    if X is None:
        return []
    return list(score(X, strat).dropna().sort_values().index[:n])


NAMES = {21: "종합", 22: "밸류", 23: "퀄리티", 24: "모멘텀", 25: "마법공식", 26: "대형 모멘텀", 27: "대형 종합",
         28: "대형 마법공식", 29: "시총 상위", 30: "전체 동일비중", 13: "저PBR20%+F3(책)", 0: "초소형주(시총 하위)", 12: "초소형주+흑자", 11: "저PBR+흑자", 1: "소형주 저PBR", 2: "파마+LSV 콤보", 3: "슈퍼가치", 4: "신마법공식 2.0", 5: "F-스코어", 6: "슈퍼퀄리티", 7: "짬뽕"}
NEEDS_FULL = {2, 3, 5, 6, 7}           # 영업현금흐름 필요
NEEDS_GP = {4, 6, 7}


def reb_days(dates, freq):
    idx = []
    prev = None
    for i, d in enumerate(dates):
        if d < START:
            continue
        y, mo = d[:4], d[4:6]
        if freq == "D":
            key = d
        elif freq == "W":
            key = pd.Timestamp(d).isocalendar()[:2]
        elif freq == "M":
            key = (y, mo)
        elif freq == "Q":
            key = (y, mo) if mo in ("04", "06", "09", "12") else prev
        elif freq == "N":                                   # 11월 매수 → 5월 매도(중간 교체 없음)
            key = (y, mo) if mo in ("11", "05") else prev
        elif freq == "S":                                   # 계절성: 11월 매수, 2월 교체, 5월 매도
            key = (y, mo) if mo in ("11", "02", "05") else prev
        elif freq == "J":                                   # 연 1회 7월(강환국 책 방식)
            key = (y, mo) if mo == "07" else prev
        elif freq == "Y":
            key = (y, mo) if mo == "04" else prev
        if key != prev and key is not None:
            idx.append(i)
        prev = key
    return idx


def simulate(m, F, strat, freq, n, cost=True, *, close_tp=0, close_sl=0, targets=None, red=False,
             rebalance_days=None, stop=None, winter=False, trace=None):
    """trace=[] 를 주면 날마다 (날짜, {종목: (금액, 산 가격 대비 배수)}, 현금)을 쌓는다(모의투자 화면용)."""
    dates = m["dates"]
    rd = reb_days(dates, freq) if rebalance_days is None else rebalance_days
    if not rd:
        return None
    start = rd[0]
    rset = set(rd)
    gap, intra, ret = m["gap"].values, m["intra"].values, m["ret"].values
    alive = m["alive"].values
    col = {c: k for k, c in enumerate(m["codes"])}
    w = {}                     # 종목 → 금액(계좌 1 기준)
    g = {}                     # 종목 → 산 가격 대비 배수(익절 판단)
    hro = m["hro"].values if TP and m.get("hro") is not None else None
    ranked, sold, pend = [], set(), []
    lro = m["lro"].values if hro is not None and RB else None
    watch = {}                 # 익절한 종목 → [판 가격 대비 배수, 판 돈]
    nrb = 0
    restricted = m["listing_state"] if red else None
    tradable = m["tradable"] if red or winter else None
    pending_exit = set()
    ntp = 0
    cash = 1.0
    eq = []
    traded = 0.0
    costpaid = 0.0
    nhold = []
    inv = []                   # 주식 비중(현금 효과 구분용)
    stop = len(dates) if stop is None else stop
    for i in range(start, stop):
        d = dates[i]
        # 오늘 시가까지: 보유 종목에 갭 적용(상장폐지·정지면 그대로)
        for c in list(w):
            k = col[c]
            if alive[i, k] and not np.isnan(gap[i, k]):
                w[c] *= 1 + gap[i, k]
                if c in g:
                    g[c] *= 1 + gap[i, k]
        for c in watch:
            k = col[c]
            if alive[i, k] and not np.isnan(gap[i, k]):
                watch[c][0] *= 1 + gap[i, k]
        if red:
            pending_exit.update(c for c in w if restricted[i, col[c]])
        if winter and "05" <= d[4:6] <= "10":
            pending_exit.update(w)  # 5월 첫 시가부터 매도, 정지분은 거래 재개까지 계속 보유
        exited_today = set()
        for c in tuple(pending_exit):
            k = col[c]
            if not alive[i, k] or np.isnan(intra[i, k]) or (tradable is not None and not tradable[i, k]):
                continue
            equity = cash + sum(w.values())
            value = w.pop(c)
            fee = value * (COMM + SLIP + sell_tax(d)) if cost else 0
            cash += value - fee
            traded += value / equity / 2
            costpaid += fee / equity
            g.pop(c)
            pending_exit.remove(c)
            exited_today.add(c)
            ntp += 1
        if i in rset:
            sold, pend, watch = set(), [], {}
            if hro is not None:
                ranked = picks(m, F, i, strat, n * 3)
            tgt = targets[i][:n] if targets is not None else picks(m, F, i, strat, n)
            if winter and "05" <= d[4:6] <= "10":
                tgt = []
            total = cash + sum(w.values())
            tw = {c: total / len(tgt) for c in tgt} if tgt else {}
            if red:
                frozen = {c for c in w if not tradable[i, col[c]]}
                pending_exit.update(frozen.difference(tgt))
                available = total - sum(w[c] for c in frozen)
                tw = {c: available / n for c in tgt if tradable[i, col[c]]}
                tw.update({c:w[c] for c in frozen})
            for c in exited_today:
                tw.pop(c, None)  # 매도한 몫은 현금으로 보유
            for c in pending_exit:
                tw[c] = w[c]
            if pending_exit and not red:
                available = total - sum(w[c] for c in pending_exit)
                wanted = sum(v for c, v in tw.items() if c not in pending_exit)
                if wanted > available and wanted > 0:
                    tw.update({c: v * available / wanted for c, v in tw.items() if c not in pending_exit})
            tax = sell_tax(d)
            if red and cost:
                # Reserve the actual fees before sizing buys; frozen shares cannot fund them.
                sells = sum(max(0, v - tw.get(c, 0)) for c,v in w.items())
                purchases = sum(max(0, v - w.get(c, 0)) for c,v in tw.items())
                available = cash + sells * (1 - COMM - SLIP - tax)
                if purchases:
                    scale = min(1, max(0, available) / (purchases * (1 + COMM + SLIP)))
                    for c in tw:
                        cur = w.get(c, 0)
                        if tw[c] > cur:
                            tw[c] = cur + (tw[c] - cur) * scale
            tr0, cp0 = 0.0, 0.0
            for c in set(w) | set(tw):
                cur, new = w.get(c, 0.0), tw.get(c, 0.0)
                delta = new - cur
                if abs(delta) < 1e-12:
                    continue
                tr0 += abs(delta)
                if cost:
                    fee = abs(delta) * (COMM + SLIP) + (abs(delta) * tax if delta < 0 else 0.0)
                    cp0 += fee
                    cash -= fee
                cash -= delta
                if new > 0:
                    if c not in w:
                        g[c] = 1.0
                    elif (close_tp or close_sl) and delta > 0:
                        g[c] = new / (cur / g[c] + delta)
                    w[c] = new
                else:
                    w.pop(c, None)
                    g.pop(c, None)
            traded += tr0 / total / 2          # 회전율: 한쪽(매수 또는 매도) 기준, 계좌 대비
            costpaid += cp0 / total
            # 비용 차감으로 생긴 음수 현금은 비중을 살짝 줄여 맞춤
            if cash < 0 and w:
                s = sum(w.values())
                for c in w:
                    w[c] *= (s + cash) / s
                cash = 0.0
        if hro is not None:
            tax = sell_tax(d)
            # 어제 익절한 돈으로 오늘 시가에 다음 순위 종목 매수
            if pend and TP_REFILL:
                for c in ranked:
                    if not pend:
                        break
                    k = col[c]
                    if c in w or c in sold or not alive[i, k] or np.isnan(intra[i, k]):
                        continue
                    amt = min(pend.pop(), cash)
                    fee = amt * (COMM + SLIP) if cost else 0.0
                    w[c], g[c] = amt - fee, 1.0
                    cash -= amt
                    costpaid += fee
                    traded += amt
            pend = []
            # 재매수: 판 가격 × RB 까지 내려오면(시가가 이미 아래면 시가에, 아니면 저가가 닿으면 목표가에)
            if lro is not None:
                for c in list(watch):
                    k = col[c]
                    rel, amt = watch[c]
                    if not alive[i, k] or np.isnan(lro[i, k]) or c in w:
                        continue
                    if rel <= RB:
                        px_mul = 1.0                              # 시가 매수
                    elif rel * lro[i, k] <= RB * 0.997:
                        px_mul = RB / rel                         # 목표가 매수(시가 대비)
                    else:
                        continue
                    amt = min(amt, cash)
                    if amt <= 0:
                        continue
                    fee = amt * COMM if cost else 0.0             # 지정가라 슬리피지 없음
                    w[c] = (amt - fee) / px_mul                   # 시가 기준 금액으로 환산(장중 더 싸게 산 만큼)
                    g[c] = 1.0 / px_mul                           # 산 가격 대비 지금(시가)
                    cash -= amt
                    costpaid += fee
                    watch.pop(c)
                    nrb += 1
            # 익절: 시가가 이미 목표 이상이면 시가에, 아니면 고가가 목표를 넘으면 목표가에 매도(지정가라 슬리피지 없음)
            for c in list(w):
                k = col[c]
                if not alive[i, k] or c not in g or np.isnan(hro[i, k]):
                    continue
                tgt_mul = 1 + TP
                if g[c] >= tgt_mul:
                    val, rel0 = w[c], 1.0                     # 시가에 매도 → 지금(시가) = 판 가격
                elif g[c] * hro[i, k] >= tgt_mul * 1.003:     # 목표가에 '닿기만' 한 경우는 못 팔았다고 봄
                    val, rel0 = w[c] * tgt_mul / g[c], g[c] / tgt_mul   # 시가는 판 가격보다 낮음
                else:
                    continue
                fee = val * (COMM + tax) if cost else 0.0
                cash += val - fee
                costpaid += fee
                traded += val
                w.pop(c)
                g.pop(c)
                sold.add(c)
                pend.append(val - fee)
                if lro is not None:
                    watch[c] = [rel0, val - fee]
                ntp += 1
        # 시가 → 종가
        for c in list(w):
            k = col[c]
            if alive[i, k]:
                x = intra[i, k] if not np.isnan(intra[i, k]) else 0.0
                w[c] *= 1 + x
                if c in g:
                    g[c] *= 1 + x
                    if close_tp and not np.isnan(intra[i, k]) and g[c] >= 1 + close_tp - 1e-12:
                        pending_exit.add(c)
                    if close_sl and not np.isnan(intra[i, k]) and g[c] <= 1 - close_sl + 1e-12:
                        pending_exit.add(c)      # 종가 손절: 익절과 같이 다음 거래 가능한 시가에 매도
        for c in list(watch):
            k = col[c]
            if alive[i, k] and not np.isnan(intra[i, k]):
                watch[c][0] *= 1 + intra[i, k]
            elif _gone(alive, i, k):
                watch.pop(c)
            elif _gone(alive, i, k):
                cash += w.pop(c)              # 상장폐지: 마지막 거래 가격(정리매매 포함)으로 현금화
                g.pop(c, None)
        eq.append(cash + sum(w.values()))
        inv.append(sum(w.values()) / max(eq[-1], 1e-12))
        nhold.append(len(w))
        if trace is not None:
            trace.append((d, {c: (w[c], g.get(c, 1.0)) for c in w}, cash))
    e = pd.Series(eq, index=pd.to_datetime(dates[start:stop]))
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    cagr = e.iloc[-1] ** (1 / yrs) - 1
    mdd = (e / e.cummax() - 1).min()
    yearly = e.resample("YE").last().pct_change()
    yearly.iloc[0] = e.resample("YE").last().iloc[0] / 1.0 - 1
    return {"cagr": cagr, "mdd": mdd, "turnover": traded / yrs, "cost": costpaid / yrs, "final": e.iloc[-1],
            "yearly": {str(k.year): round(float(v) * 100, 1) for k, v in yearly.items()},
            "hold": float(np.mean(nhold)), "curve": e, "tp": ntp / yrs, "rb": nrb / yrs,
            "invested": float(np.mean(inv)) if inv else 1.0}


def _gone(alive, i, k):
    return not alive[i:, k].any()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--strats", default="1,2,3,4,5,6,7")
    ap.add_argument("--freqs", default="Y,Q,M,W,D")
    ap.add_argument("--ns", default="10,20,30")
    a = ap.parse_args()
    t = time.time()
    m = load()
    m["cumidx"] = (1 + m["ret"]).cumprod()
    log(f"시세 {len(m['dates'])}일 × {len(m['codes'])}종목 ({time.time() - t:.0f}초)")
    F = fundamentals(m)
    has_cfo = F["cfo"].notna().any().any()
    has_gp = F["gp"].notna().any().any()
    rows = []
    freqs = ["Q"] if a.quick else a.freqs.split(",")
    for s in map(int, a.strats.split(",")):
        if (s in NEEDS_FULL and not has_cfo) or (s in NEEDS_GP and not has_gp):
            log(f"{NAMES[s]}: 영업현금흐름·매출총이익 데이터가 아직 없어 건너뜀")
            continue
        for f in freqs:
            for n in map(int, a.ns.split(",")):
                r = simulate(m, F, s, f, n)
                if r is None:
                    continue
                rows.append({"strat": s, "name": NAMES[s], "freq": f, "n": n, **{k: v for k, v in r.items() if k != "curve"}})
                log(f"{NAMES[s]:10s} {f} {n:2d}종목: 연 {r['cagr']*100:5.1f}% · 낙폭 {r['mdd']*100:5.1f}% · 회전 {r['turnover']:.1f}배/년 · 비용 {r['cost']*100:.1f}%/년")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"made": dt.date.today().isoformat(), "rows": rows}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
