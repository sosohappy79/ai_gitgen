# 보너스 ③ 안전 모드 고도화

## 1. safe-mode 정책 (숫자 기준 포함)

| 항목 | 기본값 | 조정 방법 (우선순위: CLI > 설정 파일 > 기본값) |
|---|---|---|
| 최대 전송 파일 수 | **10개** | `--max-files N` 또는 `.ai-gitgen.yml` 의 `safe_mode.max_files` |
| 최대 전송 diff 줄 수 | **200줄** | `--max-lines N` 또는 `.ai-gitgen.yml` 의 `safe_mode.max_lines` |
| 마스킹 규칙 | 기본 8종 | `.ai-gitgen.yml` 의 `safe_mode.extra_patterns` 에 정규식 추가 |

<details>
<summary>기본 마스킹 규칙 8종</summary>

| 이름 | 대상 |
|---|---|
| PRIVATE_KEY | `-----BEGIN ... PRIVATE KEY-----` 블록 |
| SECRET | `api_key`, `secret`, `token`, `password` 이름에 문자열 값을 대입한 코드 |
| API_KEY | `sk-` 로 시작하는 키 형태 |
| AWS_KEY | `AKIA` + 16자 |
| GITHUB_TOKEN | `ghp_` 등 GitHub 토큰 형태 |
| BEARER | `Bearer` 토큰 |
| EMAIL | 이메일 주소 |
| PHONE | 휴대전화 번호 (010-1234-5678 형태) |

</details>
<br>


**확장 규칙 예시 (`.ai-gitgen.yml`)** :

```yaml
safe_mode:
  extra_patterns:
    - name: INTERNAL_URL
      regex: 'https?://intranet\.[\w.\-/]+'
    - name: STUDENT_ID
      regex: '\b20\d{7}\b'
```

## 2. safe-mode ON/OFF 결과 비교

비교용 샘플: 12개 파일(민감정보 5종 포함 파일 1개 + 일반 파일 11개)을 수정한 저장소에서 `.ai-gitgen.yml` 의 정책으로 실행한 결과입니다.

| 구분 | safe-mode OFF | safe-mode ON |
|---|---|---|
| 전송 파일 수 | 5개 (전부) | 4개 / 5개 |
| 전송 diff 줄 수 | 318줄 (전부) | 200줄 / 318줄  (--max-lines 100 옵션 시 100줄 전송) |
| 민감정보 | 원문 그대로 전송 | SECRET 2건, PHONE 1건 마스킹 적용 |

---

### 1) 실제 CLI 실행 로그 (safe-mode 적용 증빙)

- **커밋 메시지 생성 (`python main.py commit --safe-mode`)**

  ```text
  $ python main.py commit --safe-mode
  [INFO] 컨벤션: 파일 적용 (.ai-gitgen.yml)
  [INFO] Git status 수집 완료: 5개 파일 변경 감지
  [INFO] Git diff 수집 완료: 318줄
  [INFO] safe-mode 적용: 마스킹 3건 (SECRET 2건, PHONE 1건)
  [INFO] safe-mode 전송 범위: 파일 4/4개, diff 200/318줄
  [INFO] AI API 요청 중...
  [INFO] AI API 호출 횟수: 1회 (실행당 1회 호출)
  [DONE] 커밋 메시지 생성 완료

  --- Change Summary ---
  브랜치: main
  변경 파일 5개
    M README.md
    M docs/bonus1-pr-summary.md
    M docs/bonus2-convention-compare.md
    M docs/bonus3-safe-mode-compare.md
    ?? screenshots/

  --- Commit Message ---
  docs(readme): README 및 문서 내용 수정

  - README.md 파일의 실행 예시 및 출력 화면 내용 수정
  - docs/bonus1-pr-summary.md 등 보너스 문서 내용 업데이트
  --------------------------------------------------
  ※ 생성된 결과는 최종 정답이 아닙니다. 반드시 검토 후 적용하세요.
  ```

  **실행 결과 스크린샷 ▼**

    ![프로그램 테스트](/screenshots/05-bonus3-1.png)

<br>

- **PR 초안 생성 및 옵션 수동 지정 (python main.py pr --safe-mode --max-files 5 --max-lines 100)**

  ```text
  \$ python main.py pr --safe-mode --max-files 5 --max-lines 100
  [INFO] 컨벤션: 파일 적용 (.ai-gitgen.yml)
  [INFO] 현재 브랜치: main
  [INFO] Git status 수집 완료: 5개 파일 변경 감지
  [INFO] Git diff 수집 완료: 318줄
  [INFO] safe-mode 적용: 마스킹 3건 (SECRET 2건, PHONE 1건)
  [INFO] safe-mode 전송 범위: 파일 4/4개, diff 100/318줄
  [INFO] AI API 요청 중...
  [INFO] AI API 호출 횟수: 1회 (실행당 1회 호출)
  [DONE] PR 초안 생성 완료

  --- Change Summary ---
  브랜치: main
  변경 파일 5개
    M README.md
    M docs/bonus1-pr-summary.md
    M docs/bonus2-convention-compare.md
    M docs/bonus3-safe-mode-compare.md
    ?? screenshots/

  --- PR Title ---
  docs: README 및 보너스 가이드 문서 정비

  --- PR Body ---
  ## Why
  - README.md의 예시 출력 내용과 설명 문구를 최신 상태로 갱신할 필요가 있었습니다.
  - 관련 보너스 문서들의 내용을 실제 상황에 맞게 수정하고자 했습니다.

  ## What
  - README.md 파일 내 실행 예시 출력 및 설명 내용을 수정했습니다.
  - docs/bonus1-pr-summary.md 및 관련 비교 가이드 문서 내용을 업데이트했습니다.

  ## How to Test
  - `git status` 명령을 실행하여 변경된 문서 파일 목록을 확인합니다.
  - `git diff` 명령을 실행하여 문서 수정 사항을 검토합니다.
  --------------------------------------------------
  ※ 생성된 결과는 최종 정답이 아닙니다. 반드시 검토 후 적용하세요.
  ```

  **실행 결과 스크린샷 ▼**

    ![프로그램 테스트](/screenshots/05-bonus3-2.png)

<br>

---

### 2) 전송되는 diff 일부 (config.py 부분)

- **safe-mode OFF** :

  ```diff
  diff --git a/config.py b/config.py
  index a6131c1..c43013f 100644
  --- a/config.py
  +++ b/config.py
  @@ -1 +1,5 @@
  -# init
  +API_KEY = "sk-DEMOKEY0123456789ABCDEF"
  +ADMIN_EMAIL = "admin@example.com"
  +PHONE = "010-1234-5678"
  +DOCS = "http://intranet.corp.local/wiki"
  +STUDENT = "202312345"
  ```

- **safe-mode ON** :

  ```diff
  diff --git a/config.py b/config.py
  index a6131c1..c43013f 100644
  --- a/config.py
  +++ b/config.py
  @@ -1 +1,5 @@
  -# init
  +API_KEY = [MASKED:SECRET]
  +ADMIN_EMAIL = "[MASKED:EMAIL]"
  +PHONE = "[MASKED:PHONE]"
  +DOCS = "[MASKED:INTERNAL_URL]"
  +STUDENT = "[MASKED:STUDENT_ID]"
  ```
