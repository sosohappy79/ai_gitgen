#!/usr/bin/env python3
"""AI 기반 Git 커밋 메시지 / PR 초안 자동 생성 CLI (Google AI Studio - Gemini API)

사용 예:
    python main.py commit
    python main.py pr --safe-mode

각주(#) - 보너스 과제 표시
    (#보너스1) 이전 미션 리포지토리에 이 도구를 적용해 실제 PR 1건 작성 (증빙: docs/bonus1-pr-summary.md)
    (#보너스2) 커밋/PR 팀 컨벤션 정의 후 설정 파일(.ai-gitgen.yml) / --convention 옵션으로 도구에 반영
    (#보너스3) safe-mode 마스킹 규칙(정규식) 확장 + 전송 제한(파일/줄 수) 조정 가능하게 고도화
"""
import argparse
import sys

from gitgen import ai_client, convention, formatter, git_utils, prompts, safe_mode, validator

DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_TEMPERATURE = 0.3
DEFAULT_MAX_TOKENS = 2048      # 일부 모델은 '생각 토큰'도 포함하므로 여유 있게 설정
BIG_DIFF_LINES = 1000          # 이 줄 수를 넘으면 --safe-mode 권장 경고


def _temperature(value):
    try:
        v = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"숫자여야 합니다: {value}")
    if not 0.0 <= v <= 2.0:
        raise argparse.ArgumentTypeError("temperature 는 0.0 ~ 2.0 범위여야 합니다.")
    return v


def _positive_int(value):
    try:
        v = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"정수여야 합니다: {value}")
    if v < 1:
        raise argparse.ArgumentTypeError("1 이상의 정수여야 합니다.")
    return v


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--model", "-model", default=DEFAULT_MODEL,
                        help=f"사용할 모델 (기본: {DEFAULT_MODEL})")
    common.add_argument("--temperature", "-temperature", type=_temperature, default=DEFAULT_TEMPERATURE,
                        help=f"생성 다양성 0.0~2.0 (기본: {DEFAULT_TEMPERATURE})")
    common.add_argument("--max-tokens", "-max-tokens", type=_positive_int, default=DEFAULT_MAX_TOKENS,
                        help=f"최대 출력 토큰 수 (기본: {DEFAULT_MAX_TOKENS})")
    common.add_argument("--safe-mode", "-safe-mode", action="store_true",
                        help="민감정보 마스킹 + diff 전송 범위 제한 후 전송")
    # (#보너스3) 전송 제한 정책을 옵션으로 조정
    common.add_argument("--max-files", type=_positive_int, default=None,
                        help="safe-mode: 전송할 최대 파일 수 (기본: 설정값 10)")
    common.add_argument("--max-lines", type=_positive_int, default=None,
                        help="safe-mode: 전송할 최대 diff 줄 수 (기본: 설정값 200)")
    # (#보너스2) 팀 컨벤션 파일 지정
    common.add_argument("--convention", default=None, metavar="PATH",
                        help="컨벤션 파일 경로 ('none'이면 미적용, 기본: ./.ai-gitgen.yml 자동 탐색)")

    parser = argparse.ArgumentParser(
        prog="main.py", description="git status/diff 를 AI 에 전달해 커밋 메시지·PR 초안을 생성합니다.")
    sub = parser.add_subparsers(dest="command", metavar="{commit,pr}")
    sub.required = True
    sub.add_parser("commit", parents=[common], help="커밋 메시지 생성")
    sub.add_parser("pr", parents=[common], help="PR 제목/본문 초안 생성")
    return parser


def run(args):
    # 1) 컨벤션 로드 (#보너스2)
    try:
        conv, source = convention.load(args.convention)
    except convention.ConventionError as e:
        formatter.error(str(e))
        return 1
    formatter.info(f"컨벤션: {source}")

    # 2) Git 변경 사항 수집
    try:
        changes = git_utils.collect()
    except git_utils.GitError as e:
        formatter.error(str(e))
        return 1
    if not changes.files:
        formatter.info("변경 사항이 없습니다. "
                       f"{'커밋 메시지' if args.command == 'commit' else 'PR 초안'}를 생성하지 않고 종료합니다.")
        return 0
    if args.command == "pr":
        formatter.info(f"현재 브랜치: {changes.branch}")
    formatter.info(f"Git status 수집 완료: {len(changes.files)}개 파일 변경 감지")
    formatter.info(f"Git diff 수집 완료: {changes.diff_lines}줄")

    # 3) API Key 확인 (코드에 하드코딩하지 않고 환경변수만 사용)
    client = ai_client.AIClient()
    try:
        client.get_api_key()
    except ai_client.MissingKeyError as e:
        formatter.error(str(e), '## 예) export AI_API_KEY="YOUR_KEY"')
        return 1

    # 4) 안전 모드: 마스킹 + 전송 범위 제한 (#보너스3: 규칙 확장·제한 조정)
    status_text, diff_text = changes.status_text, changes.diff_text
    if args.safe_mode:
        sm = conv["safe_mode"]
        try:
            res = safe_mode.apply(status_text, diff_text,
                                  args.max_files or sm["max_files"],
                                  args.max_lines or sm["max_lines"],
                                  sm["extra_patterns"])
        except ValueError as e:
            formatter.error(str(e))
            return 1
        status_text, diff_text = res.status_text, res.diff_text
        detail = ", ".join(f"{k} {v}건" for k, v in res.masked.items()) or "없음"
        formatter.info(f"safe-mode 적용: 마스킹 {res.masked_total}건 ({detail})")
        formatter.info(f"safe-mode 전송 범위: 파일 {res.kept_files}/{res.total_files}개, "
                       f"diff {res.kept_lines}/{res.total_lines}줄")
    elif changes.diff_lines > BIG_DIFF_LINES:
        formatter.warn(f"diff 가 {changes.diff_lines}줄로 큽니다. 비용·민감정보 관점에서 --safe-mode 사용을 권장합니다.")

    # 5) AI API 호출 (1회)
    system, user = prompts.build(args.command, conv, changes.branch, status_text, diff_text)
    formatter.info("AI API 요청 중...")
    try:
        raw = client.generate(system, user, args.model, args.temperature, args.max_tokens)
    except ai_client.AIError as e:
        formatter.error(f"AI API 호출 실패: {e}")
        return 1
    formatter.info(f"AI API 호출 횟수: {client.call_count}회 (실행당 1회 호출)")
    if client.last_stop_reason == "MAX_TOKENS":
        formatter.warn("응답이 max_tokens 한도에서 잘렸을 수 있습니다. --max-tokens 값을 늘려 보세요.")

    # 6) 검증 및 후처리 (#보너스2: 컨벤션 prefix/scope 규칙 검사 포함)
    try:
        if args.command == "commit":
            result = validator.process_commit(raw, conv["commit"]["prefixes"], conv["commit"]["scope"])
        else:
            result = validator.process_pr(raw)
    except validator.ValidationError as e:
        formatter.error(f"생성 결과 검증 실패: {e}")
        return 1
    for w in result.warnings:
        formatter.warn(w)

    # 7) 출력
    formatter.done("커밋 메시지 생성 완료" if args.command == "commit" else "PR 초안 생성 완료")
    formatter.print_summary(changes.branch, changes.files)
    if args.command == "commit":
        formatter.print_commit(result.title, result.body)
    else:
        formatter.print_pr(result.title, result.body)
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    args = build_parser().parse_args(argv)
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
