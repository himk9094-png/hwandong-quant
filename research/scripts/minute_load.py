"""따로 받은 분봉 묶음(hwandong-minute-data.zip)을 연구 코드가 읽는 모양으로 푼다.

  python minute_load.py <zip 을 푼 폴더>   → m5kr/ kr60/ m5s/ m1s/ 를 만든다
5분봉·1분봉은 야후가 최근 60일·30일만 주기 때문에 다시 받을 수 없다.
"""
import json
import os
import pickle
import sys

import pandas as pd

P = sys.argv[1]
M = json.load(open(f"{P}/meta.json", encoding="utf-8"))
rd = lambda f: pd.read_parquet(f"{P}/{f}")


def split(x, key="code"):
    out = {}
    for c, z in x.groupby(key, observed=True):
        out[str(c)] = z.drop(columns=key).set_index("t").astype(float)
    return out


for k in ("m5kr", "kr60", "m5s", "m1s"):
    os.makedirs(k, exist_ok=True)
R = split(rd("kr_5m.parquet"))
S = {k: {tuple(x) for x in v} for k, v in M["S"].items()}
pickle.dump((R, S, M["D"]), open("m5kr/d2.pkl", "wb"))
pickle.dump(({c: R[c] for c in M["first"] if c in R}, S, M["D"]), open("m5kr/d.pkl", "wb"))
H = split(rd("kr_1h.parquet"))
pickle.dump((H, rd("h_days.parquet")), open("m5kr/h.pkl", "wb"))
pickle.dump(split(rd("kr_1h_sector.parquet")), open("kr60/d.pkl", "wb"))
L = split(rd("kr_5m_limitup.parquet"))
for c in M["m5s"]:
    z = L.get(c, R.get(c))
    if z is not None:
        z = z.copy()
        z.columns = list("ohlcv")
        z.to_pickle(f"m5s/{c}.pkl")
for k, z in split(rd("kr_1m_limitup.parquet"), "key").items():
    z.to_pickle(f"m1s/{k}.pkl")
print("5분봉", len(R), "1시간봉", len(H), "상한가 5분봉", len(M["m5s"]), "1분봉", len(os.listdir("m1s")))
