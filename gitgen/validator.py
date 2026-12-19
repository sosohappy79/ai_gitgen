"""생성 결과 검증 및 후처리 (재생성 없이 후처리 방식 - API 호출 횟수 제한 준수)

각주(#)
    (#보너스2) process_commit() 의 prefixes / scope_required 검사: 팀 컨벤션 형식 준수 여부 확인
"""
import re
from dataclasses import dataclass, field

COMMIT_RECOMMENDED = 50
COMMIT_MAX = 72
PR_TITLE_MAX = 80
REQUIRED_SECTIONS = ["Why", "What", "How to Test"]
PLACEHOLDER = "- (내용이 생성되지 않았습니다. 직접 작성하세요.)"

_BULLET = re.compile(r"^\s*(?:[-*•·]|\d+[.)])\s+(.*\S)\s*$")
_HEADER = re.compile(r"^\s*#{1,6}\s*(why|what|how\s*to\s*test)\b.*$", re.I)
_SECTION_NAME = {"why": "Why", "what": "What", "how to test": "How to Test"}


class ValidationError(Exception):
    """응답이 비어 있어 검증할 수 없는 경우"""


@dataclass
class Result:
    title: str
    body: str
    warnings: list = field(default_factory=list)


def _lines(raw):
    out = [ln.rstrip() for ln in raw.replace("\r\n", "\n").split("\n")
           if not ln.strip().startswith("```")]
    while out and not out[0].strip():
        out.pop(0)
    while out and not out[-1].strip():
        out.pop()
    if not out:
        raise ValidationError("AI 응답이 비어 있습니다.")
    return out


def _clean_title(line):
    t = line.strip()
    t = re.sub(r"^#{1,6}\s*", "", t)
    t = re.sub(r"^(?:title|제목|pr\s*title|commit)\s*[:：]\s*", "", t, flags=re.I)
    return t.strip().strip("`\"'*").strip()


def _truncate(text, limit):
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def _to_bullets(lines):
    out = []
    for ln in lines:
        if not ln.strip():
            continue
        m = _BULLET.match(ln)
        out.append("- " + (m.group(1) if m else ln.strip()))
    return out


def process_commit(raw, prefixes=None, scope_required=False):
    lines = _lines(raw)
    warnings = []
    title = _clean_title(lines[0])
    if not title:
        raise ValidationError("커밋 제목을 찾을 수 없습니다.")
    if len(title) > COMMIT_MAX:
        title = _truncate(title, COMMIT_MAX)
        warnings.append(f"커밋 제목이 {COMMIT_MAX}자를 초과해 잘랐습니다.")
    elif len(title) > COMMIT_RECOMMENDED:
        warnings.append(f"커밋 제목이 {len(title)}자입니다 (권장 {COMMIT_RECOMMENDED}자 이내).")
    bullets = _to_bullets(lines[1:])
    body = "\n".join(bullets)
    if prefixes:  # (#보너스2) 컨벤션 prefix/scope 형식 검사
        alt = "|".join(re.escape(p) for p in prefixes)
        pattern = rf"^(?:{alt})\([^)]+\): " if scope_required else rf"^(?:{alt})(?:\([^)]+\))?: "
        if not re.match(pattern, title):
            form = "type(scope): subject" if scope_required else "type: subject"
            warnings.append(f"커밋 제목이 컨벤션 형식({form}, type: {', '.join(prefixes)})과 다릅니다.")
    return Result(title, body, warnings)


def process_pr(raw):
    lines = _lines(raw)
    warnings = []
    if _HEADER.match(lines[0]):
        title = ""
        body_lines = lines
    else:
        title = _clean_title(lines[0])
        body_lines = lines[1:]
    if not title:
        title = "(PR 제목이 생성되지 않았습니다. 직접 작성하세요.)"
        warnings.append("PR 제목이 없어 안내 문구로 대체했습니다.")
    if len(title) > PR_TITLE_MAX:
        title = _truncate(title, PR_TITLE_MAX)
        warnings.append(f"PR 제목이 {PR_TITLE_MAX}자를 초과해 잘랐습니다.")

    sections = {}
    current = None
    for ln in body_lines:
        m = _HEADER.match(ln)
        if m:
            current = _SECTION_NAME[re.sub(r"\s+", " ", m.group(1).lower())]
            sections.setdefault(current, [])
        elif current:
            sections[current].append(ln)

    parts = []
    for name in REQUIRED_SECTIONS:
        if name not in sections:
            warnings.append(f"'{name}' 섹션이 없어 보정했습니다.")
            items = [PLACEHOLDER]
        else:
            items = _to_bullets(sections[name])
            if not items:
                warnings.append(f"'{name}' 섹션에 불릿이 없어 보정했습니다.")
                items = [PLACEHOLDER]
        parts.append(f"## {name}\n" + "\n".join(items))
    return Result(title, "\n\n".join(parts), warnings)
