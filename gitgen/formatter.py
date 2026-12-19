"""터미널 출력 유틸 ([INFO]/[DONE]/[WARN]/[ERROR], 구분선 구획)"""
import sys

LINE = "-" * 50
NOTICE = "※ 생성된 결과는 최종 정답이 아닙니다. 반드시 검토 후 적용하세요."


def info(msg):
    print(f"[INFO] {msg}")


def done(msg):
    print(f"[DONE] {msg}")


def warn(msg):
    print(f"[WARN] {msg}")


def error(msg, hint=None):
    print(f"[ERROR] {msg}", file=sys.stderr)
    if hint:
        print(hint, file=sys.stderr)


def section(title, body=""):
    print(f"\n--- {title} ---")
    if body:
        print(body)


def print_summary(branch, files):
    body = f"브랜치: {branch}\n변경 파일 {len(files)}개\n" + "\n".join(f"  {f}" for f in files)
    section("Change Summary", body)


def print_commit(title, body):
    text = title + (f"\n\n{body}" if body else "")
    section("Commit Message", text)
    print(LINE)
    print(NOTICE)


def print_pr(title, body):
    section("PR Title", title)
    section("PR Body", body)
    print(LINE)
    print(NOTICE)
