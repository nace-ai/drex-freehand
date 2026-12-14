#!/usr/bin/env python3
"""drex_decide: ask Drex (https://console.nace.ai) for typed decisions. Standard library only.

Usage: python3 drex_decide.py [request.json]   (reads the request from stdin when no file is given)

The request is {"state": "...", "questions": {...}, "model": optional}. On success it prints a one-line summary,
then Drex's full response as JSON, and exits 0. On failure it prints "drex_decide error: ..." and exits 1.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

CLIENT = "drex-freehand/0.1.0"
DEFAULT_BASE_URL = "https://console.nace.ai"
DEFAULT_MODEL = "drex-latest"
TIMEOUT_S = 60
MAX_RETRIES = 2
BACKOFF_S = (1, 2)
MAX_RETRY_AFTER_S = 60

_sleep = time.sleep  # replaced in tests


class DrexError(Exception):
    pass


def _nonempty_str(value):
    return isinstance(value, str) and value.strip() != ""


def validate(args):
    """Return an error string naming the offending path, or None."""
    if not isinstance(args, dict):
        return "request: must be a JSON object with `state` and `questions`"
    if not _nonempty_str(args.get("state")):
        return "state: must be a non-empty string"
    if args.get("model") is not None and not _nonempty_str(args["model"]):
        return "model: must be a non-empty string when given"
    questions = args.get("questions")
    if not isinstance(questions, dict) or not questions:
        return "questions: must contain at least one question"
    for qid, q in questions.items():
        path = f"questions.{qid}"
        if not isinstance(q, dict):
            return f"{path}: must be an object"
        qtype = q.get("type")
        if qtype not in ("noul", "choice", "score"):
            return f"{path}.type: must be one of noul, choice, score"
        if not _nonempty_str(q.get("instructions")):
            return f"{path}.instructions: must be a non-empty string"
        criteria = q.get("criteria")
        if qtype == "choice" and not (isinstance(criteria, dict) and criteria):
            return f"{path}.criteria: must be a non-empty object of option to meaning"
        if qtype == "score" and not (isinstance(criteria, list) and criteria):
            return f"{path}.criteria: must be a non-empty array of level descriptions"
    return None


def summarize(response):
    """One line such as `is_urgent: noul 0.977 | route: choice billing (0.958) | severity: score 2.13 (high)`."""
    answers = response.get("answers") if isinstance(response, dict) else None
    parts = []
    for qid, a in (answers if isinstance(answers, dict) else {}).items():
        if not isinstance(a, dict):
            continue
        kind = a.get("type")
        if kind == "noul" and isinstance(a.get("noul"), (int, float)):
            parts.append(f"{qid}: noul {a['noul']:.3f}")
        elif kind == "choice" and isinstance(a.get("choice"), str):
            conf = a.get("confidence")
            parts.append(f"{qid}: choice {a['choice']}" + (f" ({conf:.3f})" if isinstance(conf, (int, float)) else ""))
        elif kind == "score" and isinstance(a.get("score"), (int, float)):
            legend = a.get("legend") if isinstance(a.get("legend"), list) else []
            # Python rounds half to even; Drex's other adapters round half up.
            idx = min(max(int(a["score"] + 0.5), 0), len(legend) - 1)
            parts.append(f"{qid}: score {a['score']:.2f}" + (f" ({legend[idx]})" if legend else ""))
        else:
            parts.append(f"{qid}: {kind or 'unknown'}")
    return " | ".join(parts)


def _post(url, key, body):
    """One HTTP attempt. Returns (status, headers, body_text); status 0 means a network error or timeout."""
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Nace-Client": CLIENT,
            "User-Agent": CLIENT,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            return resp.status, resp.headers, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.headers, e.read().decode("utf-8", "replace")
        finally:
            e.close()
    except Exception as e:  # URLError, timeout, connection reset, ...
        return 0, {}, f"{type(e).__name__}: {e}"


def _api_message(text):
    try:
        err = json.loads(text).get("error")
        if isinstance(err, dict) and err.get("message"):
            return str(err["message"])
    except Exception:
        pass
    return None


def _retry_after(headers):
    try:
        value = float(headers.get("Retry-After", ""))
    except (TypeError, ValueError, AttributeError):
        return None
    return max(0.0, min(value, MAX_RETRY_AFTER_S))


def decide(args, env=None):
    """Return Drex's decoded response, or raise DrexError with a message that never contains the key."""
    env = os.environ if env is None else env
    bad = validate(args)
    if bad:
        raise DrexError(f"Invalid request. {bad}")
    key = (env.get("DREX_API_KEY") or "").strip()
    if not key:
        raise DrexError("DREX_API_KEY is not set. Create a key at https://console.nace.ai/dashboard under API Keys.")
    base = (env.get("DREX_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    model = args.get("model") or env.get("DREX_MODEL") or DEFAULT_MODEL
    body = {"model": model, "state": args["state"], "questions": args["questions"]}

    last = "Drex request failed"
    for attempt in range(MAX_RETRIES + 1):
        status, headers, text = _post(f"{base}/v1/systemone", key, body)
        if 200 <= status < 300:
            try:
                return json.loads(text)
            except ValueError:
                raise DrexError("Drex returned HTTP 200 with a body that is not JSON.") from None
        if status == 401:
            raise DrexError("Drex rejected the API key")
        if status == 429:
            last = "Drex rate limit (HTTP 429)"
            wait = _retry_after(headers)
            wait = BACKOFF_S[attempt % len(BACKOFF_S)] if wait is None else wait
        elif status == 0 or status >= 500:
            last = f"Drex request failed ({text})" if status == 0 else f"Drex server error (HTTP {status})"
            wait = BACKOFF_S[attempt % len(BACKOFF_S)]
        else:
            label = "Drex rejected the request" if status == 422 else f"Drex returned HTTP {status}"
            raise DrexError(f"{label}: {_api_message(text) or text[:300]}")
        if attempt < MAX_RETRIES:
            _sleep(wait)
    raise DrexError(f"{last} after {MAX_RETRIES} retries")


def main(argv=None, stdin=None, out=None, env=None):
    argv = sys.argv[1:] if argv is None else argv
    out = out or sys.stdout
    try:
        if argv and argv[0] in ("-h", "--help"):
            out.write(__doc__)
            return 0
        if argv:
            with open(argv[0], encoding="utf-8") as f:
                raw = f.read()
        else:
            raw = (stdin or sys.stdin).read()
        try:
            args = json.loads(raw)
        except ValueError as e:
            raise DrexError(f"Invalid request. The input is not JSON ({e}).") from None
        response = decide(args, env)
        out.write(summarize(response) + "\n" + json.dumps(response, ensure_ascii=False) + "\n")
        return 0
    except DrexError as e:
        out.write(f"drex_decide error: {e}\n")
        return 1
    except Exception as e:  # never a traceback the model has to read
        out.write(f"drex_decide error: {type(e).__name__}: {e}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
