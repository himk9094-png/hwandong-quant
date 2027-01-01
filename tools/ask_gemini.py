"""제미나이(Antigravity CLI, agy)에게 읽고 답하는 일만 맡긴다. 쓰는 법은 notes/WORKFLOW.md.

  python tools/ask_gemini.py review "봇 매도 규칙을 고쳤다. 주문이 두 번 나갈 수 있는 곳을 찾아라"
  python tools/ask_gemini.py verify "notes/specs/이름.md"
  python tools/ask_gemini.py ideas  "노는 돈을 굴릴 방법"
  python tools/ask_gemini.py design "홈 화면"
  python tools/ask_gemini.py plan   "이번 주에 할 일"

AGY_ARGS 환경변수로 옵션을 더 넘길 수 있다(예: --model ...).
"""
import datetime as dt
import os
import pathlib
import shlex
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "cache" / "gemini"
COMMON = ("AGENTS.md를 먼저 읽어라. 파일을 만들거나 고치지 말고 읽기만 해라. 명령이 막히면 그렇다고 적어라. "
          "한국어로, 중요한 것부터, 각 항목에 근거 파일과 줄을 적어라. 확인하지 못한 것은 추측이라고 써라.")
ROLE = {
    "review": "{diff} 관련 원본도 읽고 실제로 잘못될 수 있는 곳만 찾아라. 말투나 취향은 적지 마라.",
    "verify": "아래 전략 규칙과 결과를 의심하며 읽어라. 미래 값이 새는 곳, 비용을 빠뜨린 곳, 표본이 적은 곳, STRATEGIES.md와 어긋나는 곳을 찾아라.",
    "ideas": "STRATEGIES.md를 끝까지 읽어라. 이미 해 본 것과 겹치지 않는 안을 다섯 개 내고, 안마다 규칙, 필요한 자료, 질 것 같은 까닭을 적어라.",
    "plan": "STRATEGIES.md와 notes/BACKLOG.md를 끝까지 읽고 틀린 것, 빠진 것, 순서를 바꿔야 할 것을 찾아라.",
    "design": "앱을 처음 보는 사람의 눈으로 docs/의 화면을 비평해라. 이미 정한 디자인을 갈아엎지 말고 헷갈리는 곳을 찾아라.",
}


def git(*a):
    r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else ""


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 3 or sys.argv[1] not in ROLE:
        sys.exit(__doc__)
    role, ask = sys.argv[1], " ".join(sys.argv[2:])
    exe = shutil.which("agy")
    if not exe:
        sys.exit("agy가 없다. Antigravity CLI를 깔고 터미널에서 agy를 한 번 켜 로그인한다.")
    OUT.mkdir(parents=True, exist_ok=True)
    if role == "review":
        base = git("merge-base", "HEAD", "origin/main").strip() or "HEAD"
        diff = git("diff", base, "--", ".", ":(exclude)docs/*.json", ":(exclude)docs/**/*.json")
        if not diff.strip():
            sys.exit("origin/main과 달라진 내용이 없다.")
        (OUT / "changes.diff").write_text(diff, encoding="utf-8")
        # 짧으면 글로 바로 넘긴다. Antigravity는 설정에 따라 .gitignore에 든 cache/를 못 읽고, 윈도우 명령줄은 3만 자까지다
        if len(diff) <= 20000:
            ROLE[role] = ROLE[role].replace("{diff}", "맨 아래에 바뀐 내용(git diff)이 있다.")
            ask += f"\n\n```diff\n{diff}\n```"
        else:
            ROLE[role] = ROLE[role].replace("{diff}", "cache/gemini/changes.diff 에 바뀐 내용이 있다. 못 읽으면 답 첫 줄에 못 읽었다고 적어라.")
    before = git("status", "--porcelain"), git("diff")
    prompt = f"{COMMON}\n{ROLE[role]}\n\n부탁: {ask}"
    if exe.lower().endswith((".cmd", ".bat")):       # 이런 실행 파일은 여러 줄 글을 첫 줄에서 잘라 먹는다
        (OUT / "ask.md").write_text(prompt, encoding="utf-8")
        prompt = "cache/gemini/ask.md 파일을 읽고 거기 적힌 대로 해라. 못 읽으면 못 읽었다고만 답해라."
    cmd = [exe, "-p", prompt, "--print-timeout", "15m", *shlex.split(os.environ.get("AGY_ARGS", ""))]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    ans = r.stdout.strip()
    f = OUT / f"{dt.datetime.now():%m%d-%H%M%S}-{role}.md"
    f.write_text(f"# {role}: {' '.join(sys.argv[2:])}\n\n{ans or '(답 없음)'}\n\n---\n{r.stderr.strip()}\n", encoding="utf-8")
    print(ans or f"답이 비어 있다(끝난 값 {r.returncode}). agy를 최신으로 올리고(agy update) 로그인됐는지 본다.\n{r.stderr.strip()[-800:]}")
    print(f"\n저장: {f.relative_to(ROOT)}")
    if (git("status", "--porcelain"), git("diff")) != before:
        print("경고: 제미나이가 파일을 바꿨다. git diff로 보고 되돌린다.")
    sys.exit(0 if ans else 1)


if __name__ == "__main__":
    main()
