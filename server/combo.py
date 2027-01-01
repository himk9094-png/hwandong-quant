#!/usr/bin/env python3
"""Combo bot (KR only): KODEX semiconductor day/night 30 + 20 beaten-down quality small caps 30 + cash 40.

Every order goes into an opening or closing single-price auction, so a fill is the official open/close price.
It keeps its own ledger and never sells more than it bought itself: your own shares are left alone.

  hq combo status          ledger, positions, pending orders
  hq combo paper 10000000  start PAPER trading with this much money (nothing is sent)
  hq combo live            start REAL trading with the cash in the Toss account (asks to type LIVE)
                           deposits and money from shares you sell yourself are picked up automatically
  hq combo live 3000000    the same, but never use more than this much money
  hq combo off | on        pause / resume (paused = no orders at all, positions stay)
  hq combo exit            sell everything this bot bought at the next auctions, then stop
  hq combo fix 005930 12   set how many shares of a stock belong to this bot (after a split, or an order it lost track of)
  hq combo open | close    run by the timers (08:36 and 15:21 KST)
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import sys
import tempfile
import time
import urllib.request

try:
    import toss as T
except ImportError:
    from server import toss as T

STATE = f"{T.D}/combo.json"
URL = os.environ.get("HQ_COMBO_URL", f"https://api.github.com/repos/{T.REPO}/contents/server/combo_now.json?ref=main")
B, TAG = "091160", "hqc"                                    # KODEX 반도체, 주문표 머리말
W = {"B": .3, "Q": .3, "C": .4}                             # 반도체 낮밤, 강화 퀄리티, 늘 현금(2027-01-01 주인 결정)
N, TP, FEE, TAX = 20, 1.20, .00015, .002                     # TAX는 모의 체결에서만(소형주). 체결가는 시가·종가 그대로 본다
NAME = {B: "KODEX반도체"}
FINAL = {"FILLED", "CANCELED", "CANCELLED", "REPLACED", "REJECTED", "EXPIRED"}
MAX_SLIP = .0005
MAX_ORDER = 99_000_000                                       # 1억원 이상은 토스가 따로 확인을 요구한다
won = lambda v: f"{v:,.0f}원"


# ------------------------------------------------------------------ 장부
def fresh(mode="off", budget=0) -> dict:
    return {"v": 1, "mode": mode, "paused": False, "exit": False, "budget": budget, "cash": {s: budget * w for s, w in W.items()},
            "pos": {s: {} for s in W}, "pending": {}, "done": [], "month": None, "q_day": None, "targets": [], "sold": [],
            "names": {}, "miss": {}, "log": []}


def load() -> dict:
    try:
        with open(STATE, encoding="utf-8") as f:
            c = json.load(f)
    except FileNotFoundError:
        return fresh()
    if set(c["cash"]) != set(W):                             # 비중이 다른 옛 장부
        if c["mode"] == "live":
            sys.exit("This ledger was made with another mix. Nothing was sent.")
        return fresh(c["mode"], c["budget"])
    return c


def save(c: dict):
    os.makedirs(T.D, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=T.D)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(c, f, indent=1, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, STATE)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def nm(c, sym):
    return NAME.get(sym) or c["names"].get(sym, sym)


def qty(c, s, sym):
    return c["pos"][s].get(sym, {}).get("q", 0)


def waiting(c, sym):
    return any(p["sym"] == sym for p in c["pending"].values())


def value(c, s, px):
    return c["cash"][s] + sum(x["q"] * (px.get(sym) or x["avg"]) for sym, x in c["pos"][s].items())


def apply(c, p, q, amount, cost):
    """체결된 만큼만 장부에 적는다."""
    s, sym, pos = p["s"], p["sym"], c["pos"][p["s"]]
    if p["side"] == "BUY":
        c["cash"][s] -= amount + cost
        x = pos.setdefault(sym, {"q": 0, "avg": 0.0})
        x["avg"] = (x["avg"] * x["q"] + amount) / (x["q"] + q)
        x["q"] += q
    else:
        c["cash"][s] += amount - cost
        x = pos.get(sym, {"q": 0})
        x["q"] -= q
        if x["q"] <= 0:
            pos.pop(sym, None)


# ------------------------------------------------------------------ 토스에서 읽기
def session() -> dict | None:
    """오늘 정규장 시각과 직전 거래일. 휴장이거나 못 읽으면 None."""
    today = f"{T.now_kst():%Y-%m-%d}"
    code, j = T.call("GET", "/api/v1/market-calendar/KR", params={"date": today})
    r = (j.get("result") or {}) if code == 200 else {}
    t = r.get("today") or {}
    h = (t.get("integrated") or {}).get("regularMarket") or {}
    x = {k: T.when(h.get(f)) for k, f in (("start", "startTime"), ("auction", "singlePriceAuctionStartTime"), ("end", "endTime"))}
    x["prev"] = (r.get("previousBusinessDay") or {}).get("date")
    return x if t.get("date") == today and all(x.values()) else None


def prices(syms) -> dict:
    syms, out = sorted(set(syms)), {}
    for i in range(0, len(syms), 100):
        code, j = T.call("GET", "/api/v1/prices", params={"symbols": ",".join(syms[i:i + 100])})
        if code == 200:
            out.update({x["symbol"]: T.num(x.get("lastPrice")) for x in j.get("result") or [] if T.num(x.get("lastPrice")) > 0})
    return out


def read_signal() -> dict | None:
    try:
        tok = open(f"{T.D}/token").read().strip()
    except OSError:
        tok = ""
    for auth in ([True] if tok else []) + [False]:
        h = {"User-Agent": "hq-combo/1.0", "Accept": "application/vnd.github.raw"}
        if auth:
            h["Authorization"] = "Bearer " + tok
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{URL}&t={int(time.time())}", headers=h), timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            T.log(f"(combo signal failed: {type(e).__name__})")
    return None


def signal(prev: str, until) -> dict | None:
    """전 거래일 종가로 오늘 만든 신호만 쓴다. 없으면 until까지 기다린다."""
    while True:
        j = read_signal()
        if (j and j.get("v") == 1 and j.get("sig") == prev and str(j.get("made", ""))[:10] == f"{T.now_kst():%Y-%m-%d}"
                and isinstance(j.get("go"), bool) and isinstance(j.get("list"), list)):
            return j
        if T.now_kst() >= until:
            return None
        time.sleep(60)


# ------------------------------------------------------------------ 주문과 체결
def find(acct_cfg, p, known) -> tuple[bool, dict | None]:
    """응답을 못 받은 주문을 주문 내역에서 찾는다 → (내역을 다 읽었나, 주문)."""
    rows = []
    for st in ("OPEN", "CLOSED"):
        x = T.orders(acct_cfg, st, p["sym"], p["day"])
        if x is None:
            return False, None
        rows += x
    t0 = T.when(p["at"]) - dt.timedelta(seconds=60)
    hit = [o for o in rows if o.get("orderId") not in known and o.get("side") == p["side"] and T.num(o.get("quantity")) == p["q"]
           and T.when(o.get("orderedAt")) and t0 <= T.when(o["orderedAt"]) <= t0 + dt.timedelta(minutes=5)]
    return len(hit) < 2, hit[0] if len(hit) == 1 else None


def done(c, cid, note, notes):
    del c["pending"][cid]
    c["done"] = (c["done"] + [cid])[-300:]
    if note:
        notes.append(note)


def stuck(c, p, label, now, notes):
    """사흘 넘게 끝을 모르는 주문이 있으면 더 사고팔지 않고 멈춘다."""
    if now - T.when(p["at"]) > dt.timedelta(days=3):
        c["paused"] = True
        notes.append(f"{label}: 사흘째 끝을 확인 못 해 봇을 멈춤. 토스 앱에서 주식 수를 보고 hq combo fix {p['sym']} 수량, hq combo on")


def slipped(c, p, px, notes):
    """실제 체결가가 그날 시가·종가에서 얼마나 밀렸나(+면 손해). 반도체가 평균 0.05%를 넘으면 그 몫을 멈춘다."""
    ref = T.day_price(p["sym"], p["day"], "openPrice" if p["phase"] == "o" else "closePrice")
    if not ref:
        return
    c["slip"] = (c.get("slip", []) + [[p["day"], p["sym"], p["phase"], round((px / ref - 1) * (1 if p["side"] == "BUY" else -1), 6)]])[-400:]
    x = [r[3] for r in c["slip"] if r[1] == B][-20:]
    if p["sym"] == B and len(x) == 20 and sum(x) / 20 > MAX_SLIP and not c.get("b_off"):
        c["b_off"] = True
        notes.append(f"반도체 체결이 최근 20번 평균 {sum(x) / 20:.3%} 밀려 낮밤 매매를 멈춤. 다시 켜기: hq combo on")


def same(a, b):
    return .68 < a / b < 1.32


def guard(c, px, notes):
    """지난번 본 값에서 하루 가격제한폭보다 크게 달라졌으면 액면분할·감자로 보고 그 종목은 건드리지 않는다."""
    for s in W:
        for sym, x in c["pos"][s].items():
            p, last = px.get(sym), x.get("last")
            if not p or x.get("stop"):
                continue
            if last and not same(p, last):
                x["stop"] = True
                notes.append(f"{nm(c, sym)}: 가격이 {last:,.0f}원에서 {p:,.0f}원으로 뛰어 그대로 둠(액면분할·감자?). 주식 수를 보고 hq combo fix {sym} 수량")
                continue
            x["last"] = p


def settle(c, notes):
    """끝난 주문을 장부에 옮긴다. 아직 안 끝난 주문은 그대로 둔다."""
    now, tc = T.now_kst(), T.cfg()
    for cid, p in list(c["pending"].items()):
        buy, label = p["side"] == "BUY", f"{nm(c, p['sym'])} {p['q']}주"
        if c["mode"] == "paper":
            ready = T.when(p["day"] + ("T09:01:00+09:00" if p["phase"] == "o" else "T15:31:00+09:00"))
            px = T.day_price(p["sym"], p["day"], "openPrice" if p["phase"] == "o" else "closePrice") if now >= ready else None
            if px is None:
                if (now - ready).days >= 7:
                    done(c, cid, f"{label}: 시세를 못 받아 없던 일로 함", notes)
                continue
            if (buy and px > p["lim"]) or (not buy and px < p["lim"]):
                done(c, cid, f"{label} {'매수' if buy else '매도'} 안 됨(가격이 벗어남)", notes)
                continue
            q, amount = p["q"], px * p["q"]
            cost = amount * (FEE + (TAX if p["s"] == "Q" and not buy else 0))
        else:
            if not p.get("oid"):
                ok, o = find(tc, p, {x.get("oid") for x in c["pending"].values()} | set(c.get("oids", [])))
                if not o:
                    if ok:
                        if now - T.when(p["at"]) > dt.timedelta(minutes=30):   # 내역에 늦게 뜰 수 있어 바로 지우지 않는다
                            done(c, cid, f"{label}: 접수되지 않은 주문이라 지움", notes)
                    else:
                        stuck(c, p, label, now, notes)
                    continue
                p["oid"] = o["orderId"]
            code, j = T.call("GET", f"/api/v1/orders/{p['oid']}", acct=T.account(tc))
            o = j.get("result") or {}
            if code != 200 or o.get("status") not in FINAL:
                stuck(c, p, label, now, notes)
                continue
            e = o.get("execution") or {}
            q, amount = int(T.num(e.get("filledQuantity"))), T.num(e.get("filledAmount"))
            cost, px = T.num(e.get("commission")) + T.num(e.get("tax")), T.num(e.get("averageFilledPrice"))
            c["oids"] = (c.get("oids", []) + [p["oid"]])[-300:]
            if not buy and q > 0:
                c["sales"] = (c.get("sales", []) + [[p["day"], amount - cost]])[-60:]
            if q > 0 and px > 0:
                slipped(c, p, px, notes)
            if q <= 0 or amount <= 0:
                done(c, cid, f"{label} {'매수' if buy else '매도'} 안 됨({o.get('status')})", notes)
                continue
        avg = c["pos"][p["s"]].get(p["sym"], {}).get("avg", 0)
        apply(c, p, q, amount, cost)
        gain = f" ({(amount - cost) / q / avg * 100 - 100:+.1f}%)" if not buy and avg else ""
        done(c, cid, f"{'샀음' if buy else '팔았음'} {nm(c, p['sym'])} {q}주 {px:,.0f}원{gain}", notes)
    save(c)


def reconcile(c, hs, frozen, px, notes):
    """주인이 봇 몫까지 직접 팔았으면 장부를 줄인다. 조회가 잠깐 틀린 것일 수 있어 다른 날 또 확인됐을 때만."""
    if c["mode"] != "live":
        return
    today, miss = f"{T.now_kst():%Y-%m-%d}", {}
    for s in W:
        for sym, x in list(c["pos"][s].items()):
            have = int(T.num((hs.get(sym) or {}).get("quantity")))
            if x.get("stop") or s == "Q" and (frozen is None or sym in frozen):    # 분할·감자 중에는 주식이 잠깐 안 보일 수 있다
                continue
            if have >= x["q"] or waiting(c, sym):
                continue
            first = c["miss"].get(sym, today)
            if first == today:
                miss[sym] = first
                notes.append(f"{nm(c, sym)}: 봇이 산 {x['q']}주 중 {have}주만 남아 있음")
                continue
            if c.get("auto"):                                # 판 돈은 sync_cash가 더하므로 넣은 돈이 두 번 늘지 않게 뺀다
                c["budget"] -= (x["q"] - have) * (px.get(sym) or x["avg"])
            x["q"] = have
            if have <= 0:
                del c["pos"][s][sym]
            notes.append(f"{nm(c, sym)}: 직접 파신 것으로 보고 봇 장부를 {have}주로 맞춤")
    c["miss"] = miss


def sync_cash(c, notes):
    """계좌의 원화 현금을 장부에 맞춘다: 입금한 돈, 주인이 직접 판 돈, 출금, 직접 산 돈. 현금 몫에 넣고 월초에 비중대로 나눈다."""
    if c["mode"] != "live" or not c.get("auto") or c["pending"] or c["miss"]:   # 안 끝난 주문이나 확인 중인 종목이 있으면 금액이 틀린다
        return
    cash = T.krw_cash(T.account(T.cfg()))
    if cash is None:
        notes.append("계좌 현금을 못 읽어 금액은 그대로 둠")
        return
    diff = cash - sum(c["cash"].values())
    if diff < 0 and not c.get("reuse"):                      # 며칠 전 판 돈이 아직 현금으로 안 잡힌 것일 수 있다
        today = T.now_kst().date()
        if -diff <= 1.01 * sum(a for d, a in c.get("sales", []) if (today - dt.date.fromisoformat(d)).days <= 5):
            return
    c["cash"]["C"] += diff
    c["budget"] += diff
    if abs(diff) >= 10_000:
        notes.append(f"계좌 현금이 {won(abs(diff))} {'늘어' if diff > 0 else '줄어'} 반영함. 비중은 다음 월초에 다시 나눔")


def learn_reuse(c):
    """오늘 아침 판 돈이 오후에 주문 가능 현금으로 잡혀 있는지 보고 적어 둔다(토스 문서에 없다)."""
    sold = sum(a for d, a in c.get("sales", []) if d == f"{T.now_kst():%Y-%m-%d}")
    if c["mode"] != "live" or not c.get("auto") or c["pending"] or c["miss"] or sold <= 0:
        return
    cash = T.krw_cash(T.account(T.cfg()))
    if cash is None:
        return
    diff = cash - sum(c["cash"].values())
    if abs(diff) < .02 * sold:
        c["reuse"] = True
    elif diff < -.5 * sold:
        c["reuse"] = False


def submit(c, orders, phase, hs, notes):
    """(몫, 종목, 방향, 수량, 기준가, 이유) 목록을 보낸다. 팔 것을 먼저, 살 것은 남은 현금 안에서만."""
    live, now = c["mode"] == "live", T.now_kst()
    acct = T.account(T.cfg()) if live else None
    held = sum(p["q"] * p["lim"] for p in c["pending"].values() if p["side"] == "BUY")
    cash = sum(c["cash"].values()) - held
    if live and any(o[2] == "BUY" for o in orders):
        cash = min(cash, T.krw_cash(acct) or 0)
    for s, sym, side, q, ref, why in sorted(orders, key=lambda o: o[2] == "BUY"):
        cid = f"{TAG}{phase}{side[0]}{sym}{now:%y%m%d}"
        if cid in c["pending"] or cid in c["done"] or waiting(c, sym) or ref <= 0:
            continue
        if sym in T.NEVER_SELL:
            continue
        up = side == "BUY"
        t = T.tick(ref * (1.03 if up else .97))
        lim = T.up_tick(ref * 1.03) if up else int(ref * .97 // t * t)
        if up:
            q = min(q, int(max(0, cash) / (1 + FEE) // lim))
        else:
            q = min(q, qty(c, s, sym), int(T.num((hs.get(sym) or {}).get("quantity"))) if live else q)
        q = int(min(q, MAX_ORDER // lim))
        if q < 1:
            continue
        p = {"s": s, "sym": sym, "side": side, "q": q, "lim": lim if up or phase == "c" else 0, "phase": phase,
             "day": f"{now:%Y-%m-%d}", "at": T.now_kst().isoformat(timespec="seconds")}
        c["pending"][cid] = p
        save(c)                                              # 보내기 전에 적어 둔다: 도중에 꺼져도 다음에 찾아낸다
        label = f"{'매수' if up else '매도'} 주문 {nm(c, sym)} {q}주 ({why})"
        if live:
            body = {"clientOrderId": cid, "symbol": sym, "side": side, "quantity": str(q), "timeInForce": "OPG" if phase == "o" else "DAY"}
            body.update({"orderType": "MARKET"} if phase == "o" and not up else {"orderType": "LIMIT", "price": str(lim)})
            code, j = T.call("POST", "/api/v1/orders", body=body, acct=acct)
            sure = 400 <= code < 500                         # 처음부터 거절. 응답을 잃은 뒤의 4xx는 중복이라는 뜻일 수 있다
            for _ in range(2):
                if 200 <= code < 300 or 400 <= code < 500 and "in-progress" not in json.dumps(j):
                    break
                time.sleep(3)                                # 같은 주문표로 다시 보내면 새 주문이 아니라 처음 결과가 온다
                code, j = T.call("POST", "/api/v1/orders", body=body, acct=acct)
            oid = (j.get("result") or {}).get("orderId") if code in (200, 201) else None
            if oid:
                p["oid"] = oid
            elif sure and "in-progress" not in json.dumps(j):          # 확실히 거절된 것만 지운다. 나머지는 내역에서 찾는다
                done(c, cid, f"거절됨: {label} HTTP {code} {json.dumps(j, ensure_ascii=False)[:160]}", notes)
                continue
            else:
                notes.append(f"확인 필요: {label} 응답을 못 받음")
            save(c)
            time.sleep(.2)
        if up:
            cash -= q * lim * (1 + FEE)
        notes.append(label)
    save(c)


# ------------------------------------------------------------------ 무엇을 사고팔지
def etf(c, s, sym, want, px, why) -> list:
    """한 ETF 몫: 들 때면 현금을 다 쓰고, 아니면 다 판다. 월초에 비중이 넘치면 그만큼만 판다."""
    ref, q, out = px.get(sym, 0), qty(c, s, sym), []
    if want is None or (not ref and want) or c["pos"][s].get(sym, {}).get("stop"):
        return out
    if not want:
        return [(s, sym, "SELL", q, ref or c["pos"][s][sym]["avg"], why)] if q else out
    cash, total = c["cash"][s], value(c, s, px)
    if cash < -.04 * total:                                  # 3% 위까지 사므로 그만큼은 넘칠 수 있다
        out.append((s, sym, "SELL", min(q, math.ceil(-cash / ref)), ref, "비중 맞추기"))
    elif cash > .05 * total or not q:
        out.append((s, sym, "BUY", int(cash // ref), ref, why))
    return out


def stocks(c, sig, prev, px, swap, frozen, notes) -> list:
    today, pos, out = T.now_kst().date(), c["pos"]["Q"], []
    winter, red = not 5 <= today.month <= 10 and not c["exit"], set(sig["red"]) if sig else set()
    if frozen is None:
        notes.append("거래정지 여부를 못 읽어 소형주 주문은 쉼")
        return out
    slot = value(c, "Q", px) / N
    for sym, x in pos.items():
        why = "쉬는 철" if not winter else "위험 공시" if sym in red else "교체" if sym not in c["targets"] else ""
        if not why:
            close = T.day_price(sym, prev, "closePrice")
            why = "+20% 익절" if close and close >= x["avg"] * TP and same(close, px.get(sym) or close) else ""
        if sym in frozen or x.get("stop"):
            continue
        if why:
            if why != "교체":
                c["sold"].append(sym)
            out.append(("Q", sym, "SELL", x["q"], px.get(sym) or x["avg"], why))
        elif swap and px.get(sym) and x["q"] * px[sym] > slot * 1.1:
            out.append(("Q", sym, "SELL", int(x["q"] - slot // px[sym]), px[sym], "비중 맞추기"))
    if not winter or not sig:
        return out
    going, tiny = {o[1] for o in out}, 0
    early = (today - dt.date.fromisoformat(c["q_day"])).days <= 5 if c["q_day"] else False
    for sym in c["targets"]:
        if sym in going | set(c["sold"]) | red | frozen | set(T.NEVER_SELL) or not px.get(sym):
            continue
        if pos.get(sym, {}).get("stop"):
            continue
        have = qty(c, "Q", sym) * px[sym]
        if have and (not early or have > slot * .9):
            continue
        q = int((slot - have) // px[sym])
        tiny += not q and not have
        if q:
            out.append(("Q", sym, "BUY", q, px[sym], "강화 퀄리티"))
    if tiny and swap:
        notes.append(f"한 종목 몫({won(slot)})보다 비싸 못 사는 소형주 {tiny}개")
    return out


def finish(c, title, notes):
    save(c)
    if notes:
        msg = "\n".join(notes)
        T.log(f"[COMBO {c['mode']}]\n{msg}")
        T.notify(f"{title} {'실전' if c['mode'] == 'live' else '모의'}", msg)


def ready(quiet) -> tuple[dict, dict] | None:
    c = load()
    if c["mode"] not in ("paper", "live") or c["paused"]:
        if not quiet:
            print("combo is not running (hq combo status)")
        return None
    x = session()
    if not x:
        print("market closed or calendar unavailable")
        return None
    return c, x


def sleep_until(t):
    time.sleep(max(0, (t - T.now_kst()).total_seconds()))


def cmd_open(quiet=False):
    """아침 08:36: 시가 단일가 주문."""
    r = ready(quiet)
    if not r:
        return
    c, x = r
    if quiet:
        sleep_until(x["start"] - dt.timedelta(minutes=25))
    if not x["start"] - dt.timedelta(minutes=25) <= T.now_kst() < x["start"] - dt.timedelta(minutes=1):
        print("outside the opening auction window")
        return
    notes = []
    settle(c, notes)
    hs = {h["symbol"]: h for h in T.holdings(T.cfg())} if c["mode"] == "live" else {}
    sig = signal(x["prev"], x["start"] - dt.timedelta(minutes=7))
    if not sig:
        notes.append("아침 신호가 늦어 소형주는 그대로 두고 반도체 밤 보유분만 팖")
    month, swap = f"{T.now_kst():%Y-%m}", False
    if sig:
        c["names"].update(sig.get("names") or {})
    px = prices({B} | {y for s in W for y in c["pos"][s]} | set(c["targets"]) | set(sig["list"] if sig else []))
    guard(c, px, notes)
    if T.now_kst() >= x["start"] - dt.timedelta(seconds=90):
        finish(c, "조합 봇 아침", notes + ["개장이 임박해 오늘 시가 주문은 쉼"])
        return
    frozen = T.frozen_stocks({y for y in set(c["pos"]["Q"]) | set(c["targets"]) | set(sig["list"] if sig else []) if y not in T.NEVER_SELL})
    reconcile(c, hs, frozen, px, notes)
    sync_cash(c, notes)
    if sig and c["month"] != month and not c["exit"]:
        missing = [y for s in W for y in c["pos"][s] if y not in px]
        odd = any(y.get("stop") for s in W for y in c["pos"][s].values())
        if c["pending"] or c["miss"] or missing or odd or frozen is None or B not in px:
            notes.append("월초 비중 맞추기를 다음 거래일로 미룸(안 끝난 주문, 빠진 시세, 확인할 종목 중 하나가 있음)")
        else:
            total = sum(value(c, s, px) for s in W)
            for s, w in W.items():
                c["cash"][s] += total * w - value(c, s, px)
            swap, winter = True, not 5 <= T.now_kst().month <= 10
            c.update(month=month, q_day=f"{T.now_kst():%Y-%m-%d}", sold=[], targets=[y for y in sig["list"] if y not in T.NEVER_SELL][:N] if winter else [])
            notes.append(f"{T.now_kst().month}월 비중 맞춤: 합계 {won(total)}")
    c["names"] = {y: n for y, n in c["names"].items() if y in c["targets"] or y in c["pos"]["Q"] or waiting(c, y)}
    go = bool(sig and sig["go"]) and not c["exit"] and not c.get("b_off")
    out = etf(c, "B", B, go, px, "미국 하락 뒤 낮 보유" if go else "밤 보유 끝")
    submit(c, out + stocks(c, sig, x["prev"], px, swap, frozen, notes), "o", hs, notes)
    if c["exit"] and not c["pending"] and not any(c["pos"].values()):
        c["paused"] = True
        notes.append("모두 팔았음. 봇을 멈춤")
    finish(c, "조합 봇 아침", notes)


def cmd_close(quiet=False):
    """장 마감 동시호가(15:20~15:30)에 반도체를 밤 동안 들 것인지 정한다."""
    r = ready(quiet)
    if not r:
        return
    c, x = r
    if quiet:
        sleep_until(x["auction"] + dt.timedelta(seconds=45))
    if not x["auction"] + dt.timedelta(seconds=30) <= T.now_kst() < x["end"] - dt.timedelta(seconds=60):
        print("outside the closing auction window")
        return
    notes = []
    settle(c, notes)
    hs = {h["symbol"]: h for h in T.holdings(T.cfg())} if c["mode"] == "live" else {}
    learn_reuse(c)
    night = T.now_kst().weekday() != 4 and not c["exit"] and not c.get("b_off")
    px = prices({B} | {y for s in W for y in c["pos"][s]})
    guard(c, px, notes)
    submit(c, etf(c, "B", B, night, px, "밤 보유" if night else "주말 앞 정리"), "c", hs, notes)
    if quiet or c["mode"] == "live":
        sleep_until(x["end"] + dt.timedelta(seconds=90))     # 마감 체결을 기다린다
        settle(c, notes)
        for _ in range(3):                                   # 안 된 주문이 시간외에서 체결되지 않게 거둔다
            left = [p for p in c["pending"].values() if p["phase"] == "c"] if c["mode"] == "live" else []
            for p in left:
                if p.get("oid"):
                    T.call("POST", f"/api/v1/orders/{p['oid']}/cancel", body={}, acct=T.account(T.cfg()))
            if left:
                time.sleep(5)
                settle(c, notes)
        for p in c["pending"].values():
            if p["phase"] == "c":
                notes.append(f"{nm(c, p['sym'])} 마감 주문이 안 끝남. 토스 앱에서 봐 주세요")
    total = sum(value(c, s, px) for s in W)
    c["log"] = (c["log"] + [[f"{T.now_kst():%Y-%m-%d}", round(total)]])[-800:]
    if notes:
        notes.append(f"합계 {won(total)}{gain(c, total)}")
    finish(c, "조합 봇 마감", notes)


# ------------------------------------------------------------------ 켜고 끄기
def cmd_status():
    c = load()
    print(f"mode {c['mode'].upper()}{' PAUSED' if c['paused'] else ''}{' EXITING' if c['exit'] else ''}  budget {c['budget']:,.0f}  month {c['month']}")
    px = prices({y for s in W for y in c["pos"][s]}) if any(c["pos"].values()) else {}
    for s, label in (("B", "Semiconductor day/night"), ("Q", "Quality small caps"), ("C", "Cash")):
        print(f"\n{label}: {value(c, s, px):,.0f} KRW (cash {c['cash'][s]:,.0f})")
        for sym, x in c["pos"][s].items():
            p = px.get(sym) or x["avg"]
            print(f"  {sym} {x['q']:>6} sh  avg {x['avg']:>10,.0f}  now {p:>10,.0f}  {p / x['avg'] * 100 - 100:+.1f}%")
    for cid, p in c["pending"].items():
        print(f"pending {p['side']} {p['sym']} {p['q']} ({p['day']} {'open' if p['phase'] == 'o' else 'close'})")
    for label, etf_ in (("Semiconductor", True), ("Small caps", False)):
        r = [y[3] for y in c.get("slip", []) if (y[1] == B) == etf_]
        if r:
            print(f"{label} real fills vs official auction price: {sum(r) / len(r):+.3%} avg of {len(r)} (+ = worse)")
    if c.get("b_off"):
        print("Semiconductor day/night is STOPPED (fills slipped too much). Resume: hq combo on")
    total = sum(value(c, s, px) for s in W)
    print(f"\ntotal {total:,.0f} KRW{gain(c, total)}" + ("  (money follows the Toss account)" if c.get("auto") else ""))


def cmd_fix(sym, text):
    """봇 몫 주식 수를 주인이 바로잡는다."""
    c, n = load(), int(text)
    s = "B" if sym == B else "Q"
    old, p = qty(c, s, sym), next(((i, p) for i, p in c["pending"].items() if p["sym"] == sym), None)
    if n < 0 or sym in T.NEVER_SELL or (not old and not p):
        sys.exit("This bot has no record of that stock.")
    if p:                                                    # 끝을 모르던 주문: 늘거나 준 만큼 사고판 것으로 적는다
        px = prices([sym]).get(sym)
        if not px:
            sys.exit("No price now. Try again later.")
        if n != old:
            apply(c, {**p[1], "side": "BUY" if n > old else "SELL"}, abs(n - old), abs(n - old) * px, 0)
        done(c, p[0], "", [])
    elif n:
        x = c["pos"][s][sym]
        x.update(q=n, avg=x["avg"] * old / n)
    else:
        del c["pos"][s][sym]
    for k in ("stop", "last"):
        c["pos"][s].get(sym, {}).pop(k, None)
    save(c)
    print(f"{sym}: {old} -> {n} shares")


def gain(c, total):
    """넣은 돈 대비 수익률."""
    return f" ({total / c['budget'] * 100 - 100:+.1f}%)" if c["budget"] > 0 else ""


def start(mode, text=None):
    """text가 없으면(실전만) 계좌에 있는 원화 현금 전부를 쓴다."""
    try:
        money = int(text.replace(",", "")) if text else None
    except ValueError:
        sys.exit("amount must be a number, e.g. hq combo paper 10000000")
    c = load()
    if c["mode"] == "live" and (c["pending"] or any(c["pos"].values())):
        sys.exit("This bot still holds real shares. First: hq combo exit")
    if money is not None and not 1_000_000 <= money <= 190_000_000:
        sys.exit("amount must be between 1,000,000 and 190,000,000 KRW")
    tc = T.cfg()
    if mode == "live":
        if tc.get("buy", True):
            sys.exit("The old microcap bot is still ON. First: hq toss autobuy off")
        if tc.get("psell") or tc.get("pending"):
            sys.exit("The old bot still has unfinished orders. Check hq toss check, then try again tomorrow.")
        cash = T.krw_cash(T.account(tc))
        if cash is None or cash < (money or 300_000):
            sys.exit(f"KRW buying power {cash or 0:,.0f} is less than {money or 300_000:,}")
        auto, money = money is None, int(money or cash)
        print(f"REAL orders with {money:,} KRW from the next auction. Small-cap slot is {money * W['Q'] / N:,.0f} KRW each.")
        if auto:
            print("ALL KRW cash in this Toss account belongs to the bot. New deposits and your own sales are added by themselves.")
        if input("Type LIVE to start: ").strip() != "LIVE":
            sys.exit("Nothing changed.")
    save({**fresh(mode, money), "auto": mode == "live" and auto})
    print(f"combo -> {mode.upper()} with {money:,} KRW. Next: hq combo status")


def main():
    a = sys.argv[1:] or ["status"]
    quiet = "--quiet" in a
    if a[0] == "open":
        cmd_open(quiet)
    elif a[0] == "close":
        cmd_close(quiet)
    elif a[0] == "live" and len(a) == 1:
        start("live")
    elif a[0] in ("paper", "live") and len(a) > 1:
        start(a[0], a[1])
    elif a[0] in ("off", "on", "exit"):
        c = load()
        c.update({"paused": a[0] == "off"} | ({"exit": True} if a[0] == "exit" else {"b_off": False, "slip": []} if a[0] == "on" and c.get("b_off") else {}))
        if a[0] == "on":                                     # 쉬는 동안 움직인 값은 분할로 보지 않는다
            for x in (y for s in W for y in c["pos"][s].values() if not y.get("stop")):
                x.pop("last", None)
        save(c)
        print({"off": "paused: no orders, positions stay", "on": "resumed", "exit": "will sell everything it bought at the next auctions"}[a[0]])
    elif a[0] == "fix" and len(a) == 3 and a[2].isdigit():
        cmd_fix(a[1].upper(), a[2])
    elif a[0] == "status":
        cmd_status()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
