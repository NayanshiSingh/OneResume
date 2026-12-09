"""Smoke test for a running OneResume: one full journey through the web app's /api proxy.

    python scripts/smoke_test.py                       # http://localhost:3000
    python scripts/smoke_test.py https://your-domain   # a deployment

Registers a throwaway account, builds a profile, analyses and reviews a job
description, waits for the draft job, approves and exports it, downloads both
files, and deletes the account again. Standard library only. Exits non-zero
on the first failure.
"""

from __future__ import annotations

import http.cookiejar
import json
import sys
import time
import urllib.error
import urllib.request
import uuid

JOB_TIMEOUT_SECONDS = 120
MAGIC = {"pdf": b"%PDF", "docx": b"PK"}


class Client:
    def __init__(self, base: str):
        self.base = base.rstrip("/")
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, method: str, path: str, body: dict | None = None, expect: int = 200) -> bytes:
        request = urllib.request.Request(
            self.base + path, method=method, data=None if body is None else json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Origin": self.base},
        )
        try:
            with self.opener.open(request, timeout=60) as response:
                status, data = response.status, response.read()
        except urllib.error.HTTPError as error:
            status, data = error.code, error.read()
        if status != expect:
            raise SystemExit(f"FAIL {method} {path}: expected {expect}, got {status}: {data[:300]!r}")
        return data

    def json(self, method: str, path: str, body: dict | None = None, expect: int = 200) -> dict:
        return json.loads(self.call(method, path, body, expect) or b"null")


def main(base: str) -> None:
    api = Client(base)
    email = f"smoke-{uuid.uuid4().hex[:10]}@example.com"
    api.json("POST", "/api/auth/register", {"email": email, "password": "smoke-test-password"}, expect=201)
    api.json("PUT", "/api/profile/personal-info", {"full_name": "Smoke Test", "email": email})
    api.json("POST", "/api/profile/experience", {
        "company": "Acme", "role": "Backend Engineer", "start_date": "2023-01", "end_date": "Present",
        "bullets": [{"bullet_text": "Built Python REST APIs with FastAPI and PostgreSQL"}],
    }, expect=201)
    jd = api.json("POST", "/api/jd/analyze", {"raw_text": "Backend Engineer\nAcme\n\nRequirements\n- Python\n- PostgreSQL"}, expect=201)
    api.json("PUT", f"/api/jd/{jd['id']}", {**jd["structured_data"], "company": "Acme"})
    print("ok   account, profile, reviewed job description")

    job = api.json("POST", "/api/drafts", {"jd_id": jd["id"], "page_target": 1, "idempotency_key": uuid.uuid4().hex}, expect=202)
    started = time.monotonic()
    while job["status"] in {"queued", "running"}:
        if time.monotonic() - started > JOB_TIMEOUT_SECONDS:
            raise SystemExit(f"FAIL draft job still {job['status']} after {JOB_TIMEOUT_SECONDS}s (is the worker running?)")
        time.sleep(1)
        job = api.json("GET", f"/api/jobs/{job['id']}")
    if job["status"] != "succeeded":
        raise SystemExit(f"FAIL draft job {job['status']}: {job.get('error')}")
    print(f"ok   draft built by the worker in {time.monotonic() - started:.1f}s")

    draft = api.json("GET", f"/api/drafts/{job['result_id']}")
    api.json("POST", f"/api/drafts/{draft['id']}/approve", {"revision": draft["revision"]})
    resume = api.json("POST", f"/api/drafts/{draft['id']}/export", expect=201)
    if sorted(resume["formats"]) != ["docx", "pdf"]:
        raise SystemExit(f"FAIL export offered {resume['formats']} (warnings: {resume['warnings']})")
    for fmt in resume["formats"]:
        data = api.call("GET", f"/api/resumes/{resume['id']}/download?format={fmt}")
        if not data.startswith(MAGIC[fmt]):
            raise SystemExit(f"FAIL {fmt} download is not a {fmt} file")
    print("ok   approved, exported, and downloaded PDF and DOCX")

    api.call("DELETE", "/api/auth/account", expect=204)
    print("ok   account deleted\nPASS")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3000")
