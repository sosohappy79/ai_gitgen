# 보너스 ② 커밋/PR 템플릿 커스터마이징

## 1. 팀 컨벤션 정의

| 구분 | 컨벤션 미적용 (기본값) | 컨벤션 적용 (`.ai-gitgen.yml`) |
|---|---|---|
| 커밋 prefix | feat / fix / docs / style / refactor / test / chore | feat / fix / docs / refactor / test / chore |
| 스코프 표기 | 사용 안 함 `type: subject` | 필수 `type(scope): subject` |
| 커밋 제목 문체 | 지정 없음 | `~추가`, `~수정` 같은 명사형 종결 |
| PR 문체 | 간결한 문체 | `~했습니다` 체의 정중하고 간결한 문체 |
| PR How to Test | 지정 없음 | 실행 가능한 명령어 1개 이상 포함 |
| PR Why | 지정 없음 | 문제 상황과 목적이 드러나도록 작성 |

<details>
<summary>.ai-gitgen.yml 전체 보기</summary>

```yaml
# 팀 컨벤션 설정 파일
# 각주(#)
#   (#보너스2) 커밋/PR 팀 컨벤션 정의 (commit, pr 섹션)
#   (#보너스3) 안전 모드 정책 (safe_mode 섹션: 마스킹 규칙 확장, 파일/줄 제한)
# 실행 시 현재 디렉토리의 .ai-gitgen.yml 을 자동으로 읽습니다.
# 적용하지 않으려면: python main.py commit --convention none

language: ko

commit:                       # (#보너스2)
  prefixes: [feat, fix, docs, refactor, test, chore]
  scope: true                 # 제목 형식: type(scope): subject
  extra_rules:
    - "scope 는 변경된 모듈/폴더 이름을 영문 소문자로 작성한다 (예: git, api, readme)."
    - "제목은 '~추가', '~수정'처럼 명사형으로 끝낸다."

pr:                           # (#보너스2)
  tone: "~했습니다 체의 정중하고 간결한 문체"
  extra_rules:
    - "How to Test 에는 실제로 실행 가능한 명령어를 1개 이상 포함한다."
    - "Why 는 문제 상황과 목적이 드러나도록 작성한다."

# (#보너스3) 안전 모드 정책 - CLI 옵션(--max-files, --max-lines)이 우선합니다.
safe_mode:
  max_files: 10
  max_lines: 200
  extra_patterns:
    - name: INTERNAL_URL
      regex: 'https?://intranet\.[\w.\-/]+'
    - name: STUDENT_ID
      regex: '\b20\d{7}\b'
```

</details>

## 2. 도구에 반영하는 방법

- **설정 파일**: 실행하는 디렉토리의 `.ai-gitgen.yml` 을 자동으로 읽어 프롬프트에 반영합니다.
- **`--convention` 옵션**: 다른 경로의 파일을 지정하거나, `--convention none` 으로 적용하지 않을 수 있습니다.
- **형식 검증**: 컨벤션의 prefix/scope 규칙과 다른 커밋 제목이 나오면 `[WARN]` 으로 알려 줍니다.

## 3. 프롬프트 차이 (실제 생성된 프롬프트 비교)

커밋 프롬프트:

```diff
--- 컨벤션 미적용
+++ 컨벤션 적용
-1. 첫 줄: 커밋 제목 1줄. 형식은 `<type>: <subject>` 이고 type 은 [feat, fix, docs, style, refactor, test, chore] 중 하나.
+1. 첫 줄: 커밋 제목 1줄. 형식은 `<type>(<scope>): <subject>` 이고 type 은 [feat, fix, docs, refactor, test, chore] 중 하나.
+- scope 는 변경된 모듈/폴더 이름을 영문 소문자로 작성한다 (예: git, api, readme).
+- 제목은 '~추가', '~수정'처럼 명사형으로 끝낸다.
```

PR 프롬프트:

```diff
--- 컨벤션 미적용
+++ 컨벤션 적용
-문체: 간결한 문체
+문체: ~했습니다 체의 정중하고 간결한 문체
+- How to Test 에는 실제로 실행 가능한 명령어를 1개 이상 포함한다.
+- Why 는 문제 상황과 목적이 드러나도록 작성한다.
```

## 4. 적용 전/후 생성 결과 비교 (1회)

같은 변경 사항에서 아래 두 명령을 각각 1회 실행하고 결과를 기록합니다.

```bash
python main.py commit --convention none   # 적용 전
python main.py commit                      # 적용 후 (.ai-gitgen.yml 자동 적용)
```

| 구분 | 적용 전 | 적용 후 |
|---|---|---|
| 커밋 제목 | `docs: README.md 내용 정리` | `docs(readme): 목차 및 상세 내용 삭제 후 축소 수정` |
| 형식 차이 | scope 미표기 및 일반 커밋 제목 형식 | `.ai-gitgen.yml` 컨벤션이 적용되어 `docs(readme):`와 같이 scope가 추가되고 명사형(`~수정`)으로 종결됨 |