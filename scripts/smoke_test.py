#!/usr/bin/env python3
"""Smoke test for the AskDocs API.

Usage: API_URL=https://.../prod/ask python scripts/smoke_test.py
       python scripts/smoke_test.py https://.../prod/ask
Uses only the standard library.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, Tuple


def post(url: str, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    """POST JSON and return (status, parsed body). HTTP errors are returned, not raised."""
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8")
        try:
            return err.code, json.loads(raw)
        except ValueError:
            return err.code, {"raw": raw}


def sources(body: Dict[str, Any]) -> list:
    return [c.get("source") for c in body.get("citations", [])]


def main() -> int:
    url = os.environ.get("API_URL") or (sys.argv[1] if len(sys.argv) > 1 else "")
    if not url:
        print("Set API_URL or pass the URL as an argument.", file=sys.stderr)
        return 2

    failures = 0

    def check(name: str, ok: bool, detail: str = "") -> None:
        nonlocal failures
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail and not ok else ""))
        if not ok:
            failures += 1

    status, leave = post(url, {"question": "How many annual leave days do employees get?", "sessionId": None})
    check("leave question returns 200", status == 200, str(leave))
    check("leave answer mentions 24", "24" in leave.get("answer", ""), leave.get("answer", ""))
    check("leave answer cites hr_leave_policy.pdf", "hr_leave_policy.pdf" in sources(leave), str(sources(leave)))

    status, pw = post(url, {"question": "What is the minimum password length?", "sessionId": None})
    check("password question returns 200", status == 200, str(pw))
    check("password answer mentions 14", "14" in pw.get("answer", ""), pw.get("answer", ""))
    check("password answer cites it_security_policy.pdf", "it_security_policy.pdf" in sources(pw), str(sources(pw)))

    status, empty = post(url, {"question": "", "sessionId": None})
    check("empty question returns 400", status == 400, f"{status} {empty}")
    check("empty question error message", empty.get("error") == "question is required", str(empty))

    session_id = leave.get("sessionId")
    check("first answer returned a sessionId", bool(session_id))
    status, follow = post(url, {"question": "How many of those days can I carry over to next year?", "sessionId": session_id})
    check("follow-up returns 200", status == 200, str(follow))
    check("follow-up keeps context (mentions 5)", "5" in follow.get("answer", ""), follow.get("answer", ""))

    print()
    print("All checks passed." if failures == 0 else f"{failures} check(s) failed.")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
