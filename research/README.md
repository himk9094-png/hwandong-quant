# 연구 코드

`STRATEGIES.md`의 숫자를 낸 코드다. 빠르게 시험하려고 짧게 쓴 것이라 앱과 봇에는 쓰이지 않는다. 어떤 전략이 어느 파일인지는 `STRATEGIES.md`의 코드 칸을 본다.

## 돌리는 법

```bash
git worktree add store origin/data                              # 저장소 맨 위에서 한 번. 국내 시세·재무·공시
pip install -r requirements.txt pyarrow numba scikit-learn lightgbm
cd research/scripts                                             # 반드시 이 폴더 안에서
python etfget.py && python etfget2.py && python usget.py        # 국내·미국 ETF와 미국 주식 일봉 (네이버, 3분)
python coinget.py && python c1h.py                              # 코인 일봉·4시간봉·1시간봉 (바이낸스, 8분)
python fund.py                                                  # 코인 펀딩비
python trade.py                                                 # 잘 도는지 보는 용도 (1분)
```

- 많은 파일이 다른 파일의 앞부분을 글자로 읽어 그대로 실행한다(`open("trade.py").read()`). 그래서 **파일 이름과 줄 순서를 바꾸면 다른 파일이 깨진다.** 고칠 때는 새 파일로 복사한다.
- `.pkl`과 `.npz`는 계산 결과다. 저장소에 없으니 아래 표에서 그 자료를 만드는 파일을 먼저 돌린다. 몇 개는 30분 넘게 걸리고 메모리를 6GB까지 쓴다.
- 5분봉과 1분봉은 다시 받을 수 없다. 주인이 따로 받은 `hwandong-minute-data.zip`을 풀고 `python minute_load.py <폴더>`를 돌린다.
- 2026-12-20과 12-27의 초소형 연구(`bt10`, `tp10`과 거기서 이어지는 파일)는 손절 기능이 들어가기 전 엔진에 맞춰져 있어 `older/engine_1227/`을 쓴다. 지금 엔진으로 다시 볼 때는 새로 짠다.
- 네이버 일봉은 한 번에 3,000일까지만 준다. 2014년 10월부터다.
- `fut2.py`, `fut80.py`, `t80.py`, `hf.py`는 `ext/pysystemtrade`에 robcarver17/pysystemtrade 저장소가, `ao.py`는 `ext/wonyotti-viewer`에 워뇨띠 공개 체결 자료가 있어야 한다.
- `fut2.py`와 `hf.py`가 쓰던 옛 `fut.py`는 나중에 같은 이름의 국내 선물 코드로 덮어써졌다. 미국 선물을 다시 볼 때는 `fut80.py`를 쓴다.
- 리눅스에서 돌렸다. 윈도우에서는 여러 프로세스를 쓰는 파일(`multiprocessing`)이 멈출 수 있다. 그때는 WSL에서 돌린다.

## 자주 볼 전략을 처음부터 끝까지 돌리는 순서

| 전략 | 순서 |
|---|---|
| 강화 슈퍼퀄리티 | `bkprep` → `hlprep` → `pred3` → `panic3` → `sleeves` → `sqprep` → `combo` → `combo2` → `combo3` → `robust` |
| 50:50 (위에 이어서) | `utd.mjs` → `utk.mjs` → `nok` → `coinmix` → `coinmix2` → `chk50` |
| 반도체 낮밤 | `etfget` `etfget2` `usget` → `etf3` → `etf4` → `etf6` → `etf7` |
| 소형 슈퍼가치 스윙 | `fs` → `sw` → `sw2` → `opt` |
| 급락날 역추세 | `bkprep` → `hlprep` → `pred3` → `rsi` → `panic` → `panic2` → `panic3` |

앱에 실제로 쓰는 계산은 여기가 아니라 `backtest/mix50.py`와 `backtest/daynight.py`다.

## 새 시험을 더할 때

1. 새 파일로 만든다. Claude Code는 `research/claude/`, Antigravity는 `research/gemini/` 아래에 둔다.
2. 파일 맨 위에 규칙, 기간, 비용을 적는다.
3. 끝나면 `STRATEGIES.md`에 한 줄을 더한다. 졌어도 적는다.

`older/`에는 다른 브랜치에 남아 있던 초소형주 재현·공시 연구 두 개와, 12-27 엔진이 들어 있다.

## 파일 목록

### 2026-12-20 · 초소형 봇 점검, 거래정지 공시 거르기

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `bt10.py` |  |  | `bt10.pkl` |
| `paper_replay.py` |  |  | `paper_eq.pkl` |
| `paper_replay2.py` |  | `bt10.pkl` |  |
| `prec.py` | `bt10` |  |  |
| `prec2.py` | `bt10` |  |  |
| `prec3.py` | `bt10` |  |  |
| `final.py` | `bt10` |  |  |

### 2026-12-27 · 초소형 대체 전략, 교체 주기, 볼린저·매물대, 손절

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `tp10.py` |  |  |  |
| `law.py` | `tp10` |  |  |
| `law2.py` | `tp10` |  |  |
| `alt.py` | `tp10` |  | `alt.pkl` `rk.pkl` |
| `an.py` |  | `alt.pkl` |  |
| `fin.py` | `alt` | `rk.pkl` |  |
| `sea.py` | `fin` |  |  |
| `new.py` | `alt` |  | `new.pkl` `rkn.pkl` |
| `an2.py` | `new` | `new.pkl` |  |
| `bug.py` | `new` | `rkn.pkl` |  |
| `new2.py` | `alt` |  | `new2.pkl` `rkn2.pkl` |
| `an3.py` | `new2` | `new2.pkl` |  |
| `tim.py` | `new2` | `rkn2.pkl` |  |
| `vp.py` | `new2` |  | `vp.pkl` |
| `bb.py` | `new2` |  | `bb.pkl` |
| `bb2.py` | `bb` |  |  |
| `tr.py` | `bb2` `vp` |  | `C.pkl` `T.pkl` |
| `tr2.py` | `tr` | `T.pkl` |  |
| `up.py` | `bb2` |  | `up.pkl` |
| `mic.py` | `tr` |  | `Cm.pkl` `Tm.pkl` |
| `mic2.py` | `mic` | `Cm.pkl` `Tm.pkl` |  |
| `dil.py` | `mic` |  |  |
| `rec.py` | `tp10` |  |  |
| `wk.py` | `tr` |  | `Cw.pkl` `Tw.pkl` |
| `eff.py` |  |  |  |
| `lsv.py` | `tr` |  | `Cl.pkl` `Tl.pkl` |
| `chk.py` |  | `docs/smallcap.json` |  |
| `slchk.py` |  |  |  |
| `sq.py` | `slchk` |  |  |
| `sq2.py` | `slchk` | `docs/seasonality/S.json` |  |

### 2026-12-28 · 슈퍼퀄리티 강화 1차, ETF

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `trade.py` |  |  |  |
| `sq3.py` | `trade` |  |  |
| `etfget.py` |  |  | `etf/{c}.pkl` |
| `etf.py` |  | `etf/{c}.pkl` |  |
| `etfget2.py` |  |  | `etf/{c}.pkl` |

### 2026-12-28 · 터틀

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `turtle_.py` |  | `etf/{c}.pkl` |  |
| `coinget.py` |  |  | `etf/{s}_{iv}.pkl` |
| `t1.py` | `turtle_` |  |  |
| `t2.py` | `turtle_` |  |  |
| `t3.py` | `turtle_` |  |  |
| `t4.py` | `turtle_` |  |  |
| `usget.py` |  |  | `etf/{t}.pkl` |
| `us1.py` | `turtle_` | `etf/{s}_4h.pkl` `etf/{t}.pkl` |  |
| `us2.py` | `us1` | `etf/{t}.pkl` |  |
| `fut2.py` | `fut` | `adjusted_prices_csv/{k}.csv` `csvconfig/instrumentconfig.csv` `etf/{t}.pkl` |  |
| `fut80.py` |  | `adjusted_prices_csv/{c}.csv` `multiple_prices_csv/{c}.csv` |  |
| `t80.py` | `fut80` |  |  |
| `c1h.py` |  |  | `etf/{s}_{iv}.pkl` |
| `h1.py` | `turtle_` |  |  |
| `hf.py` | `fut` | `adjusted_prices_csv/{c}.csv` `multiple_prices_csv/{c}.csv` |  |

### 2026-12-28 · 단타 기법, cis·워뇨띠

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `dt.py` |  |  |  |
| `dus.py` |  | `etf/{t}.pkl` |  |
| `dt2.py` | `dt` |  |  |
| `dus2.py` | `dus` |  |  |
| `pr.py` | `turtle_` | `etf/{s}_4h.pkl` |  |
| `cis.py` | `dt` | `etf/069500.pkl` |  |
| `cist.py` | `dus` |  |  |
| `cist2.py` | `cist` |  |  |
| `eth2.py` | `cist` `us1` | `etf/{t}.pkl` |  |
| `ao.py` |  |  |  |
| `e5.py` |  |  | `etf/ETH_5m.pkl` |
| `wy.py` |  | `etf/ETH_5m.pkl` |  |
| `s5.py` |  |  | `etf/SOL_5m.pkl` |
| `wys.py` |  | `etf/SOL_5m.pkl` |  |

### 2026-12-28 · 코인 선물 롱·숏, 레버리지, 나눠 사기, UT봇

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `fund.py` |  |  | `etf/{s}_fund.pkl` |
| `ls.py` |  | `etf/{s}_4h.pkl` `etf/{s}_fund.pkl` |  |
| `fk.py` |  |  | `etf/ETHF_4h.pkl` |
| `lev.py` |  | `etf/ETHF_4h.pkl` `etf/ETH_4h.pkl` `etf/ETH_fund.pkl` |  |
| `mk.py` |  |  | `etf/ETHM_4h.pkl` |
| `lev2.py` |  | `etf/ETHF_4h.pkl` `etf/ETHM_4h.pkl` `etf/ETH_4h.pkl` `etf/ETH_fund.pkl` |  |
| `add.py` | `lev2` |  |  |
| `ethls.mjs` |  |  |  |
| `p.mjs` |  |  |  |
| `ut.mjs` |  |  |  |

### 2026-12-30 · 이동평균·RSI, 업종 대표주, 4시간봉, 스윙

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `mr.py` | `cis` | `etf/069500.pkl` |  |
| `mr3.py` | `etf` |  |  |
| `mr2.py` | `trade` |  |  |
| `sec.py` |  |  | `sector.json` |
| `secbt.py` | `mr` | `etf/069500.pkl` |  |
| `k60.py` | `secbt` |  | `kr60/d.pkl` |
| `chkh.py` | `h4` |  |  |
| `h4.py` | `secbt` | `kr60/d.pkl` | `kr60/R{h}.pkl` |
| `half.py` | `secbt` |  |  |
| `c731.py` |  |  |  |
| `kut.py` | `h4` | `kr60/d.pkl` |  |
| `fs.py` | `trade` |  | `fs.pkl` |
| `sw.py` | `fs` |  | `sw.pkl` |
| `swr.py` |  | `sw.pkl` |  |
| `sw2.py` | `sw` |  |  |
| `opt.py` | `fs` |  | `opt.pkl` |
| `optr.py` |  | `opt.pkl` |  |
| `opt2.py` |  | `opt.pkl` | `plat.pkl` |
| `opt3.py` | `opt` |  |  |
| `wk5.py` | `trade` |  |  |

### 2026-12-31 · 유동성 종목, 당일 매매, 유동적인 익절

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `prep.py` | `trade` |  | `liq.npz` |
| `liqb.py` |  | `liq.npz` |  |
| `liq.py` | `liqb` |  | `liq.pkl` |
| `mkliq.py` | `liqb` `opt` |  |  |
| `dayt.py` | `liqb` |  | `dayt.pkl` |
| `dayt2.py` | `dayt` |  |  |
| `flex.py` | `liqb` |  | `flex.pkl` |
| `flexr.py` |  | `flex.pkl` |  |

### 2026-12-31 · 차트 패턴

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `get5.py` |  | `liq.npz` | `m5kr/d.pkl` |
| `pat5.py` |  | `m5kr/d.pkl` | `m5kr/x.pkl` |
| `cond5.py` | `pat5` |  | `m5kr/c.pkl` |
| `flag5.py` | `cond5` | `m5kr/c.pkl` |  |
| `yr5.py` |  | `m5kr/c.pkl` `m5kr/d.pkl` `m5kr/x.pkl` |  |
| `p15.py` | `pat5` | `m5kr/d.pkl` | `m5kr/p{mins}.pkl` |
| `get6.py` |  | `m5kr/d.pkl` | `m5kr/d2.pkl` `m5kr/h.pkl` |
| `deep.py` | `cond5` | `m5kr/c.pkl` `m5kr/d.pkl` |  |
| `wide.py` |  | `m5kr/d.pkl` `m5kr/d2.pkl` | `m5kr/wb.pkl` |
| `h3.py` |  | `m5kr/h.pkl` |  |
| `many.py` | `p15` | `m5kr/d2.pkl` `m5kr/h.pkl` | `m5kr/many{mins}.pkl` |
| `judge.py` |  | `m5kr/d2.pkl` `m5kr/h.pkl` `m5kr/many{mins}.pkl` | `m5kr/judge.pkl` |
| `patd.py` | `flex` |  | `patd.pkl` |
| `flagd.py` | `patd` |  |  |
| `prepm.py` | `trade` |  | `liqm.npz` |
| `allin.py` | `patd` | `liqm.npz` | `allin.pkl` |
| `allin2.py` | `allin` | `etf/069500.pkl` |  |
| `hi250.py` | `allin` |  |  |

### 2026-12-31 · 거름망과 매수 타이밍, 코스피만

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `filt.py` | `trade` |  | `filt.pkl` |
| `filtr.py` |  | `filt.pkl` |  |
| `wait.py` | `filt` |  | `wait.pkl` |
| `kfilt.py` | `trade` |  | `kfilt.pkl` |
| `kwait.py` | `kfilt` |  | `kwait.pkl` |
| `kfiltr.py` |  | `kfilt.pkl` |  |
| `kbase.py` | `trade` |  |  |
| `kq.py` | `kfilt` |  |  |

### 2026-12-31 · 책 목차 조합, 반도체 낮밤, 선물

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `bkprep.py` | `trade` |  | `bk.npz` |
| `bk.py` |  | `bk.npz` |  |
| `bk1.py` | `bk` |  |  |
| `bk2.py` | `bk` |  | `bk2.pkl` |
| `bk2r.py` |  | `bk2.pkl` |  |
| `bk3.py` | `bk2` | `etf/SPY.pkl` |  |
| `etfon.py` |  |  | `etfon.pkl` |
| `etf2.py` |  | `etf/{c}.pkl` |  |
| `etf3.py` |  | `etf/{c}.pkl` | `etf3.pkl` |
| `etf4.py` | `etf3` |  |  |
| `etf5.py` | `etf4` | `bk.npz` |  |
| `etf6.py` | `etf4` |  | `etf6.pkl` |
| `etf7.py` | `etf6` |  |  |
| `fut_dl.py` |  |  | `fut200.pkl` |
| `fut.py` |  | `fut200.pkl` |  |

### 2026-12-31 · 상한가, 체결강도

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `hlprep.py` | `trade` |  | `hl.npz` |
| `sang.py` |  | `bk.npz` `hl.npz` | `sang.pkl` |
| `sang2.py` |  | `bk.npz` `sang.pkl` | `sang_q.pkl` |
| `m5dl.py` |  | `bk.npz` `sang.pkl` |  |
| `sang5.py` |  | `bk.npz` `sang.pkl` | `sang5.pkl` |
| `sang6.py` |  | `bk.npz` `sang5.pkl` `sang_q.pkl` |  |
| `proxy.py` |  |  |  |
| `str5.py` |  | `bk.npz` `sang.pkl` | `str_r.pkl` `str_t.pkl` |
| `m1.py` |  | `bk.npz` `sang.pkl` |  |
| `truec.py` |  | `bn5/{s}-{m}.pkl` |  |
| `m1b.py` |  | `bk.npz` `sang.pkl` |  |
| `mfe.py` |  | `bk.npz` `sang.pkl` |  |

### 2026-12-31 · 머신러닝 예측, 유튜브 전략, 세력주

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `pred.py` |  | `bk.npz` `hl.npz` | `pred.pkl` |
| `predr.py` |  | `bk.npz` `pred.pkl` |  |
| `noise.py` |  |  |  |
| `noise2.py` |  | `bk.npz` `hl.npz` `m5s/{s}.pkl` | `noise2.pkl` |
| `pred2.py` | `pred` |  | `pred2_{NR}.pkl` |
| `pr2.py` |  | `bk.npz` |  |
| `pred3.py` | `pred2` |  | `path.npz` `pred3.pkl` |
| `cut.py` |  | `bk.npz` `path.npz` `pred3.pkl` | `cut.pkl` |
| `pred4.py` | `pred2` |  | `path.npz` `pred4.pkl` |
| `cut2.py` | `cut` | `etf/069500.pkl` `pred4.pkl` | `cut2.pkl` |
| `vid.py` |  | `bk.npz` `hl.npz` |  |
| `vidp.py` | `trade` | `etf/069500.pkl` |  |
| `vidx.py` | `cut` `vid` |  |  |
| `sr.py` | `pred2` |  | `sr.pkl` |
| `sr2.py` | `pred2` |  |  |
| `srx.py` |  | `sr.pkl` |  |

### 2027-01-01 · 급락날 역추세, 강화 슈퍼퀄리티

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `rsi.py` | `vid` |  |  |
| `panic.py` | `rsi` | `etf/{c}.pkl` | `panic.pkl` |
| `panic2.py` | `cut` `panic` |  | `panic2.pkl` |
| `panic3.py` | `panic2` |  |  |
| `sqprep.py` | `filt` |  | `sq.npz` `sq.pkl` `sqapp.pkl` |
| `sleeves.py` | `panic3` |  | `sleeves.pkl` |
| `combo.py` | `filt` |  | `sqv.pkl` |
| `combo2.py` | `combo` | `sleeves.pkl` | `sqv2.pkl` |
| `combo3.py` |  | `sleeves.pkl` `sqv.pkl` `sqv2.pkl` | `combo3.pkl` |
| `robust.py` | `combo` `combo3` |  | `robust.pkl` |
| `mlc.py` | `combo` `combo3` `cut` | `bk.npz` `pred2_0.12.pkl` `pred3.pkl` |  |

### 2027-01-01 · 주식 + 코인, 4년 주기

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `nok.py` |  | `robust.pkl` |  |
| `utd.mjs` |  |  | `ut_eq.json` |
| `utk.mjs` |  |  | `utk.json` |
| `coinmix.py` |  | `robust.pkl` `utk.json` |  |
| `coinmix2.py` | `coinmix` |  |  |
| `cyc.py` |  | `cm_{c}.csv` `kd_{s}.json` | `cyc.pkl` |
| `cyc2.mjs` |  |  | `cyc2.json` |
| `cyc2.py` |  | `cyc.pkl` `cyc2.json` |  |
| `cyc3.py` | `coinmix` `coinmix2` `cyc2` | `cyc2.json` |  |
| `chk50.py` | `coinmix` `coinmix2` |  |  |

### 도구

| 파일 | 불러 쓰는 코드 | 읽는 자료 | 만드는 자료 |
|---|---|---|---|
| `minute_load.py` |  |  |  |
