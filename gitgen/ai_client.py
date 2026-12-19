"""AI API(REST) 호출 - Google AI Studio (Gemini API).

API Key는 환경변수 AI_API_KEY 에서만 읽으며 코드/URL에 포함하지 않는다.
"""
import os
from urllib.parse import quote

import requests

API_BASE = "https://generativelanguage.googleapis.com/v1beta"
ENV_KEY = "AI_API_KEY"
TIMEOUT_SEC = 60


class AIError(Exception):
    """AI API 호출 관련 오류 (원인 설명 포함)"""


class MissingKeyError(AIError):
    """API Key 환경변수 미설정"""


def _detail(resp):
    try:
        err = resp.json().get("error")
        if isinstance(err, dict) and err.get("message"):
            return str(err["message"])
    except Exception:
        pass
    return (getattr(resp, "text", "") or "")[:200]


class AIClient:
    def __init__(self):
        self.call_count = 0
        self.last_stop_reason = None

    @staticmethod
    def get_api_key():
        key = os.environ.get(ENV_KEY, "").strip()
        if not key:
            raise MissingKeyError(f"{ENV_KEY} 환경변수가 설정되지 않았습니다.")
        return key

    def generate(self, system, user, model, temperature, max_tokens):
        key = self.get_api_key()
        name = model[len("models/"):] if model.startswith("models/") else model
        url = f"{API_BASE}/models/{quote(name, safe='')}:generateContent"
        headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
        }
        self.call_count += 1
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT_SEC)
        except requests.exceptions.Timeout:
            raise AIError(f"요청 시간이 초과되었습니다 ({TIMEOUT_SEC}초). 잠시 후 다시 시도하세요.")
        except requests.exceptions.ConnectionError as e:
            raise AIError(f"네트워크 연결 실패: 인터넷 연결 또는 프록시 설정을 확인하세요. ({type(e).__name__})")
        except requests.exceptions.RequestException as e:
            raise AIError(f"요청 중 오류가 발생했습니다: {type(e).__name__}")

        sc = resp.status_code
        detail = _detail(resp)
        auth_hint = "api key" in detail.lower() or "API_KEY_INVALID" in (getattr(resp, "text", "") or "")
        if sc in (401, 403) or (sc == 400 and auth_hint):
            raise AIError(f"인증 실패 (HTTP {sc}): API Key가 올바른지, 사용 권한이 있는지 확인하세요. {detail}".strip())
        if sc == 429:
            raise AIError(f"요청 한도 초과 (HTTP 429): 무료 사용량/분당 요청 한도를 확인하고 잠시 후 다시 시도하세요. {detail}".strip())
        if sc in (400, 404):
            raise AIError(f"잘못된 요청 (HTTP {sc}): 모델명·파라미터를 확인하세요. {detail}".strip())
        if sc >= 500:
            raise AIError(f"AI 서버 오류 (HTTP {sc}): 잠시 후 다시 시도하세요. {detail}".strip())
        if sc != 200:
            raise AIError(f"예상하지 못한 응답 (HTTP {sc}): {detail}".strip())

        try:
            data = resp.json()
        except Exception:
            raise AIError("응답 형식을 해석할 수 없습니다 (JSON 파싱 실패).")
        candidates = data.get("candidates") or []
        if not candidates:
            reason = (data.get("promptFeedback") or {}).get("blockReason")
            if reason:
                raise AIError(f"AI가 입력을 차단해 응답하지 않았습니다 (차단 사유: {reason}).")
            raise AIError("AI 응답에 생성 결과(candidates)가 없습니다.")
        cand = candidates[0]
        parts = (cand.get("content") or {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts
                       if isinstance(p, dict) and not p.get("thought"))
        self.last_stop_reason = cand.get("finishReason")
        if not text.strip():
            if self.last_stop_reason == "MAX_TOKENS":
                raise AIError("응답이 비어 있습니다: max_tokens 가 부족합니다 (모델의 사고 토큰 포함). "
                              "--max-tokens 값을 늘려 보세요.")
            raise AIError(f"AI 응답에 텍스트가 없습니다 (finishReason: {self.last_stop_reason}).")
        return text
