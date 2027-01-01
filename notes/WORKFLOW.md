# Claude Code와 Antigravity가 나눠 일하는 법

**Claude Code가 이끈다. Antigravity는 따로 다시 계산해서 틀린 곳을 찾는다.** 퀀트에서 가장 비싼 실수는 틀린 백테스트를 믿는 것이다. 그래서 둘이 코드를 반씩 쓰는 것보다, 한쪽 결과를 다른 쪽이 코드를 안 보고 다시 내는 쪽이 낫다.

| 일 | Claude Code | Antigravity (제미나이) |
|---|---|---|
| 계획, 순서 | 정한다 | 빠진 것을 찾는다 |
| 앱, 엔진, 봇 코드 | 쓰고 검사한다 | 바뀐 곳에서 결함을 찾는다 |
| 새 전략 시험 | 규칙을 글로 먼저 적고 시험한다 | **글만 보고** `research/gemini/`에 따로 짜서 숫자를 맞춰 본다 |
| 새 전략 아이디어 | `STRATEGIES.md`에서 겹치는지 본다 | 여러 개 낸다 |
| 화면 디자인 | 만든다 | 처음 보는 사람 눈으로 본다 |
| 실제 봇에 넣을지 | 주인이 정한다 | 주인이 정한다 |

## 새 전략 하나를 시험하는 순서

1. Claude Code가 `STRATEGIES.md`에서 비슷한 것을 찾는다. 이미 졌으면 무엇이 다른지 말할 수 있을 때만 다시 한다.
2. `notes/specs/이름.md`에 규칙을 적는다. 대상, 사는 조건, 파는 조건, 비중, 비용, 기간, 비교 대상. **결과를 보기 전에** 적는다.
3. Claude Code가 `research/claude/`에 짜서 돌린다.
4. Antigravity가 규칙 파일만 보고 `research/gemini/`에 따로 짠다. `research/claude/`의 코드와 숫자는 보지 않는다.
5. 두 숫자를 견준다. 연수익이 1%p, 낙폭이 3%p 넘게 다르면 첫 매매 열 번을 날짜별로 맞춰 까닭을 찾는다. 평균을 내거나 좋은 쪽을 고르지 않는다.
6. `STRATEGIES.md`에 결과를 적고 주인에게 짧게 말한다. 졌어도 적는다.
7. 주인이 좋다고 하면 모의투자로 넣는다. 실전은 그다음에 다시 묻는다.

## 코드를 고치는 순서

1. Claude Code가 `claude/주제` 브랜치에서 고치고 `AGENTS.md`의 검사를 돌린다.
2. 봇이나 엔진이면 커밋한 뒤 `python tools/ask_gemini.py review "바꾼 까닭"`으로 묻는다.
3. 나온 지적을 하나씩 직접 확인한다. 맞으면 고치고, 아니면 까닭을 한 줄 적고 버린다.
4. `git pull --rebase origin main` 뒤에 합쳐서 올리고, 앱이 실제로 바뀌었는지 본다.
5. `notes/BACKLOG.md`를 고친다.

## 같은 폴더를 동시에 쓰지 않기

Antigravity가 코드를 써야 할 때는 작업 폴더를 따로 만든다.

```bash
git worktree add ../hwandong-gemini -b gemini/주제
```

`store/` 자료는 한 번만 받고, 새 폴더에서는 환경에 맞게 가리킨다(맥·리눅스 `ln -s ../hwandong-quant/store store`, 윈도우 `mklink /J store ..\hwandong-quant\store`).

## 제미나이를 부르는 두 가지 방법

- **읽고 답하기만 할 때**: `python tools/ask_gemini.py review|verify|ideas|plan|design "내용"`. Claude Code가 직접 부른다. 먼저 터미널에서 `agy`를 한 번 켜 로그인해 둔다. 이 방식에서 허락이 필요한 명령은 조용히 건너뛰므로 코드를 돌리는 일은 맡기지 않는다. `--dangerously-skip-permissions`는 쓰지 않는다.
- **코드를 짜고 돌릴 때**: Antigravity 창에서 `../hwandong-gemini` 폴더를 열고 직접 시킨다.

## 처음 시작할 때 Claude Code에 붙여 넣을 말

```
C:\dev 폴더에 https://github.com/himk9094-png/hwandong-quant 를 받아줘. 이미 있으면 최신으로 맞춰.
AGENTS.md를 읽고 '준비'와 '검사'를 그대로 해. 이 PC에서 안 되는 것이 있으면 고쳐.
STRATEGIES.md와 notes 폴더를 다 읽고, python tools/ask_gemini.py plan "틀린 것과 빠진 것을 찾아줘" 로 제미나이에게도 물어봐.
두 의견을 비교해서 다음에 할 일 세 가지와 내가 정할 것만 짧게 말해줘.
봇(server, utbot)은 건드리지 말고, 새 전략은 아직 시작하지 마.
```

다 되면 Claude Code와 Antigravity에서 `C:\dev\hwandong-quant` 폴더를 연다. 그래야 두 AI가 안내문을 자동으로 읽는다.
