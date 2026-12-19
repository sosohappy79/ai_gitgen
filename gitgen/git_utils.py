"""Git 변경 사항 수집 (git status / git diff 범위로 제한)"""
import os
import subprocess
from dataclasses import dataclass


class GitError(Exception):
    """Git 환경/실행 오류"""


@dataclass
class GitChanges:
    branch: str
    files: list
    status_text: str
    diff_text: str

    @property
    def diff_lines(self):
        return len(self.diff_text.splitlines()) if self.diff_text else 0


def _run(args, cwd=None):
    cmd = ["git", "-c", "core.quotepath=false"] + args
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", cwd=cwd)
    except FileNotFoundError:
        raise GitError("git 명령을 찾을 수 없습니다. Git 설치 여부를 확인하세요.")
    if r.returncode != 0:
        msg = (r.stderr or r.stdout or "").strip()
        raise GitError(f"git {' '.join(args)} 실패: {msg}")
    return r.stdout


def parse_status(text):
    """`git status -sb` 출력에서 (브랜치명, 변경 파일 줄 목록)을 추출한다."""
    branch = "(알 수 없음)"
    files = []
    for line in text.splitlines():
        if not line.strip():
            continue
        if line.startswith("## "):
            head = line[3:]
            for prefix in ("No commits yet on ", "Initial commit on "):
                if head.startswith(prefix):
                    head = head[len(prefix):]
                    break
            branch = head.split("...")[0]
        else:
            files.append(line)
    return branch, files


def collect(cwd=None):
    """git status, git diff 결과를 수집한다."""
    root = cwd or os.getcwd()
    if not os.path.exists(os.path.join(root, ".git")):
        raise GitError("현재 디렉토리가 Git 프로젝트 루트가 아닙니다 (.git 없음). "
                       "'git init'이 된 프로젝트 루트 디렉토리에서 실행하세요.")
    status_text = _run(["status", "-sb"], cwd)
    branch, files = parse_status(status_text)
    if not files:
        return GitChanges(branch, [], status_text, "")
    parts = [p for p in (_run(["diff"], cwd), _run(["diff", "--staged"], cwd)) if p.strip()]
    return GitChanges(branch, files, status_text, "\n".join(parts))
