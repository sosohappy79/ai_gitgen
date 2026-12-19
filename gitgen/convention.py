"""팀 컨벤션(.ai-gitgen.yml) 로드/검증

각주(#)
    (#보너스2) 커밋/PR 팀 컨벤션 정의 후 설정 파일 / --convention 옵션으로 도구에 반영 (이 파일 전체)
    (#보너스3) safe_mode 섹션(extra_patterns, max_files, max_lines)으로 안전 모드 정책을 설정
"""
import copy
import os

DEFAULT_FILENAME = ".ai-gitgen.yml"

DEFAULT_CONVENTION = {
    "language": "ko",
    "commit": {
        "prefixes": ["feat", "fix", "docs", "style", "refactor", "test", "chore"],
        "scope": False,
        "extra_rules": [],
    },
    "pr": {
        "tone": "간결한 문체",
        "extra_rules": [],
    },
    "safe_mode": {                    # (#보너스3) 안전 모드 정책 기본값
        "extra_patterns": [],
        "max_files": 10,
        "max_lines": 200,
    },
}


class ConventionError(Exception):
    """컨벤션 파일 오류"""


def _merge(base, over):
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


def _is_str_list(v):
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _is_pos_int(v):
    return isinstance(v, int) and not isinstance(v, bool) and v > 0


def _validate(c):
    if not isinstance(c["language"], str):
        raise ConventionError("language 는 문자열이어야 합니다.")
    cm, pr, sm = c["commit"], c["pr"], c["safe_mode"]
    if not (_is_str_list(cm["prefixes"]) and cm["prefixes"]):
        raise ConventionError("commit.prefixes 는 비어 있지 않은 문자열 목록이어야 합니다.")
    if not isinstance(cm["scope"], bool):
        raise ConventionError("commit.scope 는 true/false 여야 합니다.")
    if not _is_str_list(cm["extra_rules"]) or not _is_str_list(pr["extra_rules"]):
        raise ConventionError("extra_rules 는 문자열 목록이어야 합니다.")
    if not isinstance(pr["tone"], str):
        raise ConventionError("pr.tone 은 문자열이어야 합니다.")
    pats = sm["extra_patterns"]
    if not (isinstance(pats, list) and all(
            isinstance(p, dict) and isinstance(p.get("name"), str) and isinstance(p.get("regex"), str)
            for p in pats)):
        raise ConventionError("safe_mode.extra_patterns 의 각 항목은 name, regex 문자열을 가져야 합니다.")
    if not (_is_pos_int(sm["max_files"]) and _is_pos_int(sm["max_lines"])):
        raise ConventionError("safe_mode.max_files / max_lines 는 1 이상의 정수여야 합니다.")


def load(path=None):
    """(컨벤션 dict, 출처 설명)을 반환한다. path='none' 이면 파일을 적용하지 않는다."""
    if path and path.lower() == "none":
        return copy.deepcopy(DEFAULT_CONVENTION), "기본값 (컨벤션 파일 미적용)"
    if path:
        target = path
        if not os.path.isfile(target):
            raise ConventionError(f"컨벤션 파일을 찾을 수 없습니다: {target}")
    else:
        target = os.path.join(os.getcwd(), DEFAULT_FILENAME)
        if not os.path.isfile(target):
            return copy.deepcopy(DEFAULT_CONVENTION), "기본값 (.ai-gitgen.yml 없음)"
    try:
        import yaml
    except ImportError:
        raise ConventionError("PyYAML 이 필요합니다. 'pip install -r requirements.txt' 를 실행하세요.")
    try:
        with open(target, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    except yaml.YAMLError as e:
        raise ConventionError(f"컨벤션 파일 YAML 형식 오류: {e}")
    if not isinstance(data, dict):
        raise ConventionError("컨벤션 파일의 최상위는 key: value 형태여야 합니다.")
    conv = _merge(copy.deepcopy(DEFAULT_CONVENTION), data)
    _validate(conv)
    return conv, f"파일 적용 ({os.path.basename(target)})"
