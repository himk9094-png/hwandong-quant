# 환동퀀트: AI 작업 안내

Claude Code와 Antigravity(제미나이)가 함께 읽는 안내문이다. Antigravity는 이 파일을, Claude Code는 이 파일을 불러오는 `CLAUDE.md`를 자동으로 읽는다. 규칙을 바꿀 때는 이 파일만 고친다.

국내 주식·코인 퀀트 앱(GitHub Pages), 알림(ntfy), 서울 서버의 실제 자동매매 봇이 한 저장소에 있다.

## 절대 어기지 않을 것

1. **진짜 돈이 걸린 봇의 규칙은 주인이 채팅에서 분명히 "해"라고 한 것만 바꾼다.** 새 전략은 항상 백테스트 → 모의투자 → 주인 승인 → 실전 순서로 간다.
2. 아래 파일은 봇이 읽거나 서버에 설치되는 것이라 고치면 **실제 주문이 바뀐다.** 고치기 전에 주인에게 묻고, `server` 검사를 통과시킨다.
   - `server/toss.py`, `server/combo.py`, `server/install.sh`, `server/micro_now.json`, `server/combo_now.json`(만드는 곳 `backtest/combo_now.py`), `utbot/install.sh`
   - `docs/smallcap.json`의 종목 목록, 그리고 그 목록을 만드는 `backtest/smallcap.py`, `smallcap_app.py`, `listing_risk.py`, `micro_now.py`
   - `config.json`, `.github/workflows/micro.yml`
3. **주인이 직접 고른 종목은 교체하지 않는다.** +20% 매도 규칙만 적용한다. 해외 주식과 ETF는 봇이 건드리지 않는다.
   - **한국전력(015760)은 봇이 절대 팔지 않는다**(2027-01-01 주인 지시). +20% 규칙도 적용하지 않는다. `server/toss.py`의 `NEVER_SELL`이며, 주인이 빼라고 할 때만 뺀다.
   - 자동매매는 국내 주식에서만 한다(2027-01-01 주인 결정).
4. 토스·바이낸스·GitHub 키를 묻거나, 읽거나, 파일·채팅·커밋에 적지 않는다. 키는 주인이 서버 터미널에만 넣는다. 거래소 키는 출금 권한을 끈다. 키, 토큰, 계좌가 나올 수 있는 단계에서는 먼저 "민감한 정보가 포함될 수 있습니다"라고 알린다.
5. **이 저장소는 공개다.** 잔고, 매수 수량, 평단, 개인 정보, 유료 자료, 분봉 묶음을 올리지 않는다.
6. 실제 주문을 내는 명령(`hq toss live`, `hq toss today` 등)과 서버 접속은 AI가 하지 않는다. 주인에게 명령을 알려 주기만 한다.
7. **시험하다가 주인 폰으로 알림을 보내지 않는다.** 직접 돌릴 때는 아래처럼 알림을 끈다.
   - `python -m backtest.mix50 --dry`, `backtest.daynight --dry`, `backtest.paper --dry`, `backtest.smallcap_app --no-alert`, `pipeline.main --demo`
   - `NTFY_DRY=1 node coin/build.mjs`, `backtest.ntfy_microcap_paper`는 `--publish`를 빼고

코인 원칙(주인): 비트코인은 사지 않는다. 첫 투입은 자금의 10~25%. 이더와 솔라나만 본다.

## 주인과 말하는 법

- 한국어로 짧게. 결론부터 말하고 어려운 말은 풀어 쓴다.
- 안 되는 것은 안 된다고 말하고, 지시에 문제가 있거나 더 나은 길이 있으면 바로 말한다. 듣기 좋은 말을 하지 않는다.
- **해 보지 않고 단정하지 않는다.** 전략이나 API가 되는지 물으면 직접 확인하거나 백테스트한 뒤에 답한다.
- 한 가지 지표나 패턴에 매달리지 말고 여러 조합을 다 돌린 뒤 전체를 놓고 판단한다.
- **숫자는 앱 화면과 같은 기준으로 먼저 말한다.** 말하기 전에 `python tools/app_numbers.py`를 돌린다. 앱에 없는 숫자면 그렇다고 밝힌다.
- 물을 것은 모아서 한 번에. 주인은 낮에 폰을 못 본다.

## 먼저 읽을 것

| 파일 | 내용 |
|---|---|
| `STRATEGIES.md` | 해 본 전략 전부와 결과, 아직 안 해 본 아이디어. **새 시험 전에 꼭 찾아본다** |
| `notes/BACKLOG.md` | 지금 상태, 할 일, 주인이 정할 것 |
| `notes/WORKFLOW.md` | 두 AI가 나눠 일하는 법 |
| `README.md` | 봇 규칙, 자동 실행 시각, 서버 명령, 자료와 계산 방법 |
| `research/README.md` | 연구 코드 돌리는 법과 파일 목록 |
| `notes/toss-api.md`, `notes/kang-strategies.md` | 토스 API 조사, 강환국 전략 정의 (2026-11-18 조사라 쓰기 전에 공식 문서로 다시 확인) |

## 폴더

| 폴더 | 내용 |
|---|---|
| `backtest/` | 국내 주식 백테스트 엔진(`smallcap.py`), 앱 자료 만들기, 모의투자(`mix50.py`, `daynight.py`, `paper.py`, `ntfy_microcap_paper.py`) |
| `coin/` | 코인 신호와 모의투자 (Node) |
| `pipeline/` | 매일 아침 시세·재무 → 점수·신호 → 앱과 알림 |
| `docs/` | 앱 화면. **main에 올리면 바로 배포된다** |
| `server/`, `utbot/` | 서울 서버의 토스 봇, 바이낸스 봇. 주인이 `hq update`를 해야 서버에 반영된다 |
| `server/combo.py` | 조합 봇(`hq combo`): 반도체 낮밤 30 + 강화 퀄리티 30 + 현금 40(2027-01-01 주인 결정). 시가·종가 단일가로만 주문하고, 자기가 산 주식만 판다. `hq combo live`는 토스 계좌의 원화 현금을 매일 읽어 입금·직접 판 돈까지 알아서 포함하고 월초에 다시 나눈다. 처음엔 꺼져 있고 모의·실전은 주인이 켠다 |
| `research/` | 전략 연구 코드 200여 개 |
| `store/` | 시세·재무·공시 자료. `data` 브랜치를 꺼내 놓는 자리이고 main에는 올리지 않는다 |

## 준비

```bash
git clone https://github.com/himk9094-png/hwandong-quant.git   # 자료까지 약 500MB. 한글 없는 경로에 받는다
cd hwandong-quant
git worktree add store origin/data        # 시세·재무·공시. 자료 갱신은 git -C store pull origin data
pip install -r requirements.txt pyarrow   # 파이썬 3.12 이상, Node 18 이상
```

**윈도우에서는 먼저 `setx PYTHONUTF8 1`을 하고 터미널을 새로 연다.** 안 하면 한글 파일을 읽다가 오류가 난다. 서버용 `.sh`는 리눅스에서만 돈다.

## 검사

```bash
python -m unittest discover -s server      # 토스 봇. 반드시 저장소 맨 위에서
python -m unittest backtest.test_mix50 backtest.test_daynight backtest.test_seasonality backtest.test_listing_risk
node --test coin/paper.test.mjs
python -m pipeline.main --demo             # 가짜 자료로 앱 자료 전체 만들기
python -m http.server -d docs              # http://localhost:8000 에서 앱 보기
```

`backtest/`나 `coin/`을 고쳤으면 앱 숫자가 바뀌었는지도 본다. 일부러 바꾼 것이 아니면 같아야 한다.

## 백테스트 규칙

- 전날 종가로 신호를 내고 **다음 날 시가**에 산다. 그날 알 수 없는 값(그날 종가, 아직 공시되지 않은 재무)을 쓰지 않는다.
- 소형주 밀림은 한쪽 0.5%, 수수료 0.015%, 매도세는 연도별(`S.sell_tax`). 상장폐지 종목을 넣고, 지금 퇴출 기준에 못 미치는 순위는 과거에서도 뺀다.
- 비교 대상은 KODEX200 그냥 보유다.
- 앞 기간(~2020)으로 고르고 뒤 기간(2021~)으로 확인한다. 교체일을 여러 날로 밀어 평균을 같이 낸다. 시험한 조합 수를 적는다.
- 결과가 너무 좋으면 먼저 의심한다. 미래 값이 새지 않았는지, 몇 번의 매매가 수익 전부는 아닌지, 밀림을 두 배로 해도 남는지 본다.
- 끝나면 졌어도 `STRATEGIES.md`에 한 줄을 더한다.

## Git

- GitHub 자동 작업이 하루에도 여러 번 main에 커밋한다. 올리기 전에 `git pull --rebase origin main`을 한다. `docs/*.json`과 `server/micro_now.json`이 부딪치면 항상 저쪽(main) 것을 쓴다.
- 작업은 브랜치에서 한다. Claude Code는 `claude/주제`, Antigravity는 `gemini/주제`. 다른 AI의 브랜치에 커밋하지 않는다.
- `git add -A` 대신 고친 파일만 더한다. `git push --force`를 main, data에 쓰지 않는다.
- `data`, `server`, `paper-microcap-state` 브랜치는 자동 작업이 쓴다. 지우거나 합치지 않는다.
