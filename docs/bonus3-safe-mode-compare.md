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

확장 규칙 예시 (`.ai-gitgen.yml`):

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
| 전송 파일 수 | 12개 (전부) | 10개 / 12개 |
| 전송 diff 줄 수 | 517줄 (전부) | 200줄 / 517줄 (생략 안내 1줄 추가) |
| 민감정보 | 원문 그대로 전송 | SECRET 1건, EMAIL 1건, PHONE 1건, INTERNAL_URL 1건, STUDENT_ID 1건 마스킹 |

전송되는 diff 일부 (config.py 부분):

safe-mode OFF:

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

safe-mode ON:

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
