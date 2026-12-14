"""The shared drex_decide behaviour (SPEC.md in nace-ai/drex-agent-tools), replayed against a stub HTTP server.

Run: python3 -m unittest discover -s tests -v   (from the repo root). Standard library only, no real key.
"""

import importlib.util
import io
import json
import re
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "src" / "drex_freehand" / "skill" / "drex_decide.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
KEY = "test-key-not-real"

spec = importlib.util.spec_from_file_location("drex_decide", SCRIPT)
dd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dd)
dd._sleep = lambda s: None


def fixture(name):
    return json.loads((FIXTURES / f"{name}.json").read_text())


class Stub:
    """Serves queued (status, headers, body) replies and records requests."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []
        stub = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                n = int(self.headers.get("Content-Length", 0))
                stub.requests.append({"path": self.path, "headers": dict(self.headers), "body": json.loads(self.rfile.read(n))})
                status, headers, body = stub.replies.pop(0) if stub.replies else (500, {}, "{}")
                payload = body if isinstance(body, str) else json.dumps(body)
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                for k, v in headers.items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(payload.encode())

            def log_message(self, *a):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def run(request, env, argv=()):
    """main() on a request; returns (exit code, output)."""
    out = io.StringIO()
    raw = request if isinstance(request, str) else json.dumps(request)
    code = dd.main(list(argv), stdin=io.StringIO(raw), out=out, env=env)
    return code, out.getvalue()


class ClientName(unittest.TestCase):
    def test_header_is_the_package_name_and_version(self):
        toml = (ROOT / "pyproject.toml").read_text()  # tomllib is 3.11+; the package supports 3.10
        name, version = (re.search(rf'^{k} = "([^"]+)"', toml, re.M).group(1) for k in ("name", "version"))
        self.assertEqual(dd.CLIENT, f"{name}/{version}")
        self.assertLessEqual(len(dd.CLIENT), 64)


class Fixtures(unittest.TestCase):
    def test_each_fixture_passes_through_unchanged(self):
        for name in ("noul", "choice", "score", "mixed"):
            with self.subTest(name):
                request, response = fixture(f"{name}.request"), fixture(f"{name}.response")
                stub = Stub([(200, {}, response)])
                try:
                    code, out = run(request, {"DREX_API_KEY": KEY, "DREX_BASE_URL": stub.url})
                finally:
                    stub.close()
                self.assertEqual(code, 0, out)
                summary, body = out.split("\n", 1)
                self.assertEqual(summary, dd.summarize(response))
                self.assertEqual(json.loads(body), response)
                [req] = stub.requests
                self.assertEqual(req["path"], "/v1/systemone")
                self.assertEqual(req["body"], request)
                self.assertEqual(req["headers"]["Authorization"], f"Bearer {KEY}")
                self.assertEqual(req["headers"]["X-Nace-Client"], dd.CLIENT)
                self.assertEqual(req["headers"]["User-Agent"], dd.CLIENT)

    def test_summary_line(self):
        self.assertEqual(
            dd.summarize(fixture("mixed.response")),
            "is_urgent: noul 0.977 | route: choice billing (0.958) | severity: score 2.13 (high)",
        )

    def test_request_from_a_file(self):
        stub = Stub([(200, {}, fixture("noul.response"))])
        try:
            code, out = run("", {"DREX_API_KEY": KEY, "DREX_BASE_URL": stub.url}, [str(FIXTURES / "noul.request.json")])
        finally:
            stub.close()
        self.assertEqual(code, 0, out)


class Validation(unittest.TestCase):
    NOUL = {"type": "noul", "instructions": "q?"}
    CASES = [
        ([], "request"),
        ({"questions": {"a": NOUL}}, "state"),
        ({"state": " ", "questions": {"a": NOUL}}, "state"),
        ({"state": "s", "questions": {}}, "questions"),
        ({"state": "s", "questions": {"a": NOUL}, "model": ""}, "model"),
        ({"state": "s", "questions": {"a": "x"}}, "questions.a"),
        ({"state": "s", "questions": {"a": {"type": "maybe", "instructions": "q"}}}, "questions.a.type"),
        ({"state": "s", "questions": {"a": {"type": "noul"}}}, "questions.a.instructions"),
        ({"state": "s", "questions": {"a": {"type": "choice", "instructions": "q", "criteria": {}}}}, "questions.a.criteria"),
        ({"state": "s", "questions": {"a": {"type": "score", "instructions": "q", "criteria": {}}}}, "questions.a.criteria"),
    ]

    def test_bad_input_is_rejected_without_a_request(self):
        # No server: any request would fail with a network error instead of the validation message.
        env = {"DREX_API_KEY": KEY, "DREX_BASE_URL": "http://127.0.0.1:9"}
        for request, path in self.CASES:
            with self.subTest(path):
                code, out = run(request, env)
                self.assertEqual(code, 1)
                self.assertRegex(out, rf"^drex_decide error: Invalid request\. {re.escape(path)}:")

    def test_not_json(self):
        code, out = run("{nope", {"DREX_API_KEY": KEY})
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("drex_decide error: Invalid request. The input is not JSON"))

    def test_missing_key_names_the_variable(self):
        code, out = run(fixture("noul.request"), {"DREX_BASE_URL": "http://127.0.0.1:9"})
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("drex_decide error: DREX_API_KEY is not set."))


class Failures(unittest.TestCase):
    def call(self, replies):
        waits = []
        dd._sleep = waits.append
        stub = Stub(replies)
        try:
            code, out = run(fixture("noul.request"), {"DREX_API_KEY": KEY, "DREX_BASE_URL": stub.url})
        finally:
            stub.close()
            dd._sleep = lambda s: None
        return code, out, len(stub.requests), waits

    def test_retries_a_503_then_succeeds(self):
        code, out, n, waits = self.call([(503, {}, "{}"), (200, {}, fixture("noul.response"))])
        self.assertEqual((code, n, waits), (0, 2, [1]))

    def test_gives_up_after_two_retries(self):
        code, out, n, waits = self.call([(502, {}, "{}")] * 3)
        self.assertEqual((code, n, waits), (1, 3, [1, 2]))
        self.assertIn("HTTP 502) after 2 retries", out)

    def test_429_honours_retry_after(self):
        code, out, n, waits = self.call([(429, {"Retry-After": "3"}, "{}"), (200, {}, fixture("noul.response"))])
        self.assertEqual((code, waits), (0, [3.0]))

    def test_401_is_not_retried_and_never_echoes_the_key(self):
        code, out, n, _ = self.call([(401, {}, {"error": {"type": "authentication_error", "message": "bad"}})])
        self.assertEqual((code, n), (1, 1))
        self.assertEqual(out, "drex_decide error: Drex rejected the API key\n")
        self.assertNotIn(KEY, out)

    def test_422_passes_error_message_through(self):
        msg = "questions.a.criteria: must be an object with options"
        code, out, _, _ = self.call([(422, {}, {"error": {"type": "invalid_request_error", "message": msg}})])
        self.assertEqual(out, f"drex_decide error: Drex rejected the request: {msg}\n")


class AsTheModelRunsIt(unittest.TestCase):
    def test_heredoc_on_stdin(self):
        stub = Stub([(200, {}, fixture("mixed.response"))])
        try:
            proc = subprocess.run(
                [sys.executable, str(SCRIPT)],
                input=json.dumps(fixture("mixed.request")),
                capture_output=True,
                text=True,
                env={"DREX_API_KEY": KEY, "DREX_BASE_URL": stub.url},
                timeout=30,
            )
        finally:
            stub.close()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(proc.stdout.splitlines()[0], dd.summarize(fixture("mixed.response")))
        self.assertEqual(proc.stderr, "")


if __name__ == "__main__":
    unittest.main()
