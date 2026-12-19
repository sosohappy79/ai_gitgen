"""커밋/PR 프롬프트 구성 (출력 형식·길이·컨벤션을 명시해 결과 품질을 제어)

각주(#)
    (#보너스2) 팀 컨벤션(prefix, scope, 문체, 추가 규칙)을 프롬프트에 반영하는 부분: conv[...] 사용 구간
"""

_LANG = {"ko": "한국어", "en": "English"}


def _rules(lines):
    return "".join(f"\n- {r}" for r in lines)


def commit_system(conv):
    c = conv["commit"]  # (#보너스2) 커밋 컨벤션
    lang = _LANG.get(conv["language"], conv["language"])
    fmt = "<type>(<scope>): <subject>" if c["scope"] else "<type>: <subject>"
    return (
        "당신은 Git 변경 사항을 읽고 커밋 메시지를 작성하는 시니어 개발자입니다.\n"
        f"출력 언어: {lang}\n\n"
        "[출력 형식 - 반드시 지킬 것]\n"
        f"1. 첫 줄: 커밋 제목 1줄. 형식은 `{fmt}` 이고 type 은 [{', '.join(c['prefixes'])}] 중 하나.\n"
        "2. 제목은 50자 이내로 작성 (최대 72자).\n"
        "3. 제목 다음에 빈 줄 1개, 그 뒤에 본문: 핵심 변경 사항 1~2개를 '- '로 시작하는 불릿으로 요약. "
        "변경된 파일/모듈은 최대 3개까지만 언급.\n"
        "4. 코드블록, 인사말, 부가 설명 없이 커밋 메시지만 출력.\n\n"
        "[주의]\n"
        "- diff에 없는 내용을 지어내지 않는다.\n"
        "- [MASKED:...] 로 표시된 값은 가려진 민감정보이므로 추측하거나 언급하지 않는다."
        + _rules(c["extra_rules"])
    )


def pr_system(conv):
    p = conv["pr"]  # (#보너스2) PR 컨벤션
    lang = _LANG.get(conv["language"], conv["language"])
    return (
        "당신은 Git 변경 사항을 읽고 Pull Request 제목/본문 초안을 작성하는 시니어 개발자입니다.\n"
        f"출력 언어: {lang}\n문체: {p['tone']}\n\n"
        "[출력 형식 - 반드시 지킬 것]\n"
        "1. 첫 줄: PR 제목 1줄 (80자 이내, 한 줄).\n"
        "2. 제목 다음에 빈 줄 1개, 그 뒤에 아래 3개 섹션을 이 순서와 이 헤더 그대로 작성:\n"
        "## Why\n## What\n## How to Test\n"
        "3. 각 섹션에는 '- '로 시작하는 불릿을 최소 1개 포함.\n"
        "   - Why: 변경 배경  - What: 핵심 변경 사항  - How to Test: 테스트 방법\n"
        "4. 코드블록, 인사말, 부가 설명 없이 PR 제목과 본문만 출력.\n\n"
        "[주의]\n"
        "- diff에 없는 내용을 지어내지 않는다.\n"
        "- [MASKED:...] 로 표시된 값은 가려진 민감정보이므로 추측하거나 언급하지 않는다."
        + _rules(p["extra_rules"])
    )


def user_prompt(branch, status_text, diff_text):
    diff = diff_text.strip() or "(diff 없음: 새로 추가된(untracked) 파일만 있는 경우입니다. git status 를 참고하세요.)"
    return (
        f"[현재 브랜치]\n{branch}\n\n"
        f"[git status]\n{status_text.strip()}\n\n"
        f"[git diff]\n{diff}\n"
    )


def build(kind, conv, branch, status_text, diff_text):
    """(system, user) 프롬프트 쌍을 반환한다. kind: 'commit' | 'pr'"""
    system = commit_system(conv) if kind == "commit" else pr_system(conv)
    return system, user_prompt(branch, status_text, diff_text)
