# ai_gitgen — 내가 고친 코드 설명을 AI가 대신 써주는 도우미

> **AI 기반 Git 커밋/PR 자동 생성기**: `git status` / `git diff` 결과를 Google AI Studio(Gemini) API에 전달해 **커밋 메시지**와 **PR 제목/본문 초안**을 터미널에 출력하는 Python CLI 도구입니다. (AI API 연동 미션 결과물)
- `git status` → 범위 파악 : 커밋/PR 초안을 만들 대상 파일이 있는지, 수정(modified)·추가(untracked)·스테이징 상태가 어떤지 확인합니다.

- `git diff` → 내용 파악 : 실제 변경된 라인을 AI에게 넘겨 "왜·무엇을 바꿨는지" 문장을 만들 재료로 씁니다. (--safe-mode를 켜면 이 diff 안의 민감정보를 마스킹하거나 줄 수를 제한합니다.)

## 목차

- [1. 미션 개요](#1-미션-개요)
  - [1.1 미션 소개](#11-미션-소개)
  - [1.2 최종 결과물](#12-최종-결과물)
  - [1.3 과제 목표](#13-과제-목표)
  - [1.4 기능 요구사항 구현 현황](#14-기능-요구사항-구현-현황)
  - [1.5 개발 환경 및 제약 사항](#15-개발-환경-및-제약-사항)
- [2. AI API 연동 및 자동화 흐름](#2-ai-api-연동-및-자동화-흐름)
  - [2.1 도구 소개](#21-도구-소개)
  - [2.2 동작 흐름](#22-동작-흐름)
  - [2.3 주요 기능 및 CLI 옵션](#23-주요-기능-및-cli-옵션)
  - [2.4 파라미터 비교 실험](#24-파라미터-비교-실험)
- [3. GitHub 리포지토리](#3-github-리포지토리)
  - [3.1 디렉토리 구조](#31-디렉토리-구조)
  - [3.2 브랜치/커밋 작업 흐름](#32-브랜치커밋-작업-흐름)
- [4. 사용 가이드](#4-사용-가이드)
  - [4.1 설치 및 실행 방법](#41-설치-및-실행-방법)
  - [4.2 환경변수(API Key) 설정 방법](#42-환경변수api-key-설정-방법)
  - [4.3 커밋/PR 생성 명령 사용 예시](#43-커밋pr-생성-명령-사용-예시)
  - [4.4 출력 예시](#44-출력-예시)
  - [4.5 민감정보 포함 가능성과 대응](#45-민감정보-포함-가능성과-대응)
  - [4.6 비용/요청 횟수 제한 및 권장 사용법](#46-비용요청-횟수-제한-및-권장-사용법)
  - [4.7 기타 주의사항](#47-기타-주의사항)
  - [4.8 팀 적용 시 우선 개선 과제와 확장성](#48-팀-적용-시-우선-개선-과제와-확장성)
- [5. 보너스 미션](#5-보너스-미션)
  - [5.1 실제 리포지토리 PR 적용](#51-실제-리포지토리-pr-적용)
  - [5.2 커밋/PR 템플릿 커스터마이징](#52-커밋pr-템플릿-커스터마이징)
  - [5.3 안전 모드 고도화](#53-안전-모드-고도화)

<br>

## 1. 미션 개요

### 1.1 미션 소개

| 항목 | 내용 |
|---|---|
| 미션명 | 내가 고친 코드 설명을 AI가 대신 써주는 도우미 만들기 |
| 한 줄 요약 | Git 변경 사항(`git diff`)을 AI에게 넘겨 의미 있는 커밋 메시지와 PR 설명을 자동으로 만든다 |
| 핵심 포인트 | 단순한 API 호출이 아니라 **"어떤 입력을 주느냐"**, 즉 프롬프트 설계로 AI 결과물의 품질을 직접 제어하는 것 |
| 만드는 것 | `commit` / `pr` 명령을 가진 Python CLI (웹 화면 없이 터미널에서 실행) |
| 사용 기술 | Python 3.10+, Git, REST API(Google AI Studio - Gemini), PyYAML |

<details>
<summary>AI API 연동이란?</summary>

AI API는 외부 AI 모델의 텍스트 생성 기능을 애플리케이션에서 호출해 쓰는 방식입니다. 입력값을 보내면 AI가 생성한 결과를 돌려주며, 고객 응대 문장 생성·문서 요약·개발 로그 정리 같은 자동화에 활용됩니다. 이 미션에서는 Git 변경 사항을 입력값으로 보내 커밋 메시지와 PR 초안을 받아 옵니다.

</details>

<br>

### 1.2 최종 결과물

| 결과물 | 내용 | 확인 위치 |
|---|---|---|
| ① AI API 연동 및 자동화 흐름 동작 확인 | API Key를 환경변수로 설정하고 CLI를 실행하면 git status/diff 수집 → AI 호출 → 변경 요약·커밋 메시지·PR 초안 출력까지 한 번에 동작 | [2. AI API 연동 및 자동화 흐름](#2-ai-api-연동-및-자동화-흐름), [4.4 출력 예시](#44-출력-예시) |
| ② GitHub 리포지토리 | 소스 코드를 원격 저장소에 push, 커밋 히스토리와 브랜치 작업 흐름 확인 가능 | [3. GitHub 리포지토리](#3-github-리포지토리) |
| ③ 사용 가이드 문서 (README.md) | 설치, 환경변수 설정, 실행 예시, 결과 예시, 주의사항 | [4. 사용 가이드](#4-사용-가이드) |

<br>

### 1.3 과제 목표

| 학습 목표 | 이 프로젝트에서 확인하는 곳 |
|---|---|
| AI API를 REST로 연동하고 요청 구성 · 응답 처리 · 예외 대응 흐름 설명 | `gitgen/ai_client.py`, [4.4 출력 예시](#44-출력-예시) 의 오류 화면 |
| temperature, max_tokens 등 파라미터가 결과 품질에 주는 영향 설명 | [2.3 주요 기능 및 CLI 옵션](#23-주요-기능-및-cli-옵션), [2.4 파라미터 비교 실험](#24-파라미터-비교-실험) |
| git status / git diff 실행 결과를 프로그램 입력으로 연결하는 자동화 흐름 설명 | `gitgen/git_utils.py`, [2.2 동작 흐름](#22-동작-흐름) |
| 커밋/PR 양식과 변경 맥락을 담아 요구사항에 맞는 요약을 만드는 프롬프트 구성 원리 설명 | `gitgen/prompts.py` |
| 실무 규칙(길이·템플릿·표현 제한)을 만족하도록 결과를 검증하고 다듬는 이유와 방법 설명 | `gitgen/validator.py`, [4.7 기타 주의사항](#47-기타-주의사항) 의 검증 규칙 |

<br>

### 1.4 기능 요구사항 구현 현황

| 기능 요구사항 | 구현 내용 | 구현 위치 |
|---|---|---|
| 1) Git 변경 사항 수집 | Git 프로젝트 루트에서 실행, `git status`/`git diff` 수집, 변경 없으면 "변경 사항이 없습니다" 출력 후 종료 | `git_utils.py` |
| 2) AI API 연동 | 환경변수 API Key, 호출 실패 시 원인 포함 메시지, 모델·temperature·max_tokens CLI 옵션(기본값 제공) | `ai_client.py`, `main.py` |
| 3) 커밋 메시지 자동 생성 | `commit` 명령, 제목 1줄 필수 + 불릿 본문, 터미널 출력 | `prompts.py`, `main.py` |
| 4) PR 제목/본문 자동 생성 | `pr` 명령, 제목 1줄 + Why / What / How to Test 섹션(각 섹션 불릿 1개 이상) | `prompts.py`, `validator.py` |
| 5) 출력 형식 검증 및 다듬기 | 커밋 제목 50자 권장(최대 72자), PR 제목 최대 80자, PR 섹션 검증(후처리 방식), 구분선으로 구획 출력 | `validator.py`, `formatter.py` |
| 6) 리포지토리 및 문서화 | GitHub push, 이 README (설치·환경변수·사용 예시·출력 예시·주의사항) | `README.md` |

<br>

### 1.5 개발 환경 및 제약 사항

| 구분 | 내용 | 준수 방법 |
|---|---|---|
| 개발 환경 | Python 3.10 이상, 터미널 프로그램 | CLI(`argparse`)로 구현 |
| API Key | 환경변수로만 관리, 하드코딩 금지 | `AI_API_KEY` 환경변수만 사용 |
| 요청 횟수 | 1회 실행 시 1~2회 이내 권장 | 명령 1회당 API **1회** 호출, 호출 횟수 로그 출력 |
| Git 연동 범위 | `git status`, `git diff` 로 제한 | 그 외 Git 명령 사용 안 함 |
| 기능 범위 | 초안 텍스트 출력까지, `git push` · GitHub PR 생성 API 연동 금지 | 구현하지 않음 |
| 보안 | 민감정보는 프롬프트에 포함하지 않도록 주의, `-safe-mode` 같은 옵션 제공 | `--safe-mode` (마스킹 + 전송 범위 제한) |
| 검토 | 생성된 문구는 최종 정답이 아니며 검토 후 적용 | 출력 마지막에 안내 문구 표시 |

<br>

<br>

## 2. AI API 연동 및 자동화 흐름

### 2.1 도구 소개

| 항목 | 내용 |
|---|---|
| 목적 | Git 변경 사항을 입력으로 받아 커밋 메시지·PR 설명 초안을 자동 생성 |
| AI API | Google AI Studio (Gemini API), REST 호출(`requests`) |
| 기본 모델 | `gemini-3.5-flash-lite` (`--model` 로 변경 가능) |
| 범위 | 초안 **출력까지만** 수행 (`git push`, GitHub PR 생성 API 연동은 구현하지 않음) |

<br>

### 2.2 동작 흐름

```text
python main.py commit | pr
  1) 컨벤션 로드 (.ai-gitgen.yml)
  2) git status / git diff 수집 → 변경 없으면 안내 후 종료
  3) AI_API_KEY 환경변수 확인 → 없으면 안내 후 종료
  4) --safe-mode 이면 민감정보 마스킹 + 전송 범위 제한
  5) 프롬프트 구성 → AI API 1회 호출 (호출 횟수 로그 출력)
  6) 길이·형식 검증 및 후처리 (재생성 없이 후처리)
  7) 변경 요약 + 커밋 메시지 / PR 제목·본문을 구획해 출력
```

<details>
<summary>단계별 설명 보기</summary>

| 단계 | 담당 파일 | 설명 |
|---|---|---|
| 수집 | `gitgen/git_utils.py` | `git status -sb`(변경 파일·브랜치), `git diff` + `git diff --staged`(변경 내용) |
| 안전 처리 | `gitgen/safe_mode.py` | 정규식 마스킹, 파일/줄 수 제한 |
| 프롬프트 | `gitgen/prompts.py` | 출력 형식·길이 제한·컨벤션을 시스템 프롬프트에 명시 |
| 호출 | `gitgen/ai_client.py` | REST 요청, 오류 원인별 메시지 |
| 검증 | `gitgen/validator.py` | 제목 길이 제한, PR 섹션/불릿 보정 |
| 출력 | `gitgen/formatter.py` | `[INFO]/[DONE]/[WARN]/[ERROR]`, 구분선 구획 |

</details>

<br>

### 2.3 주요 기능 및 CLI 옵션

| 명령 | 설명 |
|---|---|
| `python main.py commit` | 커밋 메시지(제목 1줄 + 불릿 본문) 생성 |
| `python main.py pr` | PR 제목 + 본문(Why / What / How to Test) 생성 |

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--model` (`-model`) | `gemini-3.5-flash-lite` | 사용할 모델 |
| `--temperature` (`-temperature`) | `0.3` | 생성 다양성 (0.0 ~ 2.0) |
| `--max-tokens` (`-max-tokens`) | `2048` | 최대 출력 토큰 수 |
| `--safe-mode` (`-safe-mode`) | 꺼짐 | 민감정보 마스킹 + 전송 범위 제한 |
| `--max-files` | 10 | safe-mode 최대 전송 파일 수 |
| `--max-lines` | 200 | safe-mode 최대 전송 diff 줄 수 |
| `--convention` | `./.ai-gitgen.yml` | 컨벤션 파일 경로, `none` 이면 미적용 |

<br>

### 2.4 파라미터 비교 실험
동일한 변경 사항(README.md 수정 1건)에 대해 옵션만 바꿔 `commit` 명령을 각 1회씩 실행하고 결과를 비교했습니다. (실험용 총 4회 호출)

<details>
<summary>temperature / max_tokens 가 결과에 주는 영향</summary>

| 파라미터 | 낮추면 | 높이면 |
|---|---|---|
| `temperature` | 같은 입력에 일관되고 보수적인 문장 (커밋/PR 용도에 적합) | 표현이 다양해지지만 형식을 벗어날 가능성 증가 |
| `max_tokens` | 응답이 짧아지며 너무 작으면 중간에 잘림 (`[WARN]` 안내) | 긴 PR 본문도 가능하지만 비용 증가 |

일부 Gemini 모델은 답변 전에 "생각"하는 데 토큰을 쓰므로 `max_tokens` 가 너무 작으면 응답이 비어 있을 수 있습니다. 이 경우 `--max-tokens` 값을 늘리세요.

</details>

<details>
<summary>관찰 결과</summary>
- **temperature**: 0.0과 1.5 모두 컨벤션 형식(`type(scope): subject`)과 제목 문구가 같았습니다. 차이는 본문 불릿에서만 나타났습니다. 0.0은 변경된 위치("2.4" 절, 목차)를 구체적으로 적었고, 1.5는 같은 내용을 "파라미터 비교 실험 내용 추가"처럼 더 일반적인 표현으로 적고 목차 언급을 생략했습니다. 값이 높을수록 같은 변경도 표현이 달라지고, 세부 정보가 빠질 수 있음을 확인했습니다.
- **max_tokens**: 2048과 200의 결과가 동일했고 잘림 경고(`[WARN]`)도 없었습니다. 커밋 메시지는 출력이 짧아 200 토큰으로도 충분했습니다. 다만 모델 응답이 한도보다 길어지면 중간에 잘리거나 빈 응답이 올 수 있으므로, PR 본문처럼 긴 출력에는 여유 있는 값이 필요합니다.
- 각 설정을 1회씩만 실행한 결과이므로 경향을 보기 위한 참고용입니다. 같은 설정으로 다시 실행하면 표현이 조금 달라질 수 있습니다.

</details>

<details>
<summary>기본값을 이렇게 정한 이유</summary>

- `temperature 0.3`: 커밋/PR 문구는 창의성보다 일관성과 정확성이 중요하므로 낮게 두었습니다.
- `max_tokens 2048`: 일부 모델은 답변 전에 쓰는 "생각 토큰"도 한도에 포함하므로, 응답이 비거나 잘리지 않도록 여유 있게 두었습니다.


</details>

<br>

| 구분 | 실행 명령 | 커밋 제목 | 본문 |
|---|---|---|---|
| temperature 낮음 | `python main.py commit --temperature 0.0` | `docs(readme): 파라미터 비교 실험 섹션 추가` | `- README.md에 '2.4 파라미터 비교 실험' 목차 및 내용 추가` |
| temperature 높음 | `python main.py commit --temperature 1.5` | `docs(readme): 파라미터 비교 실험 섹션 추가` | `- README.md에 파라미터 비교 실험 내용 추가` |
| max_tokens 충분 | `python main.py commit --max-tokens 2048` | `docs(readme): 파라미터 비교 실험 섹션 추가` | `- README.md에 '2.4 파라미터 비교 실험' 목차 및 내용 추가` |
| max_tokens 작음 | `python main.py commit --max-tokens 200` | `docs(readme): 파라미터 비교 실험 섹션 추가` | `- README.md에 '2.4 파라미터 비교 실험' 목차 및 내용 추가` |

<br><br>

## 3. GitHub 리포지토리

### 3.1 디렉토리 구조

```text
ai_gitgen/
├── main.py                    # 진입점 (CLI 옵션, commit / pr 실행)
├── requirements.txt           # requests, PyYAML
├── .gitignore                 # .env, __pycache__ 등 제외
├── .ai-gitgen.yml             # 팀 컨벤션 + safe-mode 정책 설정
├── README.md                  # 사용 가이드
├── gitgen/
│   ├── __init__.py
│   ├── ai_client.py           # AI API(Gemini) 호출, 오류 처리
│   ├── convention.py          # 컨벤션 로드/검증
│   ├── formatter.py           # 터미널 출력
│   ├── git_utils.py           # git status / diff 수집
│   ├── prompts.py             # 프롬프트 구성
│   ├── safe_mode.py           # 마스킹 + 전송 제한
│   └── validator.py           # 길이·형식 검증 / 후처리
├── tests/
│   └── test_gitgen.py         # 단위·통합 테스트
└── docs/
    ├── bonus1-pr-summary.md
    ├── bonus2-convention-compare.md
    └── bonus3-safe-mode-compare.md
```

<br>

### 3.2 브랜치/커밋 작업 흐름

저장소 주소 : <https://github.com/sosohappy79/ai_gitgen.git>

`main` 브랜치(초기 구성)에서 `feature/commit-pr-generator` 브랜치를 만들어 기능 단위로 커밋했습니다.

```bash
git log --oneline --graph --all        # 커밋 히스토리 확인
git push -u origin main                # main 브랜치 push
git push -u origin feature/commit-pr-generator   # 기능 브랜치 push
# GitHub에서 feature/commit-pr-generator → main Pull Request 생성 후 merge
```
#### 1) 커밋 히스토리 확인
```bash
$ git log --oneline --graph --all 

* 220c48a (HEAD -> main, origin/main, origin/feature/commit-pr-generator, feature/commit-pr-generator) docs: 보너스 증빙 및 README 출력 예시 반영
* 2ff7400 fix: Windows에서 임시 폴더 삭제 오류가 나는 테스트 수정
* 010f9da fix: 최신 Python에서 테스트 탐색이 되도록 tests 패키지 지정
* b88fdad docs: README 및 보너스 과제 문서 추가
* b3a243d test: 단위·통합 테스트 추가
* 355e129 feat: commit / pr CLI 명령 구현
* 731f35b feat: 팀 컨벤션 설정 파일(.ai-gitgen.yml) 지원 추가
* b55ab09 feat: 안전 모드(민감정보 마스킹, 전송 범위 제한) 추가
* ec779f8 feat: 커밋/PR 프롬프트 설계 및 결과 검증 기능 추가
* f3fa234 feat: Google AI Studio(Gemini) API 연동 및 오류 처리 추가
* 592189d feat: 터미널 출력 유틸과 Git 변경 사항 수집 기능 추가
* 9ff886d chore: 프로젝트 초기 구성 (.gitignore, requirements.txt)
```

**실행 결과 스크린샷 ▼**

  ![실행 결과 스크린샷](./screenshots/11-commit-1.png)

**GitHub 웹사이트 Commits 목록 화면 ▼**

  ![GitHub 웹사이트 스크린샷](./screenshots/11-commit-2.png)

<details>
<summary>커밋 단위</summary>

| 순서 | 커밋 내용 |
|---|---|
| 1 | 프로젝트 초기 구성 (.gitignore, requirements.txt) - main |
| 2 | 터미널 출력 유틸과 Git 변경 사항 수집 기능 추가 |
| 3 | AI API(Gemini) 연동 및 오류 처리 |
| 4 | 커밋/PR 프롬프트 설계 및 결과 검증 |
| 5 | 안전 모드 (마스킹, 전송 범위 제한) |
| 6 | 팀 컨벤션 설정 파일 지원 |
| 7 | `commit` / `pr` CLI 명령 |
| 8 | 테스트 : 단위·통합 테스트 추가 |
| 9 | README 및 보너스 과제 문서 |
| 10 | 최신 Python에서 테스트 탐색이 되도록 tests 패키지 지정 |
| 11 | Windows에서 임시 폴더 삭제 오류가 나는 테스트 수정 |
| 12 | 보너스 증빙 및 README 출력 예시 반영 |

</details>

<br>

#### 2) GitHub Branches 목록 및 Merge 상태

![GitHub 웹사이트 스크린샷](./screenshots/12-Branches.png)


<br>

## 4. 사용 가이드

### 4.1 설치 및 실행 방법

```bash
git clone https://github.com/sosohappy79/ai_gitgen.git #저장소 다운로드
cd ai_gitgen #폴더(루트) 진입

python -m venv venv                   #프로젝트 전용 파이썬 가상환경(venv) 생성
source venv/Scripts/activate          #Windows용 / 가상환경 활성화
pip install -r requirements.txt       #필수 라이브러리 설치 

python -m unittest discover -s tests -t . -v    # 파이썬 기본 테스트 프레임워크 실행
```
<details>
<summary>테스트 실행 결과 출력값 </summary>

```bash
python -m unittest discover -s tests -t . -v
```
폴더 안에 만들어 둔 자동 검증 코드들을 한꺼번에 찾아 실행해, 내 프로그램의 핵심 규칙이 잘 작동하는지 검사하는 작업으로 <br> 외부 AI API를 호출하지 않고도, 규칙 기반 로직이 망가지지 않았는지 확인합니다.

- `python -m unittest` : 파이썬 기본 테스트 프레임워크를 실행합니다.

- `discover -s tests -t .`: 프로젝트 루트(.)를 기준으로 tests 폴더 안의 테스트 파일들을 자동으로 찾아 실행합니다.

- `-v` : 어떤 테스트가 통과했는지·실패했는지 상세 로그를 출력합니다.

- 확인 목적 : API 키가 없어도 검증(validator), 마스킹, 컨벤션, 파싱 로직이 깨지지 않았는지 먼저 확인합니다.

<br>

| 테스트 클래스 | 개수 | 주로 확인하는 것 |
| :--- | :---: | :--- |
| `CliTests` | 16개 | 커밋/PR 성공 흐름, API 키 누락·API 오류 처리, 잘못된 옵션 값, `--safe-mode` 옵션 제한 및 비밀값 마스킹 여부, 컨벤션 파일/불량 컨벤션, 제목 자르기, `max_tokens` 경고 등 |
| `GitUtilsTests` | 4개 | Git 저장소가 아닌 경로, 깨끗한 저장소, 수정/스테이징된 변경 사항, untracked 파일만 있는 상태 판별 |
| `SafeModeTests` | 5개 | 시크릿 마스킹, 파일·줄 수 제한, 소량 변경 시 미절삭, 추가 패턴, 잘못된 정규식 처리 |
| `ValidatorTests` | 9개 | 커밋 제목 50자 경고·긴 제목 절단·접두사 검사, 본문 불릿 변환 및 코드 펜스 제거, PR 제목/헤더 변형·누락 섹션 보정·빈 응답 처리 |

<br>

```bash
$ python -m unittest discover -s tests -t . -v
test_api_errors (tests.test_gitgen.CliTests.test_api_errors) ... ok
test_bad_convention (tests.test_gitgen.CliTests.test_bad_convention) ... ok
test_commit_success (tests.test_gitgen.CliTests.test_commit_success) ... ok
test_convention_file (tests.test_gitgen.CliTests.test_convention_file) ... ok
test_invalid_option_values (tests.test_gitgen.CliTests.test_invalid_option_values) ... ok
test_long_title_is_trimmed_in_output (tests.test_gitgen.CliTests.test_long_title_is_trimmed_in_output) ... ok
test_max_tokens_stop_warns (tests.test_gitgen.CliTests.test_max_tokens_stop_warns) ... ok
test_missing_key (tests.test_gitgen.CliTests.test_missing_key) ... ok
test_no_changes (tests.test_gitgen.CliTests.test_no_changes) ... ok
test_not_git_root (tests.test_gitgen.CliTests.test_not_git_root) ... ok
test_options_passed_to_api (tests.test_gitgen.CliTests.test_options_passed_to_api) ... ok
test_pr_success (tests.test_gitgen.CliTests.test_pr_success) ... ok
test_safe_mode_limits_options (tests.test_gitgen.CliTests.test_safe_mode_limits_options) ... ok
test_safe_mode_masks_secret (tests.test_gitgen.CliTests.test_safe_mode_masks_secret) ... ok
test_single_dash_options_and_defaults (tests.test_gitgen.CliTests.test_single_dash_options_and_defaults) ... ok
test_without_safe_mode_sends_raw (tests.test_gitgen.CliTests.test_without_safe_mode_sends_raw) ... ok
test_clean_repo (tests.test_gitgen.GitUtilsTests.test_clean_repo) ... ok
test_modified_and_staged (tests.test_gitgen.GitUtilsTests.test_modified_and_staged) ... ok
test_not_a_repo (tests.test_gitgen.GitUtilsTests.test_not_a_repo) ... ok
test_untracked_only (tests.test_gitgen.GitUtilsTests.test_untracked_only) ... ok
test_bad_regex (tests.test_gitgen.SafeModeTests.test_bad_regex) ... ok
test_extra_pattern (tests.test_gitgen.SafeModeTests.test_extra_pattern) ... ok
test_file_and_line_limits (tests.test_gitgen.SafeModeTests.test_file_and_line_limits) ... ok
test_masking (tests.test_gitgen.SafeModeTests.test_masking) ... ok
test_no_truncation_when_small (tests.test_gitgen.SafeModeTests.test_no_truncation_when_small) ... ok
test_commit_body_converted_to_bullets_and_fence_removed (tests.test_gitgen.ValidatorTests.test_commit_body_converted_to_bullets_and_fence_removed) ... ok
test_commit_long_title_truncated (tests.test_gitgen.ValidatorTests.test_commit_long_title_truncated) ... ok
test_commit_title_over_50_warns (tests.test_gitgen.ValidatorTests.test_commit_title_over_50_warns) ... ok
test_commit_title_prefix_checks (tests.test_gitgen.ValidatorTests.test_commit_title_prefix_checks) ... ok
test_empty_response (tests.test_gitgen.ValidatorTests.test_empty_response) ... ok
test_pr_full (tests.test_gitgen.ValidatorTests.test_pr_full) ... ok
test_pr_header_variants_and_long_title (tests.test_gitgen.ValidatorTests.test_pr_header_variants_and_long_title) ... ok
test_pr_missing_sections_repaired (tests.test_gitgen.ValidatorTests.test_pr_missing_sections_repaired) ... ok
test_pr_without_title (tests.test_gitgen.ValidatorTests.test_pr_without_title) ... ok

----------------------------------------------------------------------
Ran 34 tests in 9.265s

OK
```


</details>

<br>

Git이 초기화된 **프로젝트 루트 디렉토리**에서 실행합니다.

```bash
python main.py commit
```

> 다른 프로젝트에 적용하려면 그 프로젝트의 루트에서 `python /경로/ai_gitgen/main.py commit` 처럼 실행합니다.




### 4.2 환경변수(API Key) 설정 방법

1. [Google AI Studio](https://aistudio.google.com/apikey) 에서 API 키를 발급합니다.
2. 발급받은 키를 환경변수 `AI_API_KEY` 로 설정합니다. (코드나 파일에 직접 적지 않습니다.)

| 환경 | 명령 |
|---|---|
| macOS / Linux | `export AI_API_KEY="YOUR_KEY"` |
| Windows PowerShell | `$env:AI_API_KEY="YOUR_KEY"` |
| Windows CMD | `set AI_API_KEY=YOUR_KEY` |

<details>
<summary>참고</summary>

- 위 설정은 현재 터미널 창에서만 유효합니다. 새 창에서는 다시 설정하세요.
- 키를 `.env` 같은 파일에 적었다면 `.gitignore` 로 제외되어 있는지 확인하세요 (이 도구는 `.env` 를 자동으로 읽지 않습니다).
- API 키는 README, 코드, 커밋, 채팅 등 어디에도 공개하지 마세요. 노출되었다면 즉시 키를 삭제하고 새로 발급받으세요.

</details>

<br>

### 4.3 커밋/PR 생성 명령 사용 예시

```bash
# 커밋 메시지 생성
python main.py commit

# PR 제목/본문 초안 생성
python main.py pr

# 파라미터 변경
python main.py commit --model gemini-3.5-flash-lite --temperature 0.5 --max-tokens 1500

# 안전 모드 (민감정보 마스킹 + 전송 범위 제한)
python main.py commit --safe-mode
python main.py pr --safe-mode --max-files 5 --max-lines 100

# 컨벤션 미적용
python main.py commit --convention none
```
<details>
<summary>참고</summary>

- **파라미터 변경**
  ```bash
  python main.py commit --model gemini-3.5-flash-lite --temperature 0.5 --max-tokens 1500
  ```
  
  | 부분 | 뜻 |
  |---|---|
  | `python main.py commit` | 커밋 메시지 생성 명령 |
  | `--model gemini-3.5-flash-lite` | 사용할 AI 모델 지정 (기본값과 같음) |
  | `--temperature 0.5` | 표현의 다양성 0.5 (기본값 0.3보다 조금 더 자유롭게 작성) |
  | `--max-tokens 1500` | 답변 길이 상한 1500토큰 (기본값 2048) |


- **안전 모드** : 
`--safe-mode` 를 붙여 실행하면 AI에게 보내기 직전에 자동으로 민감한 값을 [MASKED:이름]으로 바꿉니다. 사용자가 일일이 가릴 필요는 없습니다.

  ```bash
  python main.py commit --safe-mode
  ```

  - 내 파일은 바뀌지 않습니다. 가려지는 것은 AI에게 보내는 복사본뿐입니다.
  - `--safe-mode`를 붙여야만 동작합니다. 안 붙이면 원문이 그대로 전송됩니다.

  ```bash
  python main.py pr --safe-mode --max-files 5 --max-lines 100
  ```
  | 부분 | 뜻 |
  |---|---|
  | `python main.py pr` | PR 제목/본문 초안 생성 명령 |
  | `--safe-mode` | 민감정보 마스킹 + 전송량 제한 적용 |
  | `--max-files 5` | AI에게 보낼 파일을 최대 5개로 제한 (기본 10개) |
  | `--max-lines 100` | AI에게 보낼 diff를 최대 100줄로 제한 (기본 200줄) |

  > `--max-files`, `--max-lines` 는 `--safe-mode` 와 함께 쓸 때만 적용됩니다.

</details>


<br>

### 4.4 출력 예시

- **커밋 메시지**:

  ```text
  $ python main.py commit
  [INFO] 컨벤션: 파일 적용 (.ai-gitgen.yml)
  [INFO] Git status 수집 완료: 2개 파일 변경 감지
  [INFO] Git diff 수집 완료: 38줄
  [INFO] AI API 요청 중...
  [INFO] AI API 호출 횟수: 1회 (실행당 1회 호출)
  [DONE] 커밋 메시지 생성 완료

  --- Change Summary ---
  브랜치: main
  변경 파일 2개
    M README.md
    M docs/bonus1-pr-summary.md

  --- Commit Message ---
  docs(docs): 문서 및 README 내용 수정

  - README.md 파일의 도구 실행 화면 관련 설명 문구 삭제
  - docs/bonus1-pr-summary.md 파일의 PR 링크 및 제목 수정
  --------------------------------------------------
  ※ 생성된 결과는 최종 정답이 아닙니다. 반드시 검토 후 적용하세요.
  ```

- **실행 결과 스크린샷**

  ![프로그램 테스트](./screenshots/01-commit.png)

<br>

- **PR 초안**:

  ```text
  $ python main.py pr
  [INFO] 컨벤션: 파일 적용 (.ai-gitgen.yml)
  [INFO] 현재 브랜치: main
  [INFO] Git status 수집 완료: 2개 파일 변경 감지
  [INFO] Git diff 수집 완료: 38줄
  [INFO] AI API 요청 중...
  [INFO] AI API 호출 횟수: 1회 (실행당 1회 호출)
  [DONE] PR 초안 생성 완료

  --- Change Summary ---
  브랜치: main
  변경 파일 2개
    M README.md
    M docs/bonus1-pr-summary.md

  --- PR Title ---
  README 및 보너스 PR 요약 문서 수정

  --- PR Body ---
  ## Why
  - 문서 내 불필요한 안내 문구를 제거하고 보너스 PR 문서의 실제 링크와 형식을 올바르게 갱신하기 위함입니다.

  ## What
  - README.md 파일에서 AI 생성 문구 관련 샘플 설명 주석을 삭제했습니다.
  - docs/bonus1-pr-summary.md 파일의 임시 PR 링크를 실제 PR 주소로 교체하고 문서 양식을 정돈했습니다.

  ## How to Test
  - `git status` 명령을 통해 수정된 파일 목록을 확인합니다.
  - `git diff` 명령을 통해 변경된 마크다운 문서 내용을 검토합니다.
  --------------------------------------------------
  ※ 생성된 결과는 최종 정답이 아닙니다. 반드시 검토 후 적용하세요.
  ```

- **실행 결과 스크린샷**

  ![프로그램 테스트](./screenshots/02-pr.png)

  <details>
  <summary>변경 사항이 없을 때 / API Key 미설정 / API 호출 실패</summary>

  변경 사항이 없을 때:

  ```text
  $ python main.py commit
  [INFO] 변경 사항이 없습니다. 커밋 메시지를 생성하지 않고 종료합니다.
  ```

  API Key 미설정:

  ```text
  $ python main.py commit
  [INFO] Git status 수집 완료: 3개 파일 변경 감지
  [INFO] Git diff 수집 완료: 27줄
  [ERROR] AI_API_KEY 환경변수가 설정되지 않았습니다.
  ## 예) export AI_API_KEY="YOUR_KEY"
  ```

  API 호출 실패 (잘못된 키):

  ```text
  $ python main.py commit
  [INFO] Git status 수집 완료: 3개 파일 변경 감지
  [INFO] Git diff 수집 완료: 27줄
  [INFO] AI API 요청 중...
  [ERROR] AI API 호출 실패: 인증 실패 (HTTP 400): API Key가 올바른지, 사용 권한이 있는지 확인하세요. API key not valid. Please pass a valid API key.
  ```

  </details>

<br>

### 4.5 민감정보 포함 가능성과 대응

`git diff` 에는 API Key, 비밀번호, 이메일, 전화번호 같은 민감정보가 포함될 수 있고, 이 내용이 외부 AI API로 전송됩니다.

| 대응 방법 | 설명 | 사용 방법 |
|---|---|---|
| 마스킹 | diff 안의 민감정보 패턴을 `[MASKED:이름]` 으로 바꾼 뒤 전송 | `--safe-mode` |
| 제외 | 전송 파일/줄 수를 제한해 일부만 전송 (기본 10개 파일, 200줄) | `--safe-mode --max-files N --max-lines N` |
| 사전 차단 | 비밀 파일(`.env` 등)은 커밋 대상에서 제외하고 `.gitignore` 에 등록 | `.gitignore` |
| 안전 모드 안내 | 실행 시 마스킹 건수와 전송 범위를 로그로 표시 | `[INFO] safe-mode 적용: ...` |

<details>
<summary>기본 마스킹 대상과 한계</summary>

| 대상 | 예 |
|---|---|
| 비밀번호/키 변수에 대입한 문자열 | `API_KEY = "..."`, `password: '...'` |
| 키 형태 문자열 | `sk-...`, `AKIA...`, `ghp_...`, `Bearer ...` |
| 개인정보 | 이메일, 휴대전화 번호 |
| 개인 키 블록 | `-----BEGIN ... PRIVATE KEY-----` |

마스킹은 정규식 기반이라 모든 민감정보를 잡아내지는 못합니다. 민감한 내용이 있다면 전송 전에 직접 확인하세요. 추가 규칙은 `.ai-gitgen.yml` 의 `safe_mode.extra_patterns` 에 정규식으로 넣을 수 있습니다.

</details>

<br>

#### 1) 마스킹 결과 예시

```diff
-# init
+API_KEY = "sk-DEMOKEY0123456789ABCDEF"
+ADMIN_EMAIL = "admin@example.com"
+PHONE = "010-1234-5678"
+DOCS = "http://intranet.corp.local/wiki"
+STUDENT = "202312345"
```

```diff
-# init
+API_KEY = [MASKED:SECRET]
+ADMIN_EMAIL = "[MASKED:EMAIL]"
+PHONE = "[MASKED:PHONE]"
+DOCS = "[MASKED:INTERNAL_URL]"
+STUDENT = "[MASKED:STUDENT_ID]"
```

#### 2) 실제 CLI 실행 로그 예시 (`--safe-mode` 적용)
`--safe-mode` 옵션을 실행하면 외부 AI API로 diff를 전송하기 직전, 코드/문서 내 민감정보(비밀키, 이메일, 전화번호 등)를 감지하여 `[MASKED:...]` 형태로 자동 치환하고 전송 줄 수를 제한합니다.

```text
$ python main.py commit --safe-mode
[INFO] 컨벤션: 파일 적용 (.ai-gitgen.yml)
[INFO] Git status 수집 완료: 5개 파일 변경 감지
[INFO] Git diff 수집 완료: 493줄
[INFO] safe-mode 적용: 마스킹 13건 (SECRET 4건, EMAIL 2건, PHONE 3건, INTERNAL_URL 2건, STUDENT_ID 2건)
[INFO] safe-mode 전송 범위: 파일 4/4개, diff 200/493줄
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
docs(readme): README 및 보너스 문서 내용 수정

- README.md 파일의 실행 결과 예시 및 스크린샷 설명 추가
- docs/bonus1-pr-summary.md 및 관련 보너스 문서 내용 갱신
--------------------------------------------------
※ 생성된 결과는 최종 정답이 아닙니다. 반드시 검토 후 적용하세요.
```
> **실행 결과 요약** : 문서 수정 과정에서 포함된 예시용 키·이메일·전화번호 등 총 13건의 민감정보가 성공적으로 마스킹되었으며, 총 493줄의 diff 중 200줄로 전송량이 자동 제한되어 안전하게 AI 호출이 완료되었습니다.

**실행 결과 스크린샷 ▼**
![`--safe-mode` 적용](./screenshots/06-safe-mode.png)


<br>

### 4.6 비용/요청 횟수 제한 및 권장 사용법

| 항목 | 내용 |
|---|---|
| 요청 횟수 제한 | `commit` / `pr` 명령은 한 번 실행에 AI API를 **1회**만 호출합니다. 호출 횟수는 `[INFO] AI API 호출 횟수: 1회` 로 출력됩니다. |
| 재생성 없음 | 형식이 어긋나도 다시 호출하지 않고 후처리로 보정해 호출 횟수를 늘리지 않습니다. |
| 비용에 영향을 주는 요소 | diff 크기(입력 토큰), `--max-tokens`(출력 토큰), 선택한 모델 |
| 큰 diff 경고 | diff가 1000줄을 넘으면 `--safe-mode` 사용을 권장하는 경고를 출력합니다. |
| 한도 초과 | 요청 한도(HTTP 429)에 걸리면 안내 메시지를 출력합니다. 잠시 후 다시 실행하세요. |

<details>
<summary>권장 사용법</summary>

- 변경을 작은 단위로 나누어 커밋 전에 한 번만 실행합니다.
- 큰 변경은 `--safe-mode` 로 전송 범위를 줄입니다.
- 같은 변경에서 `--temperature` 만 바꿔 여러 번 실행하는 것은 피합니다 (실행마다 1회씩 호출됩니다).
- Google AI Studio의 무료 사용량·요금은 모델과 시기에 따라 다르므로 사용 전 확인하세요.

</details>

<br>

### 4.7 기타 주의사항

| 구분 | 내용 |
|---|---|
| 검토 필수 | 생성된 커밋/PR 문구는 최종 정답이 아니므로 반드시 읽고 수정한 뒤 적용합니다. |
| 기능 범위 | `git push`, GitHub PR 자동 생성은 지원하지 않습니다. 출력된 초안을 직접 복사해 사용합니다. |
| 수집 범위 | `git status`, `git diff` 만 사용합니다. 새로 추가된(untracked) 파일은 diff 내용 없이 파일 목록으로만 전달됩니다. |

<details>
<summary>길이/형식 검증 규칙</summary>

| 대상 | 규칙 | 위반 시 처리 |
|---|---|---|
| 커밋 제목 | 50자 이내 권장, 최대 72자 | 50자 초과 시 `[WARN]`, 72자 초과 시 잘라냄 |
| PR 제목 | 최대 80자, 1줄 | 초과 시 잘라냄 |
| PR 본문 | Why / What / How to Test 헤더 필수, 각 섹션 불릿 1개 이상 | 누락 섹션·불릿을 안내 문구로 보정하고 `[WARN]` |

</details>

<br>

### 4.8 팀 적용 시 우선 개선 과제와 확장성
**선정 기준** : <br>
① 보안·비용 위험도 → ② 팀원 사용 빈도 → ③ 구현 난이도 순으로 우선순위를 정했습니다.<br>
팀 규모가 커질수록 "사람마다 결과가 달라지는 문제"와 "민감정보 유출 위험"이 먼저 커지기 때문입니다.

| 우선순위 | 개선 과제 | 선정 이유 (기준) | 현재 상태 |
|---|---|---|---|
| 1 | `--safe-mode` 기본 적용 + 마스킹 규칙을 팀 공용 `.ai-gitgen.yml` 로 관리 | 위험도 높음: 팀원 누구나 diff 를 외부로 보낼 수 있음 | 옵션으로 제공, 기본 꺼짐 |
| 2 | 커밋 대상(`--staged`)만 전송하는 옵션 | 사용 빈도 높음: 현재는 `git diff` + `git diff --staged` 를 모두 보내 커밋 범위와 어긋날 수 있음 | 두 diff 를 합쳐 전송 |
| 3 | untracked 파일 내용 반영 | 정확도: 새 파일은 목록으로만 전달되어 요약이 약함 | 파일 목록만 전달 |
| 4 | 검증 실패 시 1회 재생성 옵션 | 품질↑, 단 호출 2회로 비용↑ → 구현 난이도·비용 때문에 후순위 | 후처리 보정만 사용 |

**확장성**: 수집(`git_utils`) / 프롬프트(`prompts`) / 호출(`ai_client`) / 검증(`validator`) / 출력(`formatter`)을 모듈로 나눴습니다.
다른 AI 모델·서비스로 바꿀 때는 `ai_client.py` 만 교체하면 되고, 팀별 규칙은 `.ai-gitgen.yml` 로 코드 수정 없이 바꿀 수 있습니다.

<br>

<br>

## 5. 보너스 미션

보너스 과제의 구현 코드에는 파일 안에 각주(#)로 표시되어 있습니다.

### 5.1 실제 리포지토리 PR 적용

이전 미션 리포지토리에 이 도구를 적용해 커밋 메시지 1회 + PR 초안 1회를 생성하고 실제 PR 1건을 작성합니다.
증빙(PR 링크, "AI 초안 → 최종 PR" 변경점 요약)은 [docs/bonus1-pr-summary.md](docs/bonus1-pr-summary.md) 에 기록합니다.

<br>

### 5.2 커밋/PR 템플릿 커스터마이징

| 항목 | 내용 |
|---|---|
| 컨벤션 정의 | 커밋 prefix(feat/fix/docs/refactor/test/chore), 스코프 필수 `type(scope): subject`, PR 문체·작성 규칙 |
| 반영 방법 | `.ai-gitgen.yml` 자동 로드, `--convention PATH`, `--convention none` |
| 구현 위치 | `gitgen/convention.py`, `gitgen/prompts.py`, `gitgen/validator.py`, `.ai-gitgen.yml` |
| 증빙 | [docs/bonus2-convention-compare.md](docs/bonus2-convention-compare.md) (컨벤션 문서 + 적용 전/후 비교) |

<br>

### 5.3 안전 모드 고도화

| 항목 | 내용 |
|---|---|
| 정책 (숫자 기준) | 최대 **10개 파일**, 최대 **200줄** (`--max-files`, `--max-lines` 또는 설정 파일로 조정) |
| 마스킹 확장 | 기본 규칙 8종 + `.ai-gitgen.yml` 의 `extra_patterns` 정규식 추가 |
| 구현 위치 | `gitgen/safe_mode.py`, `main.py`, `.ai-gitgen.yml` |
| 증빙 | [docs/bonus3-safe-mode-compare.md](docs/bonus3-safe-mode-compare.md) (safe-mode ON/OFF 결과 비교) |

<br>
