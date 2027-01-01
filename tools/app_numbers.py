"""앱 화면에 지금 보이는 백테스트 숫자를 그대로 꺼낸다. 주인에게 숫자를 말하기 전에 돌린다.

  python tools/app_numbers.py            # 봇 설정, 모의투자, 팩터 전략 표
  python tools/app_numbers.py 6 Q 20 20  # 전략번호 교체주기(Q·M·W) 종목수 익절%
"""
import json
import pathlib
import sys

D = pathlib.Path(__file__).resolve().parents[1] / "docs"
load = lambda p: json.loads((D / p).read_text(encoding="utf-8"))
sys.stdout.reconfigure(encoding="utf-8")

J = load("smallcap.json")
G = {(a["red"], a["tp"], a["s"], a["f"], a["n"], a["r"]): a for a in J["grid"] if a.get("b", "S") == "S"}


def late(y):
    v, k = 1.0, 0
    for a, b in y.items():
        if a >= "2021" and b is not None:
            v, k = v * (1 + b / 100), k + 1
    return (v ** (1 / k) - 1) * 100 if k else float("nan")


def show(s, f, n, tp, r=0):
    a = G.get((1, tp, s, f, n, r))
    return f"{a['cagr']:.1f}/{a['mdd']:.0f} (21년~ {late(a['y']):.1f})" if a else "없음"


if len(sys.argv) == 5:
    s, f, n, tp = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(J["names"][str(s)], f, f"{n}종목 익절 {tp}%:", show(s, f, n, tp), "| 희석 공시 빼면", show(s, f, n, tp, 1))
    sys.exit()

print(f"자료 기준일 {J['grid_asof']} · 연수익/최대낙폭(%) · 소형주, 위험 공시 빼기, 희석 공시 포함")
print("실제 봇 설정(초소형 10 · 매월 · +20%):", show(0, "M", 10, 20))
m = load("mix50.json")["bt"]
for k, name in (("mix", "50:50 모의"), ("stock", "강화 슈퍼퀄리티만"), ("coin", "이더 UT 롱만"), ("k200", "KODEX200 보유")):
    print(f"{name} (2018~): {m[k]['cagr']:.1f}/{m[k]['mdd']:.0f}")
d = load("daynight.json")
for a in d["acc"]:
    print(f"반도체 {a['name']} (2016-10~): {a['bt']['cagr']:.1f}/{a['bt']['mdd']:.0f}")
print("\n번호 전략 | 분기 익절없음 | 분기 +20% | 매월 익절없음 | 매월 +20% (20종목)")
for s in J["order"]:
    print(f"{s:>2} {J['names'][str(s)]} |", " | ".join(show(s, f, 20, tp) for f in "QM" for tp in (0, 20)))
