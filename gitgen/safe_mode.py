"""안전 모드: (A) 민감정보 마스킹 + (B) 전송 범위 제한

각주(#)
    (#보너스3) 마스킹 규칙(정규식)을 설정 파일로 확장하고, 파일/줄 수 제한을 조정 가능하게 고도화
              -> build_rules() 의 extra_patterns, apply() 의 max_files / max_lines
"""
import re
from dataclasses import dataclass, field

# (이름, 정규식, 치환 문자열). 치환 문자열이 None 이면 [MASKED:이름] 사용.
_DEFAULT_RULES = [
    ("PRIVATE_KEY", r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----", None),
    ("SECRET",
     r"(?i)\b([\w\-]*(?:api[_-]?key|secret|token|password|passwd)[\w\-]*)([\"']?\s*[:=]\s*)([\"'])(?!\[MASKED)[^\"'\s]{6,}\3",
     r"\1\2[MASKED:SECRET]"),
    ("API_KEY", r"\bsk-[A-Za-z0-9_\-]{16,}", None),
    ("AWS_KEY", r"\bAKIA[0-9A-Z]{16}\b", None),
    ("GITHUB_TOKEN", r"\bgh[pousr]_[A-Za-z0-9]{20,}", None),
    ("BEARER", r"(?i)\bBearer\s+[A-Za-z0-9._\-]{16,}", None),
    ("EMAIL", r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", None),
    ("PHONE", r"\b01[016789][-\s]?\d{3,4}[-\s]?\d{4}\b", None),
]


@dataclass
class SafeResult:
    status_text: str
    diff_text: str
    masked: dict = field(default_factory=dict)
    total_files: int = 0
    kept_files: int = 0
    total_lines: int = 0
    kept_lines: int = 0
    truncated: bool = False

    @property
    def masked_total(self):
        return sum(self.masked.values())


def build_rules(extra_patterns=None):
    rules = []
    for name, pat, repl in _DEFAULT_RULES:
        rules.append((name, re.compile(pat), repl or f"[MASKED:{name}]"))
    # (#보너스3) 사용자가 설정 파일에 추가한 정규식 규칙을 기본 규칙 뒤에 이어 붙임
    for item in extra_patterns or []:
        try:
            rx = re.compile(item["regex"])
        except re.error as e:
            raise ValueError(f"safe_mode.extra_patterns '{item['name']}' 정규식 오류: {e}")
        rules.append((item["name"], rx, f"[MASKED:{item['name']}]"))
    return rules


def apply(status_text, diff_text, max_files, max_lines, extra_patterns=None):
    """(#보너스3: max_files / max_lines 조정 가능) 마스킹 후 파일/줄 수 제한을 적용한 (상태, diff)와 통계를 반환한다."""
    rules = build_rules(extra_patterns)
    counts = {}

    def mask(text):
        for name, rx, repl in rules:
            text, n = rx.subn(repl, text)
            if n:
                counts[name] = counts.get(name, 0) + n
        return text

    total_lines = len(diff_text.splitlines())
    status_text = mask(status_text)
    diff_text = mask(diff_text)

    chunks = [c for c in re.split(r"(?m)^(?=diff --git )", diff_text) if c.startswith("diff --git")]
    total_files = len(chunks)
    kept_chunks = chunks[:max_files]
    lines = "".join(c if c.endswith("\n") else c + "\n" for c in kept_chunks).splitlines()
    truncated = total_files > len(kept_chunks) or len(lines) > max_lines
    lines = lines[:max_lines]
    if truncated:
        lines.append(f"... (safe-mode 전송 제한으로 이하 생략: 최대 {max_files}개 파일 / {max_lines}줄)")
    kept_lines = min(len(lines) - (1 if truncated else 0), max_lines)
    return SafeResult(status_text, "\n".join(lines), counts, total_files,
                      len(kept_chunks), total_lines, kept_lines, truncated)
