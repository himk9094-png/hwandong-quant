#!/usr/bin/env python3
"""Toss Securities Open API helper for hwandong-quant (stdlib only).

Monthly microcap portfolio: ten smallest eligible names, dilution disclosures included,
delisting/halt disclosures excluded. A completed daily close at or above 120% of the
broker's average cost queues an exit at the next available opening auction.

  hq toss key      paste client_id / client_secret (hidden)
  hq toss check    token, account, holdings, open conditional orders
  hq toss pick     choose which holdings are quant stocks (by number)
  hq toss pick all treat EVERY domestic (KR) stock as a quant stock, now and later (US stocks never)
  hq toss list     registered quant stocks
  hq toss tp       reconcile fills and remove superseded bot intraday triggers
  hq toss live     really send orders     hq toss paper   print only (default)
  hq toss buy      morning rotation (Mon-Fri 08:35 by timer, opening auction orders)
  hq toss plan     show budget, slot size, this month's microcap list, stocks to sell
  hq toss aplan    track the original manual A-plan holdings and recover unspent take-profit fills
  hq toss today    preview a missed opening buy during today's KR session and confirm DAY limits
  hq toss rebalance  recheck this month at the next scheduled open
  hq toss fills    fill prices vs the day's open (real slippage)
  hq toss autobuy on|off   turn the morning rotation on/off (default on)
  hq toss refill           show the monthly take-profit cash rule

The monthly portfolio targets equal weights. Manual A-plan positions are sold by the user.
Their profitable net sales and new KRW bank deposits fund the transition. Bot take-profit proceeds wait until the
next monthly rotation. The bot removes its superseded intraday triggers on its own names.

Terminal messages are English because the Lightsail browser terminal shows Korean as boxes.
"""
from __future__ import annotations

from collections import Counter
import copy
import datetime as dt
from decimal import Decimal
import getpass
import json
import math
import os
import socket
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

D = os.environ.get("HQ_HOME", "/opt/hq")
ENV, CFG, TOK, LOG = f"{D}/toss.env", f"{D}/toss.json", f"{D}/toss_token.json", f"{D}/toss.log"
API = os.environ.get("TOSS_API", "https://openapi.tossinvest.com")
REPO = "himk9094-png/hwandong-quant"
TAG = "hqtp"                       # clientOrderId prefix: orders made by this script
NEVER_SELL = frozenset({"015760"})  # 봇이 절대 팔지 않는 종목(주인 지시 2027-01-01): 한국전력. 익절·교체·위험 공시도 예외 없음

_gai = socket.getaddrinfo          # IPv4 first: the allowed IP is the server's IPv4


def _v4(*a, **k):
    r = _gai(*a, **k)
    return sorted(r, key=lambda x: x[0] != socket.AF_INET)


socket.getaddrinfo = _v4


# ------------------------------------------------------------------ config / log
def cfg() -> dict:
    c = {"mode": "paper", "tp": 0.20, "symbols": [], "expire_days": 180, "account": None, "all_kr": False,
         # rotation (hq toss buy)
         "buy": True, "n": 10, "list": "S/0/2", "buy_up": 0.03, "refill": False,
         "budget": 0.0, "sq": [], "sold": {}, "pending": {}, "snap": {}, "snap_at": None, "seen": [],
         # monthly microcap portfolio
         "plan_v": 3, "trim": {}, "close_exits": {}, "wait": 0.0, "reb": None, "reb_date": None, "reb_sig": None, "targets": [],
         "exit": [], "psell": {}, "fills": []}
    try:
        with open(CFG) as f:
            old = json.load(f)
    except FileNotFoundError:
        old = None
    if old is not None:
        c.update(old)
        if int(old.get("plan_v") or 1) < 3:
            # Keep the original month's dated signal and all order/cash ledgers.
            same_list = old.get("list") == "S/0/2" and old.get("reb_sig")
            c.update(plan_v=3, n=10, list="S/0/2", tp=0.20, refill=False,
                     targets=c["targets"][:10] if same_list else [], resize_due=True)
            save(c)
    # 예전 매도 목록에 남아 있으면 빈자리로 잘못 세어 다른 종목을 더 사게 된다
    c["exit"] = [s for s in c["exit"] if s not in NEVER_SELL]
    for k in ("trim", "close_exits"):
        c[k] = {s: v for s, v in c[k].items() if s not in NEVER_SELL}
    return c


def save(c: dict):
    os.makedirs(D, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=D, delete=False) as f:
            name = f.name
            json.dump(c, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, CFG)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def log(msg: str):
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
    print(line)
    try:
        with open(LOG, "a") as f:
            f.write(line + "\n")
    except OSError:
        pass


def notify(title: str, body: str):
    if os.environ.get("HQ_NO_NOTIFY"):
        print(f"(notify skipped) {title}\n{body}")
        return
    try:
        raw = urllib.request.urlopen(f"https://raw.githubusercontent.com/{REPO}/main/config.json", timeout=15).read()
        t = json.loads(raw).get("ntfy_topic")
        if t:
            req = urllib.request.Request(f"https://ntfy.sh/{t}", data=f"{title}\n{body}".encode(), method="POST",
                                         headers={"Tags": "moneybag"})
            urllib.request.urlopen(req, timeout=15)
    except Exception as e:  # noqa: BLE001
        log(f"(ntfy failed: {e})")


# ------------------------------------------------------------------ HTTP
def creds():
    v = {}
    try:
        for ln in open(ENV):
            if "=" in ln:
                k, x = ln.strip().split("=", 1)
                v[k] = x
    except FileNotFoundError:
        pass
    return v.get("TOSS_CLIENT_ID"), v.get("TOSS_CLIENT_SECRET")


def _text(raw: bytes) -> str:
    if raw[:2] == b"\x1f\x8b":                      # 토스가 압축(gzip)해서 보낼 때가 있음
        import gzip
        try:
            raw = gzip.decompress(raw)
        except OSError:
            pass
    return raw.decode(errors="replace")


def sells_protected(method, body) -> bool:
    """보호 종목 주문 중 매수라고 분명히 적히지 않은 것은 모두 매도로 본다."""
    if method != "POST" or not body or body.get("symbol") not in NEVER_SELL:
        return False
    legs = [body] if "side" in body else [v for v in body.values() if isinstance(v, dict)]
    return not legs or any(x.get("side", x.get("orderSide")) != "BUY" for x in legs)


def call(method: str, path: str, params=None, body=None, form=None, auth=True, acct=None, retry=3):
    if sells_protected(method, body):             # 위쪽 규칙이 틀리더라도 마지막에 막는다
        return 403, {"raw": f"blocked here: {body['symbol']} is on the never-sell list"}
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    h = {"User-Agent": "hq-toss/1.0", "Accept": "application/json"}
    data = None
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        h["Content-Type"] = "application/x-www-form-urlencoded"
    elif body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    if auth:
        h["Authorization"] = "Bearer " + token()
    if acct:
        h["X-Tossinvest-Account"] = str(acct)
    for i in range(retry):
        req = urllib.request.Request(url, data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                txt = _text(r.read()) or "{}"
                return r.status, json.loads(txt)
        except urllib.error.HTTPError as e:
            txt = _text(e.read())
            if e.code == 429 and i < retry - 1:
                time.sleep(float(e.headers.get("Retry-After") or 1.5))
                continue
            try:
                return e.code, json.loads(txt)
            except ValueError:
                return e.code, {"raw": txt[:300]}
        except (urllib.error.URLError, TimeoutError, socket.timeout) as e:
            if i < retry - 1:
                time.sleep(3)
                continue
            return 0, {"raw": str(e)}
    return 0, {}


HINT = {401: "token/keys wrong -> hq toss key", 403: "IP not allowed -> add 13.124.17.147 in Toss WTS Open API settings",
        429: "too many requests, try later"}


def die(code, j, what):
    print(f"FAIL {what}: HTTP {code} {json.dumps(j)[:300]}")
    if code in HINT:
        print("hint:", HINT[code])
    sys.exit(2)


def token() -> str:
    try:
        t = json.load(open(TOK))
        if t["exp"] > time.time() + 60:
            return t["access_token"]
    except (FileNotFoundError, ValueError, KeyError):
        pass
    cid, sec = creds()
    if not cid:
        print("No Toss keys yet. Run: hq toss key")
        sys.exit(2)
    code, j = call("POST", "/oauth2/token", form={"grant_type": "client_credentials", "client_id": cid,
                                                   "client_secret": sec}, auth=False)
    if code != 200 or "access_token" not in j:
        die(code, j, "token")
    j["exp"] = time.time() + int(j.get("expires_in", 3600))
    with open(TOK, "w") as f:
        json.dump(j, f)
    os.chmod(TOK, 0o600)
    return j["access_token"]


def account(c) -> int:
    if c.get("account"):
        return c["account"]
    code, j = call("GET", "/api/v1/accounts")
    if code != 200:
        die(code, j, "accounts")
    acc = [a for a in j.get("result", []) if a.get("accountType") == "BROKERAGE"] or j.get("result", [])
    if not acc:
        print("No account found.")
        sys.exit(2)
    c["account"] = acc[0]["accountSeq"]
    save(c)
    return c["account"]


def holdings(c) -> list:
    code, j = call("GET", "/api/v1/holdings", acct=account(c))
    if code != 200:
        die(code, j, "holdings")
    # 국내 주식만: 시장이 KR로 명시되고 원화인 것. 해외(US)·표시 없는 건 절대 포함 안 함
    return [x for x in j.get("result", {}).get("items", []) if x.get("marketCountry") == "KR" and x.get("currency", "KRW") == "KRW"]


def open_conds(c) -> list:
    out, cur = [], None
    for _ in range(20):
        p = {"status": "OPEN", "limit": 100}
        if cur:
            p["cursor"] = cur
        code, j = call("GET", "/api/v1/conditional-orders", params=p, acct=account(c))
        if code != 200:
            die(code, j, "conditional orders")
        r = j.get("result", {})
        out += r.get("conditionalOrders", [])
        cur = r.get("nextCursor")
        if not cur:
            break
    return out


# ------------------------------------------------------------------ price helpers
def tick(p: float) -> int:
    """KRX tick size (KOSPI/KOSDAQ, 2023~)."""
    for lim, t in ((2000, 1), (5000, 5), (20000, 10), (50000, 50), (200000, 100), (500000, 500)):
        if p < lim:
            return t
    return 1000


def up_tick(p: float) -> int:
    t = tick(p)
    return int(math.ceil(p / t) * t)


# ------------------------------------------------------------------ commands
def cmd_key():
    print("\n=== STEP 1/2 ===  Paste CLIENT ID now (not shown), then press Enter")
    cid = getpass.getpass("client_id: ").strip()
    print("\n=== STEP 2/2 ===  Paste CLIENT SECRET now (not shown), then press Enter")
    sec = getpass.getpass("client_secret: ").strip()
    if not cid or not sec:
        print("Empty. Nothing saved. Run again: hq toss key")
        return
    os.makedirs(D, exist_ok=True)
    with open(ENV, "w") as f:
        f.write(f"TOSS_CLIENT_ID={cid}\nTOSS_CLIENT_SECRET={sec}\n")
    os.chmod(ENV, 0o600)
    try:
        os.remove(TOK)
    except FileNotFoundError:
        pass
    c = cfg()
    c["account"] = None
    save(c)
    token()
    print("OK - keys work. Account:", account(c), "\nNext: hq toss check   then   hq toss pick")


def cmd_check():
    c = cfg()
    token()
    print("OK token   account", account(c), "  mode:", c["mode"].upper(), "  take-profit: +%d%%" % round(c["tp"] * 100))
    hs = holdings(c)
    print(f"\nHoldings (KR): {len(hs)}")
    for i, h in enumerate(hs, 1):
        mark = "Q" if h["symbol"] in c["symbols"] else " "
        print(f" {i:2d} [{mark}] {h['symbol']}  qty {h['quantity']:>6}  avg {float(h['averagePurchasePrice']):>10,.0f}"
              f"  now {float(h['lastPrice']):>10,.0f}  {float(h['profitLoss']['rate']) * 100:+6.1f}%")
    co = open_conds(c)
    print(f"\nOpen conditional orders: {len(co)}")
    for o in co:
        f = o.get("first") or {}
        print(f"  {o['symbol']} {f.get('orderSide')} qty {o['quantity']} trigger {f.get('triggerPrice')} "
              f"limit {f.get('orderPrice')} until {o.get('expireDate')} [{o.get('status')}]")
    print("\n[Q] = registered quant stock. Change with: hq toss pick")


def cmd_pick():
    c = cfg()
    hs = holdings(c)
    print("Match with your Toss app by QUANTITY and AVERAGE PRICE (names can't show in this terminal).\n")
    for i, h in enumerate(hs, 1):
        mark = "Q" if h["symbol"] in c["symbols"] else " "
        print(f" {i:2d} [{mark}] {h['symbol']}  qty {h['quantity']:>6}  avg {float(h['averagePurchasePrice']):>10,.0f}"
              f"  {float(h['profitLoss']['rate']) * 100:+6.1f}%")
    print("\nType the NUMBERS of your quant stocks separated by spaces (e.g. 1 3 4 7), then Enter.")
    print("Only these will ever get automatic orders. Empty = keep current list.")
    s = input("> ").strip()
    if not s:
        return
    try:
        idx = [int(x) for x in s.replace(",", " ").split()]
        c["symbols"] = sorted({hs[i - 1]["symbol"] for i in idx if 1 <= i <= len(hs)})
    except (ValueError, IndexError):
        print("Could not read that. Nothing changed.")
        return
    save(c)
    print("Saved quant stocks:", " ".join(c["symbols"]) or "(none)")


def cmd_tp(quiet=False):
    c = cfg()
    tp, live = float(c["tp"]), c["mode"] == "live"
    acct = account(c)
    hs = {h["symbol"]: h for h in holdings(c)}
    all_kr(c, hs)
    co = open_conds(c)
    sells = {}
    for o in co:
        f = o.get("first") or {}
        if o.get("type") == "SINGLE" and f.get("orderSide") == "SELL":
            sells.setdefault(o["symbol"], []).append(o)
    exp = (dt.date.today() + dt.timedelta(days=int(c["expire_days"]))).isoformat()
    done, notes = [], []
    if live and c.get("buy", True):
        notes += settle_buys(c) + settle_sells(c) + collect(c, hs)
        if "aplan" in c:
            if sync_contributions(c, notes):
                notes += reconcile_aplan(c, hs)
        if now_kst().hour >= 20 and market_open_today():
            queue_open_exits(c, hs, now_kst().date().isoformat(), set(), False, notes)
        save(c)
    ours = {sym for sym, os_ in sells.items() if any(str(o.get("clientOrderId") or "").startswith(TAG) for o in os_)}
    managed = set(c["symbols"]) | ours
    keep_off = NEVER_SELL | combo_symbols()
    protected = keep_off & ours                   # 예전에 봇이 걸어 둔 매도 조건주문
    bot_names = set(c["sq"]) | {p["sym"] for p in c["pending"].values()}
    if "aplan" in c:
        managed = bot_names
    managed = managed | protected
    for sym in sorted(managed):
        h = hs.get(sym)
        mine = [o for o in sells.get(sym, []) if str(o.get("clientOrderId") or "").startswith(TAG)]
        other = [o for o in sells.get(sym, []) if o not in mine]
        if sym in keep_off:
            for o in mine:
                act(live, "DELETE", f"/api/v1/conditional-orders/{o['conditionalOrderId']}", None, acct,
                    f"cancel {sym} sell order (not for this bot to sell)", done)
            continue
        if sym in bot_names:
            for o in mine:
                act(live, "DELETE", f"/api/v1/conditional-orders/{o['conditionalOrderId']}", None, acct,
                    f"remove superseded intraday take-profit {sym}", done)
            continue
        if sym not in c["symbols"] or not h or float(h["quantity"]) <= 0 or sym in c.get("exit", []):
            why = "being sold by the monthly swap" if sym in c.get("exit", []) else "not held or not a quant stock any more"
            for o in mine:                         # no longer held / being swapped out -> remove our order
                act(live, "DELETE", f"/api/v1/conditional-orders/{o['conditionalOrderId']}", None, acct,
                    f"cancel {sym} ({why})", done)
            continue
        if other:
            notes.append(f"{sym}: you already have your own sell conditional order -> left as is")
            continue
        qty = int(float(h["quantity"]))
        trig = up_tick(float(h["averagePurchasePrice"]) * (1 + tp))
        ok = [o for o in mine if int(float(o["quantity"])) == qty and int(float((o.get("first") or {}).get("triggerPrice") or 0)) == trig]
        if ok and len(mine) == 1:
            continue
        for o in mine:
            act(live, "DELETE", f"/api/v1/conditional-orders/{o['conditionalOrderId']}", None, acct,
                f"cancel old {sym}", done)
        body = {"symbol": sym, "type": "SINGLE", "quantity": str(qty), "orderType": "LIMIT", "expireDate": exp,
                "clientOrderId": f"{TAG}{sym}{dt.date.today():%y%m%d}{qty}"[:36],
                "first": {"orderSide": "SELL", "triggerPrice": str(trig), "orderPrice": str(trig)}}
        act(live, "POST", "/api/v1/conditional-orders", body, acct,
            f"SELL {sym} {h.get('name', '')} qty {qty} at {trig:,} (avg {float(h['averagePurchasePrice']):,.0f} +{round(tp * 100)}%)", done)
    head = "LIVE" if live else "PAPER (nothing sent)"
    if done or notes:
        msg = "\n".join(done + notes)
        log(f"[{head}]\n{msg}")
        notify(f"토스 익절 주문 {'실행' if live else '모의'}", msg)
    elif not quiet:
        print(f"[{head}] fills and conditional orders reconciled.")


def act(live, method, path, body, acct, label, done):
    if not live:
        done.append("would " + label)
        return
    code, j = call(method, path, body=body, acct=acct)
    if code in (200, 201, 204):
        done.append("done " + label)
    else:
        done.append(f"FAILED {label}: HTTP {code} {json.dumps(j)[:200]}")


# ------------------------------------------------------------------ monthly microcap rotation
SITE = os.environ.get("HQ_SITE", "https://himk9094-png.github.io/hwandong-quant")
BTAG = "hqb"                       # clientOrderId prefix: buys made by this script
KST = dt.timezone(dt.timedelta(hours=9))
OPEN_ST = ("PENDING", "PENDING_CANCEL", "PENDING_REPLACE", "PARTIAL_FILLED")


def combo_symbols() -> set:
    """조합 봇(combo.py)이 실전으로 든 종목. 이 봇은 건드리지 않는다."""
    try:
        with open(f"{D}/combo.json", encoding="utf-8") as f:
            x = json.load(f)
    except (OSError, ValueError):
        return set()
    if x.get("mode") != "live":
        return set()
    return {s for part in x["pos"].values() for s in part} | {p["sym"] for p in x["pending"].values()}


def combo_live() -> bool:
    try:
        with open(f"{D}/combo.json", encoding="utf-8") as f:
            return json.load(f).get("mode") == "live"
    except (OSError, ValueError):
        return False


def all_kr(c, hs):
    """'국내 전부 관리'면 지금 가진 국내 종목을 모두 퀀트 종목으로 (holdings()는 국내만 돌려줌)."""
    if "aplan" in c:
        pending = {p["sym"] for p in c["pending"].values()}
        c["symbols"] = sorted((A_CODES & hs.keys()) | set(c["sq"]) | pending)
    elif c.get("all_kr"):
        c["symbols"] = sorted((set(c["symbols"]) | set(hs)) - combo_symbols())


def now_kst() -> dt.datetime:
    return dt.datetime.now(KST)


def num(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def krw_cash(acct):
    code, j = call("GET", "/api/v1/buying-power", params={"currency": "KRW"}, acct=acct)
    power = j.get("result") or {}
    if code == 200 and power.get("currency") == "KRW":
        try:
            value = float(power["cashBuyingPower"])
            if math.isfinite(value) and value >= 0:
                return value
        except (KeyError, ValueError, TypeError):
            pass
    return None


def when(s):
    try:
        t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=KST)
    except ValueError:
        return None


def calendar(regular=False, opening=False, scheduled=False) -> tuple[bool, str | None]:
    """(오늘 장이 열리나, 직전 거래일 YYYY-MM-DD)."""
    today = f"{now_kst():%Y-%m-%d}"
    code, j = call("GET", "/api/v1/market-calendar/KR", params={"date": today})
    if code != 200:
        log(f"(market calendar failed HTTP {code}) -> no buying today")
        return False, None
    r = j.get("result") or {}
    t = r.get("today") or {}
    session = t.get("integrated") or {}
    is_open = t.get("date") == today and bool(session)
    if regular or opening:
        hours = session.get("regularMarket") or {}
        start, end = when(hours.get("startTime")), when(hours.get("endTime"))
        is_open = bool(is_open and hours.get("singlePriceAuctionStartTime") and start and end and start <= now_kst() < end)
        if opening:
            window = start - dt.timedelta(minutes=25) if start else None
            is_open = bool(window and end and hours.get("singlePriceAuctionStartTime") and t.get("date") == today)
            if is_open and scheduled and now_kst() < window:
                time.sleep(max(0, (window - now_kst()).total_seconds()))
            is_open = bool(is_open and window <= now_kst() < start)
    return is_open, (r.get("previousBusinessDay") or {}).get("date")


def market_open_today() -> bool:
    return calendar()[0]


MICRO = os.environ.get("HQ_MICRO_URL", f"https://api.github.com/repos/{REPO}/contents/server/micro_now.json?ref=main")


def micro_list(c):
    """아침 초소형주 목록(순위순), 이름, 신호일, 🔴 종목. 못 받으면 소형주 탭 목록(하루 더 늦음)으로 대신."""
    h = {"User-Agent": "hq-toss/1.0", "Accept": "application/vnd.github.raw"}
    try:
        tok = open(f"{D}/token").read().strip()          # hq token (GitHub) 있으면 요청 한도 넉넉
    except OSError:
        tok = ""
    use = bool(tok) and ("api.github.com" in MICRO or bool(os.environ.get("HQ_MICRO_AUTH")))
    for auth in ([True] if use else []) + [False]:     # 토큰이 만료·폐기돼도 토큰 없이 한 번 더
        hh = dict(h, Authorization="Bearer " + tok) if auth else h
        try:
            req = urllib.request.Request(f"{MICRO}{'&' if '?' in MICRO else '?'}t={int(time.time())}", headers=hh)
            j = json.loads(urllib.request.urlopen(req, timeout=30).read())
            if j.get("key") == c.get("list") and j.get("list"):
                return list(j["list"]), j.get("names") or {}, j.get("sig", ""), set(j.get("red") or [])
            log(f"(micro_now.json key {j.get('key')} != {c.get('list')} -> using the app list)")
            break
        except urllib.error.HTTPError as e:
            if auth and e.code in (401, 403):
                log(f"(GitHub token rejected HTTP {e.code} - expired? renew: hq token) -> retry without it")
                continue
            log(f"(micro_now.json failed: HTTP {e.code} -> using the app list)")
            break
        except Exception as e:  # noqa: BLE001
            log(f"(micro_now.json failed: {e} -> using the app list)")
            break
    band, strat, risk = str(c.get("list") or "S/0/2").split("/")
    raw = urllib.request.urlopen(f"{SITE}/smallcap.json?t={int(time.time())}", timeout=30).read()
    now = json.loads(raw)["now"]
    st = now.get("stocks") or {}
    return (list(now["lists"][band][strat][risk]), {k: v.get("n", k) for k, v in st.items()}, now.get("sig", ""),
            {k for k, v in st.items() if v.get("red")})


def orders(c, status, symbol=None, since=None) -> list | None:
    out, cur = [], None
    cursors = set()
    while True:
        p = {"status": status, "limit": 100}
        if symbol:
            p["symbol"] = symbol
        if since:
            p["from"] = since
        if cur:
            p["cursor"] = cur
        code, j = call("GET", "/api/v1/orders", params=p, acct=account(c))
        if code != 200:
            log(f"(orders {status} {symbol or ''} failed HTTP {code})")
            return None
        r = j.get("result") or {}
        if not isinstance(r.get("orders"), list):
            log(f"(invalid {status} order history)")
            return None
        out += r["orders"]
        cur = r.get("nextCursor")
        if not r.get("hasNext"):
            return out
        if not cur or cur in cursors:
            log(f"(orders {status} pagination incomplete)")
            return None
        cursors.add(cur)


# Fixed manual portfolio from config.json at 38c03c2e. Later dashboard edits
# must not silently designate more stocks as a source of real trading funds.
A_CODES = frozenset("003350 004960 015760 019180 020000 025000 033270 055490 059100 096760 136490 439260 461300".split())
A_SNAPSHOT = dt.datetime.fromtimestamp(1794567245, KST)


def aplan_sales(c, closed=None):
    """Final broker executions only. A canceled order can still contain a sale."""
    closed = orders(c, "CLOSED") if closed is None else closed
    if closed is None:
        return None
    result = {}
    for o in closed:
        if (o.get("symbol") not in A_CODES or o.get("side") != "SELL" or o.get("currency") != "KRW"
                or o.get("status") not in {"FILLED", "CANCELED", "REPLACED", "REJECTED"}):
            continue
        e = o.get("execution") or {}
        at = when(e.get("filledAt"))
        oid = o.get("orderId")
        if not oid or not at or at < A_SNAPSHOT:
            continue
        # An unpublished execution amount, commission or tax is not a confirmed net receipt.
        try:
            shares = float(e["filledQuantity"])
            if not shares.is_integer():
                continue
            qty = int(shares)
            gross, fee, tax = (float(e[k]) for k in ("filledAmount", "commission", "tax"))
        except (KeyError, TypeError, ValueError):
            continue
        net = gross - fee - tax
        if qty > 0 and math.isfinite(net) and net > 0 and min(fee, tax) >= 0:
            result[oid] = (at, o["symbol"], qty, net)
    return result


def sync_aplan(c, sales=None):
    """Credit confirmed profitable sales of the original shares exactly once."""
    a = c["aplan"]
    sales = aplan_sales(c) if sales is None else sales
    if sales is None:
        return ["A-plan sell history unavailable; will retry"]
    notes = []
    for oid, (at, sym, qty, net) in sorted(sales.items(), key=lambda item: item[1][0]):
        if oid in a["done"] or oid in c["seen"] or at <= when(a["start"]):
            continue
        position = a["positions"].get(sym)
        bot_from = when(a.get("bot_from", {}).get(sym))
        if not position or not position["left"] or (bot_from and at >= bot_from):
            continue
        # A sell already partially filled when tracking began only uses its later shares.
        prior, prior_net = max(a["partial"].get(oid, [0, 0]), c.get("cnt", {}).get(oid, [0, 0]))
        if qty <= prior:
            continue
        take = min(qty - prior, position["left"])
        proceeds = round((net - prior_net) * take / (qty - prior))
        position["left"] -= take
        a["done"][oid] = True
        if take and proceeds > position["cost"] * take:
            c["budget"] = round(num(c["budget"]) + proceeds)
            notes.append(f"A-plan take-profit {sym} {take} sh -> +{proceeds:,} KRW to microcap budget")
        elif take:
            notes.append(f"A-plan sale {sym} {take} sh was not profitable after costs")
    return notes


def funded_buy_groups(c, closed):
    """Match purchases previously charged to this strategy, including older local fill records."""
    groups = {}
    history = Counter((f.get("d"), f.get("sym"), f.get("q"), f.get("px")) for f in c["fills"] if f.get("side") == "BUY")
    start = when(c["aplan"].get("start"))
    for order in closed:
        if order.get("side") != "BUY" or order.get("currency") != "KRW":
            continue
        e = order.get("execution") or {}
        at, placed = when(e.get("filledAt")), when(order.get("orderedAt"))
        sym, day = order.get("symbol"), e.get("settlementDate")
        if not at or not placed or not start or placed < start or not sym or not day:
            continue
        tag = order.get("clientOrderId")
        if tag not in {f"{BTAG}{mode}{sym}{placed.astimezone(KST):%y%m%d}" for mode in ("", "d", "t")}:
            continue
        qty, price = num(e.get("filledQuantity")), num(e.get("averageFilledPrice"))
        group = (placed.astimezone(KST).date().isoformat(), sym, qty, price)
        if history[group] <= 0 or qty <= 0 or price <= 0 or e.get("commission") is None:
            continue
        history[group] -= 1
        gross, fee = num(e.get("filledAmount")), num(e.get("commission"))
        if gross <= 0 or fee < 0:
            continue
        key = (day, sym)
        old_qty, old_amount = groups.get(key, (0, 0))
        groups[key] = (old_qty + qty, old_amount + gross + fee)
    return groups


def possible_debits(ledger, funded):
    # Only exempt a bot buy if all domestic stock buys for that settlement day and
    # symbol agree with the funded fills. The broker can split or merge ledger rows.
    purchases = {}
    for x in ledger:
        if x.get("transactionType") == "BUY" and x.get("marketCountry") == "KR" and x.get("assetClass") == "STOCK":
            key = (x.get("settlementDate"), x.get("symbol"))
            q, total = purchases.get(key, (0, 0))
            purchases[key] = (q + num(x.get("quantity")), total + num(x.get("netAmount")))
    debits = []
    for x in ledger:
        kind = x.get("transactionType")
        day = x.get("settlementDate") or "9999"
        if x.get("isCancellation") is False:
            if kind in {"SELL", "DEPOSIT", "EXCHANGE_IN", "DIVIDEND", "INTEREST", "SECURITIES_TRANSFER_IN", "SECURITIES_TRANSFER_OUT"}:
                continue
            key = (day, x.get("symbol"))
            if (kind == "BUY" and x.get("marketCountry") == "KR" and x.get("assetClass") == "STOCK"
                    and key in funded and purchases.get(key) == funded[key]):
                continue
            if kind in {"BUY", "WITHDRAWAL", "EXCHANGE_OUT", "FEE"}:
                amount = num(x.get("netAmount"))
                if amount > 0 and math.isfinite(amount):
                    debits.append((day, amount))
                    continue
        debits.append((day, math.inf))  # Unknown or reversed cash flow needs more evidence.
    return debits


def krw_transactions(c, params=None):
    ledger, cursors = [], set()
    params = {"limit": 100, **(params or {})}
    while True:
        code, j = call("GET", "/api/v1/transactions", params=params, acct=account(c))
        page = j.get("result") or {}
        if (code != 200 or not isinstance(page, dict) or not isinstance(page.get("transactions"), list)
                or not isinstance(page.get("hasNext"), bool)):
            return None
        if any(not isinstance(x, dict) or not x.get("currency") for x in page["transactions"]):
            return None
        ledger.extend(x for x in page["transactions"] if x.get("currency") == "KRW")
        if not page.get("hasNext"):
            break
        cursor = page.get("nextCursor")
        if not cursor or cursor in cursors:
            return None
        cursors.add(cursor)
        params["cursor"] = cursor
    return ledger


MONTHLY_DEPOSIT_LIMIT = 300000


def sync_contributions(c, notes):
    """Recompute net contributions from settled bank transfers, in Korean calendar months."""
    now = now_kst()
    state = c.setdefault("contributions", {"start": now.isoformat(), "net": 0})
    start = when(state["start"])
    rows = krw_transactions(c, {"from": start.astimezone(KST).date().isoformat(),
                                "transactionTypes": "DEPOSIT,WITHDRAWAL"})
    transfers = []
    for row in rows or []:
        side = row.get("transactionType")
        if side not in {"DEPOSIT", "WITHDRAWAL"}:
            continue
        if row.get("marketCountry") != "KR" or "assetClass" not in row or not isinstance(row.get("isCancellation"), bool):
            rows = None
            break
        if row["assetClass"] is not None or row.get("symbol") or row.get("isinCode") or row["isCancellation"]:
            continue  # Toss replaces a canceled transfer's original row with its reversal.
        at = when(row.get("transactionTime"))
        amount = num(row.get("netAmount"))
        if not at:
            rows = None
            break
        if not start <= at <= now or (row.get("settled") is False and side == "DEPOSIT"):
            continue
        if row.get("settled") is not True or not amount.is_integer() or amount <= 0:
            rows = None
            break
        # At the same timestamp process deposits before withdrawals, conservatively.
        transfers.append((at.astimezone(KST), 0 if side == "DEPOSIT" else 1, int(amount)))
    if rows is None:
        notes.append("Deposit/withdrawal history incomplete; new purchases deferred until reconciled")
        return False
    gross = Counter()
    net = 0
    for at, withdrawal, amount in sorted(transfers):
        if withdrawal:
            net = max(0, net - amount)
        else:
            month = at.strftime("%Y-%m")
            accepted = min(amount, MONTHLY_DEPOSIT_LIMIT - gross[month])
            gross[month] += accepted
            net += accepted
    delta = net - state["net"]
    if delta:
        c["budget"] = round(num(c["budget"]) + delta)
        notes.append(f"KRW bank transfers: {delta:+,} KRW to microcap budget")
    state.update(net=net, month=now.strftime("%Y-%m"), month_deposits=gross[now.strftime("%Y-%m")])
    return True


def verified_past_sales(c, hs, choices, closed, sales):
    """Identify unspent winning sales when the broker's cash and share histories agree."""
    ledger = krw_transactions(c)
    if ledger is None:
        return {}
    debits = possible_debits(ledger, funded_buy_groups(c, closed))
    settlement = {o["orderId"]: (o.get("execution") or {}).get("settlementDate") for o in closed if o.get("orderId")}
    verified = {}
    for oid, at, sym, qty, net, amount in choices:
        rows = [x for x in ledger if x.get("symbol") == sym]
        if not rows or any(x.get("isCancellation") is not False or
                           x.get("transactionType", "").startswith("SECURITIES_TRANSFER") for x in rows):
            continue
        buys = [x for x in rows if x.get("transactionType") == "BUY" and x.get("assetClass") == "STOCK"]
        sells = [x for x in rows if x.get("transactionType") == "SELL" and x.get("assetClass") == "STOCK"]
        if not buys or not sells or any(x.get("marketCountry") != "KR" or not x.get("settlementDate")
                                        or num(x.get("quantity")) <= 0 or num(x.get("netAmount")) <= 0 for x in buys + sells):
            continue
        if max(x["settlementDate"] for x in buys) >= min(x["settlementDate"] for x in sells):
            continue  # Interleaved buys need an individual cost-basis check.
        bought = sum(num(x["quantity"]) for x in buys)
        sold = sum(num(x["quantity"]) for x in sells)
        if bought - sold != num(hs.get(sym, {}).get("quantity")):
            continue
        matches = [x for x in sells if num(x["quantity"]) == qty and num(x["netAmount"]) == net
                   and x["settlementDate"] >= at.date().isoformat()
                   and (not settlement.get(oid) or settlement[oid] == x["settlementDate"])]
        same_fills = sum((s, q, total) == (sym, qty, net) for _, s, q, total in sales.values())
        if len(matches) == same_fills == 1 and net * bought > qty * sum(num(x["netAmount"]) for x in buys):
            # Charge every possibly subsequent unfunded debit against this receipt.
            # This is a lower bound even if multiple sales overlap or a later deposit restores cash.
            spent = sum(value for day, value in debits if day >= at.astimezone(KST).date().isoformat())
            if amount > spent:
                verified[oid] = math.floor(amount - spent)
    return verified


def historical_choices(c, sales):
    a = c["aplan"]
    start = when(a.get("start"))
    if not start:
        return []
    bot = set(c["sq"]) | {p["sym"] for p in c["pending"].values()} | set(a.get("bot_from", {}))
    bot.update(f["sym"] for f in c["fills"] if f.get("side") == "BUY")
    choices = []
    for oid, (at, sym, q, net) in sorted(sales.items(), key=lambda item: item[1][0], reverse=True):
        if at > start or oid in a["done"] or oid in c["seen"] or sym in bot:
            continue
        old_q, old_net = c.get("cnt", {}).get(oid, [0, 0])
        if old_q >= q or old_net >= net:
            continue
        amount = round(net - old_net)
        choices.append((oid, at, sym, q, net, amount))
    return choices


def recover_past_sales(c, hs, sales, closed, choices, room):
    if room <= 0 or not choices:
        return 0
    proven = verified_past_sales(c, hs, choices, closed, sales)
    matched = sum(proven.values())
    if not matched or matched > room:
        return 0
    c["budget"] = round(num(c["budget"]) + matched)
    c["aplan"]["done"].update(proven)
    return matched


def reconcile_aplan(c, hs):
    """Noninteractive timer pass for new exits and still-uncredited pre-enrollment sales."""
    closed = orders(c, "CLOSED")
    if closed is None:
        return ["A-plan sell history unavailable; will retry"]
    sales = aplan_sales(c, closed)
    notes = sync_aplan(c, sales)
    choices = historical_choices(c, sales)
    if choices:
        cash = krw_cash(account(c))
        room = max(0, (cash or 0) - num(c["wait"]) - max(0, num(c["budget"])))
        matched = recover_past_sales(c, hs, sales, closed, choices, room)
        if matched:
            notes.append(f"Matched historical A-plan proceeds: +{matched:,} KRW to microcap budget")
    return notes


def cmd_aplan():
    """Register the legacy portfolio and reconcile already sold, still available proceeds."""
    c = cfg()
    started = now_kst()
    hs = {h["symbol"]: h for h in holdings(c)}
    closed = orders(c, "CLOSED")
    opn = orders(c, "OPEN")
    if closed is None or opn is None:
        sys.exit("Could not read the complete order history. Run hq toss aplan again.")
    sales = aplan_sales(c, closed)
    acct = account(c)
    cash = krw_cash(acct)
    if cash is None:
        sys.exit("KRW buying power unavailable. Run hq toss aplan again.")
    pending = {p["sym"] for p in c["pending"].values()}
    bot = set(c["sq"]) | pending | {f["sym"] for f in c.get("fills", []) if f.get("side") == "BUY"}
    if "aplan" not in c:
        partial = {}
        for o in opn:
            if o.get("symbol") in A_CODES and o.get("currency") == "KRW" and o.get("side") == "SELL":
                e = o.get("execution") or {}
                partial[o["orderId"]] = [int(num(e.get("filledQuantity"))),
                                         num(e.get("filledAmount")) - num(e.get("commission")) - num(e.get("tax"))]
        c["aplan"] = {"start": started.isoformat(), "positions": {}, "partial": partial, "done": {}}
        for s in sorted((A_CODES & hs.keys()) - bot):
            q, cost = int(num(hs[s]["quantity"])), num(hs[s]["averagePurchasePrice"])
            if q > 0 and cost > 0:
                c["aplan"]["positions"][s] = {"left": q, "cost": cost}
    a = c["aplan"]
    notes = sync_aplan(c, sales)
    ready = c["mode"] != "live" or not c.get("buy", True) or sync_contributions(c, notes)
    for note in notes:
        print(note)
    save(c)
    print(f"A-plan tracking active for {sum(p['left'] > 0 for p in a['positions'].values())} remaining holdings.")
    if not ready:
        return
    choices = historical_choices(c, sales)
    if not choices:
        print("No uncredited historical A-plan sell fills.")
        return
    room = max(0, cash - num(c["wait"]) - max(0, num(c["budget"])))
    matched = recover_past_sales(c, hs, sales, closed, choices, room)
    if matched:
        save(c)
        print(f"Matched unspent A-plan take-profits: +{matched:,} KRW to microcap budget.")
        choices = [row for row in choices if row[0] not in a["done"]]
        room -= matched
    if not choices or room <= 0:
        return
    for i, (_, at, sym, _, _, amount) in enumerate(choices, 1):
        print(f"  {i:2d}  {at:%Y-%m-%d %H:%M}  {sym}  net remaining {amount:,} KRW")
    print(f"Unallocated KRW cash {room:,.0f}. Select ONLY profitable A-plan sales whose proceeds are still unspent.")
    print("Enter row numbers (e.g. 1 3), all, or Enter for automatic reconciliation later. To use part of a row: 1=50000.")
    s = input("> ").strip()
    if not s:
        return
    selected = {}
    try:
        entries = [str(i) for i in range(1, len(choices) + 1)] if s.lower() == "all" else s.replace(",", " ").split()
        for entry in entries:
            index, sep, part = entry.partition("=")
            n = int(index)
            if not 1 <= n <= len(choices):
                raise ValueError
            oid, _, _, _, _, full = choices[n - 1]
            amount = int(part) if sep else full
            if not 0 < amount <= full or oid in selected:
                raise ValueError
            selected[oid] = amount
    except ValueError:
        sys.exit("Invalid selection. No historical proceeds added.")
    total = sum(selected.values())
    cash = krw_cash(acct)
    if cash is None:
        sys.exit("KRW buying power unavailable. No historical proceeds added.")
    room = min(room, max(0, cash - num(c["wait"]) - max(0, num(c["budget"]))))
    if total > room:
        sys.exit(f"Selected {total:,} exceeds unallocated KRW cash {room:,.0f}. Run hq toss aplan and use row=amount.")
    c["budget"] = round(num(c["budget"]) + total)
    a["done"].update(dict.fromkeys(selected, True))
    save(c)
    print(f"Recorded {total:,} KRW from A-plan sales. Microcap sale budget {c['budget']:,} KRW.")


def collect(c, hs) -> list:
    """지난번 이후 팔린 퀀트 종목의 매도 대금(수수료·세금 뺀 돈): 내 종목·교체 매도분은 매수 예산, 봇 종목 익절분은 다음 교체까지 대기.
    직접 판 것도 잡는다. 체결 시각(filledAt) 기준이라 출근 전에 미리 걸어 둔 매도 주문도 포함, 부분 체결은 체결된 만큼만."""
    notes = []
    held = {s: int(num(h["quantity"])) for s, h in hs.items()}
    snap, seen = c.get("snap") or {}, set(c.get("seen") or [])
    cnt = c.get("cnt") or {}                       # 주문번호 → [이미 센 수량, 이미 센 금액]
    t0 = when(c.get("snap_at")) if c.get("snap_at") else None
    since = f"{now_kst().date() - dt.timedelta(days=14):%Y-%m-%d}"
    keep = {}                                      # 이력 조회 실패 → 다음 실행에 다시 보도록 옛 수량·시각 유지
    snap_t = c.get("snap_t") or {}
    pending_topups = {p["sym"] for p in c["pending"].values() if p.get("topup")}
    for sym in sorted(set(c["symbols"]) | set(snap)):
        if "aplan" in c and sym not in c["sq"] and sym not in c["exit"]:
            continue  # A-plan fills are reconciled by order ID, independent of holdings snapshots.
        before, now = int(snap.get(sym, 0)), held.get(sym, 0)
        if any(p["sym"] == sym and p.get("reason") for p in c["psell"].values()):
            # Order-specific settlement handles partials and their cash destination.
            if before:
                keep[sym] = before
                snap_t.setdefault(sym, c.get("snap_at"))
            continue
        if sym in pending_topups:
            # Keep the pre-buy share count until settlement adds the final fill quantity.
            if before:
                keep[sym] = before
                snap_t.setdefault(sym, c.get("snap_at"))
            continue
        if t0 is None or now >= before:
            continue
        drop = before - now
        ts = when(snap_t.get(sym)) or t0
        closed, opn = orders(c, "CLOSED", sym, since), orders(c, "OPEN", sym, since)
        if closed is None or opn is None:
            keep[sym] = before
            snap_t.setdefault(sym, c.get("snap_at"))
            notes.append(f"{sym}: sold but order history failed -> will retry next run")
            continue
        got, got_q = 0.0, 0
        fills = []
        for o in closed + opn:
            e = o.get("execution") or {}
            fq = int(num(e.get("filledQuantity")))
            if o.get("side") != "SELL" or fq <= 0 or o["orderId"] in seen:
                continue
            ft = when(e.get("filledAt") or o.get("orderedAt"))
            if o["orderId"] not in cnt and ft and ft < ts:
                continue                           # 지난 스냅샷 전에 다 체결된 주문 = 이미 반영됨
            fills.append((ft or ts, o["orderId"], fq, num(e.get("filledAmount")) - num(e.get("commission")) - num(e.get("tax"))))
        snap_t.pop(sym, None)
        for ft, oid, fq, net in sorted(fills, reverse=True):     # 최근 체결부터, 줄어든 수량만큼만
            pq, pn = cnt.get(oid, [0, 0.0])
            dq, dn = fq - pq, net - pn
            take = min(dq, drop - got_q)
            if dq <= 0 or take <= 0:
                continue
            part = dn * take / dq
            got += part
            got_q += take
            cnt[oid] = [pq + take, pn + part]
        if got <= 0:
            notes.append(f"{sym}: {drop} shares gone but no sell fill found -> nothing added")
        elif sym in c["sq"] and (sym not in c["exit"] or sym in c["close_exits"]) and not c.get("refill"):
            c["sold"][sym] = f"{now_kst():%Y-%m-%d}"
            c["wait"] = round(num(c.get("wait")) + got)
            notes.append(f"SOLD {sym} (bot stock take-profit) {got:,.0f} KRW -> waits for the next monthly swap (waiting {c['wait']:,.0f})")
        else:
            c["budget"] = round(num(c["budget"]) + got)
            why = "swapped out" if sym in c["exit"] else "sold"
            notes.append(f"SOLD {sym} ({why}, {got_q} sh) -> +{got:,.0f} KRW to buy budget (now {c['budget']:,.0f})")
        if now == 0:
            c["close_exits"].pop(sym, None)
            c["trim"].pop(sym, None)
            c["symbols"] = [s for s in c["symbols"] if s != sym]
            c["sq"] = [s for s in c["sq"] if s != sym]
            c["exit"] = [s for s in c["exit"] if s != sym]
    c["snap"] = {s: held[s] for s in c["symbols"] if held.get(s, 0) > 0}
    c["snap"].update(keep)
    c["snap_t"] = {k: v for k, v in snap_t.items() if k in keep}
    c["snap_at"] = now_kst().isoformat(timespec="seconds")
    c["seen"] = sorted(seen)[-500:]
    recent = dict(list(cnt.items())[-500:])
    recent.update({oid: cnt[oid] for oid in c.get("psell", {}) if oid in cnt})
    c["cnt"] = recent
    return notes


def day_price(sym, day, field):
    """일자가 일치하는 일봉의 가격. 못 구하면 None."""
    code, j = call("GET", "/api/v1/candles", params={"symbol": sym, "interval": "1d", "count": 2,
                    "before": f"{day}T23:59:59+09:00", "adjusted": "false"})
    if code != 200:
        return None
    for k in (j.get("result") or {}).get("candles") or []:
        if str(k.get("timestamp", ""))[:10] == day:
            return num(k.get(field)) or None
    return None


def record_fill(c, sym, side, q, px, at):
    day = str(at or "")[:10] or f"{now_kst():%Y-%m-%d}"
    op = day_price(sym, day, "openPrice")
    slip = (px / op - 1) * (1 if side == "BUY" else -1) * 100 if op else None   # +면 시가보다 불리하게 체결
    c["fills"] = (c.get("fills") or [])[-299:] + [{"d": day, "sym": sym, "side": side, "q": q, "px": px, "open": op,
                                                   "slip": None if slip is None else round(slip, 2)}]
    return "" if slip is None else f", open {op:,.0f} -> slippage {slip:+.2f}%"


def settle_buys(c) -> list:
    """어제·오늘 낸 매수 주문 결과: 쓴 돈만큼 예산에서 확정하고 안 쓴 돈은 돌려놓는다."""
    notes = []
    for oid, p in list((c.get("pending") or {}).items()):
        code, j = call("GET", f"/api/v1/orders/{oid}", acct=account(c))
        if code != 200:
            notes.append(f"{p['sym']}: buy order check failed HTTP {code} -> retry next run")
            continue
        o = j.get("result") or {}
        if o.get("status") in OPEN_ST:
            continue
        e = o.get("execution") or {}
        q = int(num(e.get("filledQuantity")))
        spent = num(e.get("filledAmount")) + num(e.get("commission"))
        c["budget"] = round(num(c["budget"]) + p["reserved"] - spent)
        if q > 0:
            if p.get("topup"):
                # A same-day sale can otherwise be hidden by the increase from this buy.
                sym = p["sym"]
                c["snap"][sym] = c["snap"].get(sym, 0) + q
            if p["sym"] not in c["sq"]:
                c["sq"].append(p["sym"])
            if "aplan" in c and p["sym"] in A_CODES:
                at = e.get("filledAt") or p.get("at") or now_kst().isoformat()
                c["aplan"].setdefault("bot_from", {}).setdefault(p["sym"], at)
            px = num(e.get("averageFilledPrice"))
            notes.append(f"BOUGHT {p['sym']} {p.get('name', '')} {q} sh at {px:,.0f} ({spent:,.0f} KRW)"
                         + record_fill(c, p["sym"], "BUY", q, px, p.get("at")))
        else:
            if p["sym"] not in c["sq"]:
                c["symbols"] = [s for s in c["symbols"] if s != p["sym"]]
            notes.append(f"{p['sym']} {p.get('name', '')} order unfilled ({o.get('status')}) -> reserved money returned")
        del c["pending"][oid]
    return notes


def settle_sells(c) -> list:
    """교체 매도 주문이 종료되면 이미 반영한 부분 체결을 제외하고 정산한다."""
    notes = []
    for oid, p in list((c.get("psell") or {}).items()):
        code, j = call("GET", f"/api/v1/orders/{oid}", acct=account(c))
        if code != 200:
            notes.append(f"{p['sym']}: sell order check failed HTTP {code} -> retry next run")
            continue
        o = j.get("result") or {}
        if o.get("status") not in {"FILLED", "CANCELED", "CANCELLED", "REPLACED", "REJECTED", "EXPIRED"}:
            continue
        e = o.get("execution") or {}
        q = int(num(e.get("filledQuantity")))
        if q > 0:
            sym = p["sym"]
            px = num(e.get("averageFilledPrice"))
            net = num(e.get("filledAmount")) - num(e.get("commission")) - num(e.get("tax"))
            counted_q, counted_net = c.get("cnt", {}).get(oid, [0, 0.0])
            got = net - counted_net
            reason = p.get("reason", "swap")
            bucket = "wait" if reason in {"take-profit", "red"} else "budget"
            c[bucket] = round(num(c[bucket]) + got)
            if bucket == "wait":
                c["sold"][sym] = (when(e.get("filledAt")) or when(p.get("at")) or now_kst()).astimezone(KST).date().isoformat()
            if reason == "trim":
                c["trim"][sym] = max(0, c["trim"].get(sym, 0) - q)
                if not c["trim"][sym]:
                    c["trim"].pop(sym)
            c["seen"] = sorted(set(c.get("seen") or []) | {oid})[-500:]
            left = int(c["snap"].get(sym, p.get("held", 0))) - (q - counted_q)
            if left > 0:
                c["snap"][sym] = left
            else:
                c["snap"].pop(sym, None)
                c["close_exits"].pop(sym, None)
                c["trim"].pop(sym, None)
                c["symbols"] = [s for s in c["symbols"] if s != sym]
                c["sq"] = [s for s in c["sq"] if s != sym]
                c["exit"] = [s for s in c["exit"] if s != sym]
            notes.append(f"SOLD {sym} ({reason}) {q} sh at {px:,.0f} -> +{got:,.0f} KRW to {bucket}"
                         + record_fill(c, sym, "SELL", q, px, p.get("at")))
        else:
            notes.append(f"{p['sym']} swap sell not filled ({o.get('status')}) -> try again tomorrow")
        del c["psell"][oid]
    return notes


def wait_fresh(c, prev):
    """교체일: 전 거래일 종가로 만든 목록이 올라올 때까지 08:53까지 기다림."""
    lst, names, sig, red = micro_list(c)
    stop = now_kst().replace(hour=8, minute=53, second=0, microsecond=0)
    while prev and sig < prev and now_kst() < stop and not os.environ.get("HQ_NO_WAIT"):
        time.sleep(60)
        lst, names, sig, red = micro_list(c)
    return lst, names, sig, red


def portfolio_value(c, hs, cash, excluded=()):
    # Only capital already handed to this sleeve can be allocated among its ten names.
    managed = set(c["sq"]) if "aplan" in c else set(c["symbols"])
    return max(0, cash) + sum(num(hs[s]["lastPrice"]) * num(hs[s]["quantity"])
                      for s in managed if s in hs and s not in excluded)


def rebalance(c, hs, prev, notes, listing=None, frozen=()):
    """매월 첫 거래일: 새 상위 10 확정, 빠진 봇 종목은 매도 목록에, 익절 대기금은 예산으로. 신호가 늦으면 하루 미룸."""
    month = f"{now_kst():%Y-%m}"
    current = c.get("reb") == month and bool(c.get("targets"))
    if current and not c.get("resize_due"):
        return True, None
    data = listing if listing is not None else wait_fresh(c, prev)
    lst, names, sig, red = data
    if not current and (not prev or sig != prev):
        notes.append(f"MONTHLY SWAP POSTPONED: list is from {sig}, need {prev} -> try again tomorrow")
        return False, data
    n = int(c["n"])
    tg = (c["targets"] if current else lst)[:n]
    bot = [s for s in c["sq"] if s in hs and num(hs[s]["quantity"]) > 0]
    out = [s for s in bot if s not in tg and s not in NEVER_SELL]
    c["exit"] = sorted(set(c["exit"]) | set(out))
    released = 0 if current else num(c.get("wait"))
    if not current:
        today = now_kst().date().isoformat()
        c["sold"] = {s: d for s, d in c["sold"].items() if d >= today}
        c.update(wait=0, reb=month, reb_date=today, reb_sig=sig)
        c["budget"] = round(num(c["budget"]) + released)
    c["targets"] = tg
    c["resize_due"] = False
    # Order amounts at the open use the last available mark and whole shares.
    slot = portfolio_value(c, hs, c["budget"] + c["wait"], frozen) / n
    if not current:
        c["trim"] = {}
    for s in bot:
        mark = num(hs[s]["lastPrice"])
        if not current and s in tg and s not in frozen and s not in NEVER_SELL and mark > 0:
            excess = math.floor(num(hs[s]["quantity"]) - slot / mark)
            if excess > 0:
                c["trim"][s] = excess
    keep = [s for s in bot if s in tg]
    notes.append(f"MONTHLY SWAP {month} (signal {sig} close): keep {len(keep)}, sell {len(out)} "
                 f"({', '.join(f'{s} {names.get(s, s)}' for s in out) or '-'}), new top {n} ready"
                 + (f", take-profit money back to budget {released:,.0f} KRW" if released else ""))
    return True, (lst, names, sig, red)


def plan(c, hs, budget, cash, lst, names, red=(), price_day=None, frozen=()):
    """살 종목과 금액. (종목, 이름, 수량, 지정가, 금액) 목록과 설명 줄."""
    tg = c.get("targets") or lst[:int(c["n"])]
    pend = {p["sym"] for p in c["pending"].values()}
    open_orders = orders(c, "OPEN")
    open_buys = {o["symbol"] for o in (open_orders or []) if o.get("side") == "BUY"}
    open_sells = {o["symbol"] for o in (open_orders or []) if o.get("side") == "SELL"}
    since = c.get("reb_date") or "0000"
    eligible = [s for s in tg if s not in NEVER_SELL and s not in pend and s not in c["trim"] and s not in frozen and s not in open_buys and s not in open_sells
                and s not in c["exit"] and s not in red and c["sold"].get(s, "") < since]
    cands = [s for s in eligible if s not in hs]
    paper_cash = c["mode"] == "paper" and "aplan" not in c
    available = cash if paper_cash else max(0, min(budget, cash - num(c.get("wait"))))
    cash_in_group = cash if paper_cash else budget + num(c.get("wait"))
    group = portfolio_value(c, hs, cash_in_group, frozen)
    slot = group / max(1, int(c["n"]))
    held_bot = {s for s in c["sq"] if s in hs and s not in c["exit"]}
    free = int(c["n"]) - len(held_bot | pend)
    positions = c.get("aplan", {}).get("positions", {})
    topup_sent = c.get("topup_sent") or {}
    bought_today = topup_sent.get("symbols", []) if topup_sent.get("date") == now_kst().date().isoformat() else []
    topups = {}
    if held_bot:
        for s in eligible:
            if s not in held_bot or s in bought_today or positions.get(s, {}).get("left", 0):
                continue
            qty, mark = num(hs[s]["quantity"]), num(hs[s]["lastPrice"])
            if qty > 0 and mark > 0 and slot > qty * mark:
                topups[s] = qty * mark
        cands += sorted(topups, key=topups.__getitem__)
    spend = available
    px = {}
    if cands:
        code, j = call("GET", "/api/v1/prices", params={"symbols": ",".join(cands[:30])})
        if code == 200:
            px = {x["symbol"]: num(x.get("lastPrice")) for x in j.get("result") or []}
    buys = []
    for s in cands:
        if spend <= 0:
            break
        if s not in topups and free <= 0:
            continue
        if px.get(s, 0) <= 0:
            continue
        reference = px[s]
        if price_day:
            close = day_price(s, price_day, "closePrice")
            if not close or close <= 0:
                continue
            reference = min(reference, close)
        lim = up_tick(reference * (1 + float(c["buy_up"])))
        gap = slot
        if s in topups:
            gap -= max(topups[s], num(hs[s]["quantity"]) * px[s])
        q = int(min(gap, spend) // lim)
        if q < 1:
            continue
        buys.append((s, names.get(s, s), q, lim, q * lim))
        spend -= q * lim
        if s not in topups:
            free -= 1
    source = "sales and bank deposits" if c.get("contributions") else "sale proceeds"
    basis = "PAPER, available KRW cash" if paper_cash else f"{c['mode'].upper()}, {source}"
    head = (f"Microcap list {c['list']} (month {c.get('reb') or '-'}, signal {c.get('reb_sig') or '-'}) | "
            f"cash {cash:,.0f} | strategy budget {budget:,.0f} | waiting TP money {num(c.get('wait')):,.0f} | "
            f"available to buy {available:,.0f} ({basis}) | quant group {group:,.0f} | slot {slot:,.0f} | "
            f"bot stocks {len(held_bot)}/{c['n']} | free slots {int(c['n']) - len(held_bot | pend)} | to sell {', '.join(c['exit']) or '-'} | "
            f"autobuy {'ON' if c.get('buy', True) else 'OFF'}")
    if c.get("contributions"):
        state = c["contributions"]
        head += f" | bank deposits {state.get('month_deposits', 0):,}/{MONTHLY_DEPOSIT_LIMIT:,} KRW this month"
    if open_orders is None:
        return [], head + " | open orders unavailable; retry before buying", [], names
    return buys, head, cands[:10], names


def frozen_stocks(symbols):
    """Only an affirmative KRX trading status may fund a slot or receive an order."""
    if not symbols:
        return set()
    code, j = call("GET", "/api/v1/stocks", params={"symbols": ",".join(sorted(symbols))})
    rows = j.get("result") if code == 200 else None
    if not isinstance(rows, list):
        return None
    tradable = {x["symbol"] for x in rows if x.get("status") == "ACTIVE"
                and (x.get("koreanMarketDetail") or {}).get("krxTradingSuspended") is False}
    return symbols - tradable


def queue_open_exits(c, hs, prev, red, monthly_ok, notes):
    # The prior completed session is also available to a server restarted in the morning.
    unavailable = set()
    for s in c["sq"]:
        if s not in hs or s in NEVER_SELL:
            continue
        reason = c["close_exits"].get(s)
        if not reason and s in red:
            reason = "red"
        if not reason and prev:
            later_buy = any(f["sym"] == s and f.get("side") == "BUY" and f.get("d", "") > prev
                            for f in c["fills"])
            if not later_buy:
                close = day_price(s, prev, "closePrice")
                avg = num(hs[s].get("averagePurchasePrice"))
                if close is None or avg <= 0:
                    unavailable.add(s)
                elif Decimal(str(close)) >= Decimal(str(avg)) * Decimal("1.20"):
                    reason = "take-profit"
        if reason:
            c["close_exits"][s] = reason
        if reason or (monthly_ok and s not in c["targets"]):
            if s not in c["exit"]:
                c["exit"].append(s)
            c["trim"].pop(s, None)
            notes.append(f"{s}: {reason or 'monthly swap'} -> sell at next available open")
    return unavailable


def send_exits(c, hs, acct, live, notes, frozen=()):
    """매도 목록(교체로 빠진 봇 종목·🔴)을 시가 단일가 시장가로. 우리 익절 조건주문은 먼저 취소."""
    if not (c["exit"] or c["trim"]):
        return
    open_orders = orders(c, "OPEN")
    if open_orders is None:
        notes.append("Order history unavailable; exit orders deferred")
        return
    active = {o["symbol"] for o in open_orders}
    busy = {p["sym"] for p in c["psell"].values()}
    conds = [o for o in open_conds(c) if str(o.get("clientOrderId") or "").startswith(TAG)]
    for s in dict.fromkeys(c["exit"] + list(c["trim"])):
        if s not in c["sq"] or s in frozen or s in NEVER_SELL:
            continue
        h = hs.get(s)
        q = int(num(h["quantity"])) if h else 0
        if q <= 0:
            if not h and s in c["exit"]:
                c["exit"].remove(s)
            continue
        if s in active or s in busy or any(p["sym"] == s for p in c["pending"].values()):
            continue
        held = q
        reason = c["close_exits"].get(s, "swap") if s in c["exit"] else "trim"
        if reason == "trim":
            q = min(q, c["trim"][s])
        label = f"SELL {s} {h.get('name', '')} {q} sh at the open ({reason})"
        if not live:
            notes.append("would " + label)
            continue
        if any(call("DELETE", f"/api/v1/conditional-orders/{o['conditionalOrderId']}", acct=acct)[0]
               not in (200, 204) for o in conds if o["symbol"] == s):
            notes.append(f"{s}: old intraday conditional order still active, retry next open")
            continue
        body = {"clientOrderId": f"{BTAG}s{s}{now_kst():%y%m%d}"[:36], "symbol": s, "side": "SELL",
                "orderType": "MARKET", "timeInForce": "OPG", "quantity": str(q)}
        code, j = call("POST", "/api/v1/orders", body=body, acct=acct)
        oid = (j.get("result") or {}).get("orderId") if code in (200, 201) else None
        if not oid:
            notes.append(f"FAILED {label}: HTTP {code} {json.dumps(j)[:200]}")
            continue
        if oid in c["seen"]:
            continue  # Broker replay of a previously settled opening order.
        c["psell"][oid] = {"sym": s, "reason": reason, "held": held, "at": now_kst().isoformat(timespec="seconds")}
        notes.append("sent " + label)
        save(c)
        time.sleep(0.3)


def cmd_buy(quiet=False, force=False, show=False, intraday=False):
    c = cfg()
    live = c["mode"] == "live"
    if live and not show and combo_live():
        if not quiet:
            print("The combo bot is trading live. This older rotation stays off.")
        return
    if show or not live:
        c = copy.deepcopy(c)
    if intraday and (not live or "aplan" not in c):
        print("Today's A-plan buy requires hq toss aplan and hq toss live.")
        return
    if not c.get("buy", True) and not show:
        if not quiet:
            print("autobuy is OFF (turn on: hq toss autobuy on)")
        return
    is_open, prev = calendar(regular=intraday, opening=not intraday and not show, scheduled=quiet and not show)
    if intraday and (not is_open or not prev):
        print("Outside today's KR regular session or calendar unavailable. No DAY orders submitted.")
        return
    if not show and (not is_open or not prev):
        if not quiet:
            print("Outside the opening auction window or calendar unavailable -> no orders")
        return
    acct = account(c)
    hs = {h["symbol"]: h for h in holdings(c)}
    all_kr(c, hs)
    notes = []
    funding_ready = True
    if live:
        notes += settle_buys(c) + settle_sells(c) + collect(c, hs)
        if "aplan" in c:
            funding_ready = sync_contributions(c, notes)
            if funding_ready:
                notes += reconcile_aplan(c, hs)
        if not show:
            save(c)
    new_month = c.get("reb") != now_kst().strftime("%Y-%m") or not c.get("targets")
    listing = wait_fresh(c, prev) if new_month and not (show or intraday) else micro_list(c)
    lst, names, sig, red = listing
    universe = set(c["symbols"]) | set(c["sq"]) | set(c["targets"]) | set(lst[:int(c["n"])])
    frozen = frozen_stocks(universe)
    if frozen is None:
        print("KRX trading status unavailable. No rotation orders submitted.")
        return
    if intraday and sig != prev:
        print(f"Today's microcap list needs the {prev} close, received {sig}.")
        return
    ok = funding_ready and rebalance(c, hs, prev, notes, listing, frozen)[0]
    incomplete = queue_open_exits(c, hs, prev, red, ok, notes)
    if not show:
        if live and not intraday and not calendar(opening=True)[0]:
            save(c)
            print("Opening window ended. Pending signals kept for the next open.")
            return
        if not intraday:
            if live:
                save(c)  # persist signals before the first sell attempt
            send_exits(c, hs, acct, live, notes, frozen)
        if live:
            save(c)
    cash = krw_cash(acct)
    if cash is None:
        cash = 0.0
        notes.append("KRW buying power unavailable")
    budget = num(c["budget"])
    buys, head, cands, names = plan(c, hs, budget, cash, lst, names, red | incomplete, prev if intraday else None, frozen)
    if not funding_ready or not ok or not prev or sig != prev:
        buys = []
        if sig != prev:
            notes.append(f"Buy orders deferred: risk list {sig}, need {prev}")
    if show:
        print(head)
        for note in notes:
            print(note)
        print(f"latest list signal {sig}; this month's top {c['n']}:",
              ", ".join(f"{s} {names.get(s, s)}" for s in (c.get("targets") or lst[:int(c['n'])])))
        print("next to buy (new slots, then top-ups):", ", ".join(f"{s} {names.get(s, s)}" for s in cands) or "(none)")
        for s, n, q, lim, amt in buys:
            topup = " [top-up]" if s in hs else ""
            print(f"  would BUY {s} {n} {q} sh, limit {lim:,} (opening auction) = {amt:,.0f} KRW{topup}")
        if not buys:
            if not ok:
                print("  no buy until the fresh monthly signal is available")
            elif live and budget <= 0 < cash and "contributions" in c:
                print("  waiting for verified A-plan proceeds or a new bank deposit")
            elif live and budget <= 0 < cash:
                print("  cash is available, but the live sale budget is zero; reconcile past A-plan sells: hq toss aplan")
            else:
                print("  no eligible buy with the available funds, slots and prices")
        return
    if intraday:
        print(head)
        if not buys:
            for note in notes:
                print(note)
            print("No eligible DAY buy. Check strategy budget, waiting money, available slots and quotes.")
            return
        total = sum(b[4] for b in buys)
        for s, n, q, lim, amt in buys:
            topup = " [top-up]" if s in hs else ""
            print(f"  DAY BUY {s} {n} {q} sh x limit {lim:,} = {amt:,.0f} KRW{topup}")
        print(f"Maximum order amount {total:,} KRW. Type BUY to send these live DAY limit orders.")
        if input("> ").strip() != "BUY":
            print("No DAY orders submitted.")
            return
        # An interactive preview can remain open while the account or the session changes.
        if calendar(regular=True) != (True, prev):
            print("The regular session has changed. No DAY orders submitted.")
            return
        open_now = orders(c, "OPEN")
        held_now = {h["symbol"]: h for h in holdings(c)}
        funding_ready = sync_contributions(c, notes)
        save(c)
        cash_now = krw_cash(acct)
        if (not funding_ready or open_now is None or cash_now is None
                or total > min(num(c["budget"]), cash_now - num(c["wait"]))):
            print("Available cash or order status changed. Run hq toss today for a new plan.")
            return
        active = {o["symbol"] for o in open_now if o.get("side") in {"BUY", "SELL"}}
        if any(s in active or (s in hs) != (s in held_now) or
               any(num(hs.get(s, {}).get(key)) != num(held_now.get(s, {}).get(key))
                   for key in ("quantity", "averagePurchasePrice")) for s, *_ in buys):
            print("Holdings or pending orders changed. Run hq toss today for a new plan.")
            return
    timing = "DAY" if intraday else "OPG"
    tag = BTAG + "d" if intraday else BTAG
    trade_day = now_kst().date()
    for s, n, q, lim, amt in buys:
        topup = s in hs
        label = f"BUY {s} {n} {q} sh, limit {lim:,} ({timing}) = {amt:,.0f} KRW" + (" [top-up]" if topup else "")
        if not live:
            notes.append("would " + label)
            continue
        # The same symbol can have an initial buy and a top-up on the same day.
        order_tag = BTAG + "t" if topup else tag
        body = {"clientOrderId": f"{order_tag}{s}{trade_day:%y%m%d}"[:36], "symbol": s, "side": "BUY",
                "orderType": "LIMIT", "timeInForce": timing, "quantity": str(q), "price": str(lim)}
        code, j = call("POST", "/api/v1/orders", body=body, acct=acct)
        oid = (j.get("result") or {}).get("orderId") if code in (200, 201) else None
        if not oid:
            notes.append(f"FAILED {label}: HTTP {code} {json.dumps(j)[:200]}")
            continue
        c["pending"][oid] = {"sym": s, "name": n, "reserved": amt, "at": now_kst().isoformat(timespec="seconds")}
        if topup:
            c["pending"][oid]["topup"] = True
            if c.get("topup_sent", {}).get("date") != trade_day.isoformat():
                c["topup_sent"] = {"date": trade_day.isoformat(), "symbols": []}
            c["topup_sent"]["symbols"].append(s)
        c["budget"] = round(num(c["budget"]) - amt)
        if s not in c["symbols"]:
            c["symbols"] = sorted(set(c["symbols"]) | {s})
        notes.append("sent " + label)
        save(c)
        time.sleep(0.3)
    if live:
        save(c)
    head2 = "LIVE" if live else "PAPER (nothing sent)"
    if notes:
        if live:
            balance = f"budget left {num(c['budget']):,.0f} KRW · waiting TP money {num(c.get('wait')):,.0f} KRW"
        else:
            balance = f"paper cash after proposed buys {cash - sum(b[4] for b in buys):,.0f} KRW"
        msg = "\n".join(notes) + "\n" + balance
        log(f"[{head2} buy]\n{msg}")
        notify(f"토스 자동 매매 {'실행' if live else '모의'}", msg)
    elif not quiet:
        print(f"[{head2}] {head}\nnothing to buy")


def cmd_fills():
    f = cfg().get("fills") or []
    if not f:
        print("no fills recorded yet")
        return
    for x in f[-30:]:
        s = "-" if x.get("slip") is None else f"{x['slip']:+.2f}%"
        print(f"{x['d']} {x['side']:4s} {x['sym']} {x['q']:>6} at {x['px']:>10,.0f}  open {x.get('open') or 0:>10,.0f}  slippage {s}")
    v = [x["slip"] for x in f if x.get("slip") is not None]
    if v:
        print(f"\naverage slippage vs open: {sum(v) / len(v):+.2f}% over {len(v)} fills (backtest assumes +0.50% per side)")


def main():
    a = sys.argv[1:] or ["check"]
    c = cfg()
    if a[0] == "key":
        cmd_key()
    elif a[0] == "check":
        cmd_check()
    elif a[0] == "pick" and len(a) > 1 and a[1] == "all":
        hs = holdings(c)
        c["all_kr"] = True
        c["symbols"] = sorted({h["symbol"] for h in hs})
        save(c)
        print(f"ALL domestic stocks are quant stocks now ({len(hs)}): " + " ".join(c["symbols"]))
        print("Stocks you buy later are added automatically. US stocks are never touched. Undo: hq toss pick")
    elif a[0] == "pick":
        c["all_kr"] = False
        save(c)
        cmd_pick()
    elif a[0] == "list":
        print("quant stocks:", "ALL domestic" if c.get("all_kr") else "", " ".join(c["symbols"]) or "(none)", "| mode:", c["mode"], "| tp:", c["tp"])
    elif a[0] == "tp":
        cmd_tp(quiet="--quiet" in a)
    elif a[0] in ("live", "paper"):
        c["mode"] = a[0]
        save(c)
        print("mode ->", a[0].upper(), "(live = real orders)" if a[0] == "live" else "(prints only)")
    elif a[0] == "buy":
        cmd_buy(quiet="--quiet" in a, force="--force" in a)
    elif a[0] == "plan":
        cmd_buy(show=True)
    elif a[0] == "aplan":
        cmd_aplan()
    elif a[0] == "today":
        cmd_buy(intraday=True)
    elif a[0] == "fills":
        cmd_fills()
    elif a[0] == "rebalance":
        c["resize_due"] = True
        save(c)
        print("Monthly holdings will be checked at the next open; the current month keeps its dated targets and cash hold.")
    elif a[0] == "autobuy" and len(a) > 1 and a[1] in ("on", "off"):
        c["buy"] = a[1] == "on"
        save(c)
        print("autobuy ->", a[1].upper())
    elif a[0] == "refill":
        print("Microcap 10 holds take-profit cash until the next monthly rotation.")
    elif a[0] == "log":
        os.system(f"tail -n 40 {LOG}")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
