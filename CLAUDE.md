@AGENTS.md

## Claude Code가 맡는 일

- 계획을 세우고 코드를 쓰고 main에 합친다. 나눠 일하는 순서는 `notes/WORKFLOW.md`를 따른다.
- 제미나이에게 묻기: `python tools/ask_gemini.py review "무엇을 바꿨는지"`. 답은 `cache/gemini/`에 남는다.
- 제미나이의 말은 하나씩 코드나 계산으로 확인한 뒤에 받아들인다. 두 AI가 같은 말을 해도 증거가 아니다.
- 작은 수정에는 제미나이를 부르지 않는다. 봇, 백테스트 엔진, 새 전략 결과처럼 틀리면 손해가 큰 일에만 부른다.
