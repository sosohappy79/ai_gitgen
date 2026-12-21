"""단위/통합 테스트: python -m unittest discover -s tests -v

각주(#): (#보너스2) 컨벤션 관련 테스트, (#보너스3) safe-mode 확장 관련 테스트
"""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import main as cli  # noqa: E402
from gitgen import git_utils, safe_mode, validator  # noqa: E402


class FakeResp:
    def __init__(self, status=200, payload=None, text=""):
        self.status_code, self._payload, self.text = status, payload, text

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


def ok(text, finish="STOP"):
    return FakeResp(200, {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": finish}]})


def sent_user_text(post):
    return post.call_args.kwargs["json"]["contents"][0]["parts"][0]["text"]


def sent_system_text(post):
    return post.call_args.kwargs["json"]["systemInstruction"]["parts"][0]["text"]


COMMIT_TEXT = "feat: 커밋 메시지 생성 기능 추가\n\n- git diff 수집 로직 구현\n- API 오류 처리 개선"
PR_TEXT = ("feat: 커밋/PR 자동 생성 기능 추가\n\n## Why\n- 작성 시간 단축\n\n"
           "## What\n- 수집 로직 추가\n\n## How to Test\n- python main.py pr")


class ValidatorTests(unittest.TestCase):
    def test_commit_long_title_truncated(self):
        r = validator.process_commit("feat: " + "가" * 100 + "\n\n- a")
        self.assertLessEqual(len(r.title), 72)
        self.assertTrue(any("72" in w for w in r.warnings))

    def test_commit_title_over_50_warns(self):
        r = validator.process_commit("feat: " + "가" * 50 + "\n\n- a")
        self.assertGreater(len(r.title), 50)
        self.assertTrue(any("50" in w for w in r.warnings))

    def test_commit_body_converted_to_bullets_and_fence_removed(self):
        r = validator.process_commit("```\nfix: 오류 수정\n\n내용 하나\n* 내용 둘\n```")
        self.assertEqual(r.title, "fix: 오류 수정")
        self.assertEqual(r.body, "- 내용 하나\n- 내용 둘")

    def test_commit_title_prefix_checks(self):  # (#보너스2)
        r = validator.process_commit("add stuff\n\n- a", ["feat", "fix"], False)
        self.assertTrue(r.warnings)
        r = validator.process_commit("feat: x\n\n- a", ["feat"], True)
        self.assertTrue(r.warnings)
        r = validator.process_commit("feat(git): x\n\n- a", ["feat"], True)
        self.assertFalse(r.warnings)

    def test_empty_response(self):
        with self.assertRaises(validator.ValidationError):
            validator.process_commit("  \n ")
        with self.assertRaises(validator.ValidationError):
            validator.process_pr("")

    def test_pr_full(self):
        r = validator.process_pr(PR_TEXT)
        self.assertEqual(r.warnings, [])
        for name in ("## Why", "## What", "## How to Test"):
            self.assertIn(name, r.body)

    def test_pr_missing_sections_repaired(self):
        r = validator.process_pr("제목\n\n## Why\n이유 설명\n\n## What\n")
        self.assertIn("- 이유 설명", r.body)
        self.assertIn("## How to Test\n" + validator.PLACEHOLDER, r.body)
        self.assertEqual(len(r.warnings), 2)

    def test_pr_header_variants_and_long_title(self):
        raw = "t" * 120 + "\n\n### why (변경 배경)\n- a\n### WHAT\n- b\n## How To Test\n1. c"
        r = validator.process_pr(raw)
        self.assertLessEqual(len(r.title), 80)
        self.assertIn("## How to Test\n- c", r.body)

    def test_pr_without_title(self):
        r = validator.process_pr("## Why\n- a\n## What\n- b\n## How to Test\n- c")
        self.assertTrue(r.title.startswith("("))
        self.assertIn("## Why\n- a", r.body)


class SafeModeTests(unittest.TestCase):
    DIFF = ("diff --git a/a.py b/a.py\n+API_KEY = \"abcd1234efgh\"\n+k = 'sk-DEMOKEY0123456789ABCDEF'\n"
            "+mail = 'me@example.com'\n+tel = '010-1234-5678'\n+AWS = AKIAABCDEFGHIJKLMNOP\n")

    def test_masking(self):
        res = safe_mode.apply("## main", self.DIFF, 10, 200)
        for secret in ("abcd1234efgh", "sk-DEMOKEY", "me@example.com", "010-1234-5678", "AKIAABCDEFGHIJKLMNOP"):
            self.assertNotIn(secret, res.diff_text)
        self.assertGreaterEqual(res.masked_total, 5)

    def test_extra_pattern(self):  # (#보너스3)
        res = safe_mode.apply("", "diff --git a/x b/x\n+http://intranet.corp/x\n", 10, 200,
                              [{"name": "INTERNAL_URL", "regex": r"http://intranet\.\S+"}])
        self.assertIn("[MASKED:INTERNAL_URL]", res.diff_text)

    def test_bad_regex(self):  # (#보너스3)
        with self.assertRaises(ValueError):
            safe_mode.build_rules([{"name": "BAD", "regex": "("}])

    def test_file_and_line_limits(self):  # (#보너스3)
        diff = "".join(f"diff --git a/f{i} b/f{i}\n" + "".join(f"+line{j}\n" for j in range(30)) for i in range(12))
        res = safe_mode.apply("", diff, 10, 200)
        self.assertEqual((res.total_files, res.kept_files), (12, 10))
        self.assertTrue(res.truncated)
        self.assertLessEqual(len(res.diff_text.splitlines()), 201)
        self.assertEqual(res.kept_lines, 200)

    def test_no_truncation_when_small(self):
        res = safe_mode.apply("", "diff --git a/a b/a\n+x\n", 10, 200)
        self.assertFalse(res.truncated)
        self.assertNotIn("생략", res.diff_text)


class RepoCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.old = os.getcwd()
        os.chdir(self.tmp.name)
        self.addCleanup(os.chdir, self.old)
        self.git("init")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "tester")
        self.write("a.py", "print('a')\n")
        self.git("add", ".")
        self.git("commit", "-m", "init")

    def git(self, *args):
        subprocess.run(["git", *args], check=True, capture_output=True)

    def write(self, name, text):
        with open(name, "w", encoding="utf-8") as f:
            f.write(text)

    def run_cli(self, argv, env=None, post=None):
        out, err = io.StringIO(), io.StringIO()
        env_patch = {"AI_API_KEY": "test-key"} if env is None else env
        with mock.patch.dict(os.environ, env_patch), \
                mock.patch("gitgen.ai_client.requests.post", post or mock.Mock(return_value=ok(COMMIT_TEXT))) as p, \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            if env == {}:
                os.environ.pop("AI_API_KEY", None)
            rc = cli.main(argv)
        return rc, out.getvalue(), err.getvalue(), p


class GitUtilsTests(RepoCase):
    def test_clean_repo(self):
        c = git_utils.collect()
        self.assertEqual(c.files, [])

    def test_modified_and_staged(self):
        self.write("a.py", "print('changed')\n")
        self.write("b.py", "print('b')\n")
        self.git("add", "b.py")
        c = git_utils.collect()
        self.assertEqual(len(c.files), 2)
        self.assertIn("changed", c.diff_text)
        self.assertIn("b.py", c.diff_text)
        self.assertGreater(c.diff_lines, 0)

    def test_untracked_only(self):
        self.write("new.py", "x\n")
        c = git_utils.collect()
        self.assertEqual(len(c.files), 1)
        self.assertEqual(c.diff_text, "")

    def test_not_a_repo(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(git_utils.GitError):
                git_utils.collect(d)


class CliTests(RepoCase):
    def test_no_changes(self):
        rc, out, err, post = self.run_cli(["commit"])
        self.assertEqual(rc, 0)
        self.assertIn("변경 사항이 없습니다", out)
        post.assert_not_called()

    def test_commit_success(self):
        self.write("a.py", "print('changed')\n")
        rc, out, err, post = self.run_cli(["commit"])
        self.assertEqual(rc, 0, err)
        self.assertEqual(post.call_count, 1)
        for text in ("Git status 수집 완료", "Git diff 수집 완료", "AI API 요청 중",
                     "AI API 호출 횟수: 1회", "--- Commit Message ---",
                     "feat: 커밋 메시지 생성 기능 추가", "- git diff 수집 로직 구현", "검토 후 적용"):
            self.assertIn(text, out)

    def test_pr_success(self):
        self.write("a.py", "print('changed')\n")
        rc, out, err, post = self.run_cli(["pr"], post=mock.Mock(return_value=ok(PR_TEXT)))
        self.assertEqual(rc, 0, err)
        self.assertEqual(post.call_count, 1)
        for text in ("현재 브랜치", "--- PR Title ---", "--- PR Body ---",
                     "## Why", "## What", "## How to Test"):
            self.assertIn(text, out)

    def test_missing_key(self):
        self.write("a.py", "print('changed')\n")
        rc, out, err, post = self.run_cli(["commit"], env={})
        self.assertEqual(rc, 1)
        self.assertIn("AI_API_KEY 환경변수가 설정되지 않았습니다", err)
        post.assert_not_called()

    def test_api_errors(self):
        self.write("a.py", "print('changed')\n")
        cases = [
            (mock.Mock(return_value=FakeResp(400, {"error": {"code": 400, "status": "INVALID_ARGUMENT",
                                                            "message": "API key not valid. Please pass a valid API key."}})), "인증 실패"),
            (mock.Mock(return_value=FakeResp(403, {"error": {"message": "permission denied"}})), "인증 실패"),
            (mock.Mock(return_value=FakeResp(429, {"error": {"message": "quota"}})), "요청 한도 초과"),
            (mock.Mock(return_value=FakeResp(503, None, "boom")), "서버 오류"),
            (mock.Mock(return_value=FakeResp(404, {"error": {"message": "model not found"}})), "잘못된 요청"),
            (mock.Mock(return_value=FakeResp(400, {"error": {"message": "bad param"}})), "잘못된 요청"),
            (mock.Mock(return_value=FakeResp(200, {"candidates": [], "promptFeedback": {"blockReason": "SAFETY"}})), "차단"),
            (mock.Mock(return_value=FakeResp(200, {"candidates": []})), "candidates"),
            (mock.Mock(return_value=ok("", "MAX_TOKENS")), "max_tokens"),
            (mock.Mock(side_effect=requests.exceptions.ConnectionError("x")), "네트워크 연결 실패"),
            (mock.Mock(side_effect=requests.exceptions.Timeout("x")), "시간이 초과"),
            (mock.Mock(return_value=FakeResp(200, None, "not json")), "해석할 수 없습니다"),
        ]
        for post, expect in cases:
            rc, out, err, _ = self.run_cli(["commit"], post=post)
            self.assertEqual(rc, 1, expect)
            self.assertIn(expect, err)
            self.assertIn("AI API 호출 실패", err)
            self.assertNotIn("test-key", err + out)
            self.assertNotIn("test-key", repr(post.call_args.args))  # 키가 URL에 노출되지 않음

    def test_options_passed_to_api(self):
        self.write("a.py", "print('changed')\n")
        rc, out, err, post = self.run_cli(["commit", "--model", "m-x", "--temperature", "0.7", "--max-tokens", "300"])
        self.assertEqual(rc, 0, err)
        cfg = post.call_args.kwargs["json"]["generationConfig"]
        self.assertEqual((cfg["temperature"], cfg["maxOutputTokens"]), (0.7, 300))
        self.assertIn("/models/m-x:generateContent", post.call_args.args[0])
        self.assertEqual(post.call_args.kwargs["headers"]["x-goog-api-key"], "test-key")

    def test_single_dash_options_and_defaults(self):
        self.write("a.py", "print('changed')\n")
        rc, out, err, post = self.run_cli(["commit", "-model", "m-y", "-max-tokens", "123", "-safe-mode"])
        self.assertEqual(rc, 0, err)
        cfg = post.call_args.kwargs["json"]["generationConfig"]
        self.assertIn("/models/m-y:generateContent", post.call_args.args[0])
        self.assertEqual(cfg["maxOutputTokens"], 123)
        self.assertEqual(cfg["temperature"], cli.DEFAULT_TEMPERATURE)

    def test_invalid_option_values(self):
        for argv in (["commit", "--temperature", "3"], ["commit", "--max-tokens", "0"], ["commit", "--max-files", "x"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
                cli.main(argv)
            self.assertEqual(cm.exception.code, 2)

    def test_safe_mode_masks_secret(self):
        self.write("a.py", "KEY = 'sk-DEMOKEY0123456789ABCDEF'\nmail = 'me@example.com'\n")
        rc, out, err, post = self.run_cli(["commit", "--safe-mode"])
        self.assertEqual(rc, 0, err)
        sent = sent_user_text(post)
        self.assertNotIn("sk-DEMOKEY", sent)
        self.assertNotIn("me@example.com", sent)
        self.assertIn("[MASKED", sent)
        self.assertIn("safe-mode 적용", out)

    def test_without_safe_mode_sends_raw(self):
        self.write("a.py", "mail = 'me@example.com'\n")
        _, _, _, post = self.run_cli(["commit"])
        self.assertIn("me@example.com", sent_user_text(post))

    def test_max_tokens_stop_warns(self):
        self.write("a.py", "print('changed')\n")
        rc, out, err, _ = self.run_cli(["commit"], post=mock.Mock(return_value=ok(COMMIT_TEXT, "MAX_TOKENS")))
        self.assertEqual(rc, 0)
        self.assertIn("max_tokens 한도에서 잘렸을", out)

    def test_safe_mode_limits_options(self):  # (#보너스3)
        for i in range(4):
            self.write(f"f{i}.py", "".join(f"v{j}={j}\n" for j in range(20)))
            self.git("add", f"f{i}.py")
        rc, out, err, post = self.run_cli(["commit", "--safe-mode", "--max-files", "2", "--max-lines", "30"])
        self.assertEqual(rc, 0, err)
        self.assertIn("파일 2/4개", out)
        self.assertIn("30/", out)
        self.assertIn("생략", sent_user_text(post))

    def test_not_git_root(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            os.chdir(d)
            try:
                rc, out, err, post = self.run_cli(["commit"])
            finally:
                os.chdir(self.tmp.name)  # Windows: 현재 폴더는 삭제할 수 없으므로 먼저 이동
        self.assertEqual(rc, 1)
        self.assertIn("Git 프로젝트 루트", err)
        post.assert_not_called()

    def test_long_title_is_trimmed_in_output(self):
        self.write("a.py", "print('changed')\n")
        long_text = "feat: " + "가" * 100 + "\n\n- 내용"
        rc, out, err, _ = self.run_cli(["commit"], post=mock.Mock(return_value=ok(long_text)))
        self.assertEqual(rc, 0)
        title = out.split("--- Commit Message ---\n")[1].splitlines()[0]
        self.assertLessEqual(len(title), 72)

    def test_convention_file(self):  # (#보너스2)
        self.write("a.py", "print('changed')\n")
        self.write(".ai-gitgen.yml", "commit:\n  scope: true\n  extra_rules: ['규칙XYZ']\n")
        rc, out, err, post = self.run_cli(["commit"])
        self.assertEqual(rc, 0, err)
        system = sent_system_text(post)
        self.assertIn("규칙XYZ", system)
        self.assertIn("<type>(<scope>): <subject>", system)
        self.assertIn("컨벤션 형식", out)  # scope 필수인데 응답 제목에 scope 없음 -> 경고
        rc, out, err, post = self.run_cli(["commit", "--convention", "none"])
        self.assertNotIn("규칙XYZ", sent_system_text(post))

    def test_bad_convention(self):  # (#보너스2)
        self.write("a.py", "print('changed')\n")
        self.write(".ai-gitgen.yml", "commit:\n  prefixes: []\n")
        rc, out, err, post = self.run_cli(["commit"])
        self.assertEqual(rc, 1)
        self.assertIn("commit.prefixes", err)
        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
