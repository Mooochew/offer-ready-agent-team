"""End-to-end smoke test of the web app against a throwaway sandbox root.

  smoke_web.py [--port N] [--keep] [--skip-build]

1. Builds a sandbox with make_sandbox.py (fake models; never the real profile/, jobs/ or eval_data/).
2. Launches the fake team there (local pane backend) and starts the built app with
   `next start`, REPO_ROOT pointing at the sandbox.
3. Calls every API route and checks status codes and JSON shape: profile paste, upload,
   draft op, accept, approve; keywords op; submit -> done -> DOCX download; a second job
   cancelled mid-run; path traversal and a bad slug refused; Compare: baseline, evaluate, judge
   and sample ops, the deliverable viewer, the human check and its refusals.
4. Tears everything down (team, server, sandbox) unless --keep.
Exit 0 when every check passes, 1 otherwise. Runs `npm run build` first unless --skip-build.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402
import make_sandbox  # noqa: E402

WEB_DIR = common.code_root() / "web"
FIXTURES = common.code_root() / "tests" / "fixtures"


class SmokeFailure(Exception):
    pass


class Smoke:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.passed = 0

    def check(self, condition: bool, label: str, detail: object = "") -> None:
        if not condition:
            raise SmokeFailure(f"{label}: {detail}")
        self.passed += 1
        print(f"  ok  {label}")

    def request(self, method: str, path: str, body: object = None, *, raw: bytes | None = None,
                content_type: str | None = None, timeout: float = 300) -> tuple[int, bytes, object]:
        data = raw
        headers = {}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if content_type:
            headers["Content-Type"] = content_type
        request = urllib.request.Request(self.base_url + path, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.status, response.read(), response.headers
        except urllib.error.HTTPError as error:
            return error.code, error.read(), error.headers

    def json(self, method: str, path: str, body: object = None, **kwargs) -> tuple[int, dict]:
        status, data, _ = self.request(method, path, body, **kwargs)
        try:
            return status, json.loads(data.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            return status, {"_raw": data[:300].decode("utf-8", "replace")}

    def wait_op(self, op: str, timeout: float = 120) -> dict:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            status, body = self.json("GET", f"/api/ops/{op}")
            if status == 200 and body.get("status") != "running":
                return body
            time.sleep(1)
        raise SmokeFailure(f"op {op} did not finish in {timeout:.0f} s")

    def wait_job(self, slug: str, wanted: set[str], timeout: float = 180) -> dict:
        deadline = time.monotonic() + timeout
        body: dict = {}
        while time.monotonic() < deadline:
            status, body = self.json("GET", f"/api/jobs/{slug}")
            if status == 200 and body.get("state", {}).get("status") in wanted:
                return body
            time.sleep(1)
        raise SmokeFailure(f"job {slug} never reached {wanted}; last state {body.get('state')}")


def multipart(field: str, filename: str, content: bytes) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{filename}\"\r\n"
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode("utf-8") + content + f"\r\n--{boundary}--\r\n".encode("utf-8")
    return body, f"multipart/form-data; boundary={boundary}"


# ---------------------------------------------------------------- the checks

def check_profile(smoke: Smoke) -> None:
    print("profile")
    status, body = smoke.json("GET", "/api/profile")
    smoke.check(status == 200 and body.get("bank") and body["approval"]["approved"], "GET profile: approved sandbox bank", body.get("approval"))

    resume = (FIXTURES / "resume_sample.md").read_text(encoding="utf-8")
    status, body = smoke.json("POST", "/api/profile", {"action": "paste", "text": resume})
    smoke.check(status == 200 and body.get("ok"), "paste resume text", body)

    raw, content_type = multipart("file", "resume_sample.docx", (FIXTURES / "resume_sample.docx").read_bytes())
    status, data, _ = smoke.request("POST", "/api/profile", raw=raw, content_type=content_type)
    smoke.check(status == 200 and json.loads(data)["ok"], "upload DOCX resume", data[:200])

    raw, content_type = multipart("file", "evil.exe", b"MZ")
    status, _, _ = smoke.request("POST", "/api/profile", raw=raw, content_type=content_type)
    smoke.check(status == 400, "upload of a .exe refused", status)

    status, body = smoke.json("POST", "/api/profile", {"action": "draft", "force": True})
    smoke.check(status == 200 and body.get("op"), "start draft-facts op", body)
    op = smoke.wait_op(body["op"])
    smoke.check(op.get("status") == "done", "draft-facts op done", op)

    status, body = smoke.json("GET", "/api/profile")
    facts = body["bank"]["facts"]
    smoke.check(not body["approval"]["approved"], "a new draft resets approval", body["approval"])
    unverified = [fact["id"] for fact in facts if fact.get("status") == "unverified"]
    smoke.check(bool(unverified), "the fake draft has unverified facts to accept", [fact.get("status") for fact in facts])

    status, body = smoke.json("POST", "/api/profile", {"action": "approve"})
    smoke.check(status == 400, "approve refused while facts are unverified", body)

    status, body = smoke.json("POST", "/api/profile", {"action": "add", "text": "Mentored two junior engineers."})
    smoke.check(status == 200 and body.get("ok"), "add a fact", body)
    status, body = smoke.json("POST", "/api/profile", {"action": "add", "text": "--help is not an option here"})
    smoke.check(status == 200 and body.get("ok") and "usage" not in body.get("message", ""), "fact text starting with -- is text", body)
    status, body = smoke.json("POST", "/api/profile", {"action": "edit", "id": facts[0]["id"], "text": facts[0]["text"]})
    smoke.check(status == 200 and body.get("ok"), "edit a fact", body)
    status, body = smoke.json("POST", "/api/profile", {"action": "delete", "id": "../F01"})
    smoke.check(status == 400, "bad fact id refused", body)
    for fact_id in unverified:
        status, body = smoke.json("POST", "/api/profile", {"action": "accept", "id": fact_id})
        smoke.check(status == 200 and body.get("ok"), f"accept {fact_id}", body)
    status, body = smoke.json("POST", "/api/profile", {"action": "render"})
    smoke.check(status == 200 and body.get("ok"), "render fact bank", body)
    status, body = smoke.json("POST", "/api/profile", {"action": "approve"})
    smoke.check(status == 200 and body.get("ok"), "approve profile", body)


def check_keywords(smoke: Smoke, posting: str) -> list[str]:
    print("keywords")
    status, body = smoke.json("POST", "/api/keywords", {"posting": posting})
    smoke.check(status == 200 and body.get("op"), "start keywords op", body)
    op = smoke.wait_op(body["op"])
    keywords = (op.get("resultData") or {}).get("keywords", [])
    smoke.check(op.get("status") == "done" and 15 <= len(keywords) <= 30, "keywords op returns 15-30 keywords", op.get("status"))
    status, body = smoke.json("POST", "/api/keywords", {"posting": "   "})
    smoke.check(status == 400, "empty posting refused", body)
    return keywords


def submit(smoke: Smoke, posting: str, keywords: list[str], company: str) -> str:
    status, body = smoke.json("GET", "/api/jobs")
    smoke.check(status == 200 and body.get("canStart") is True, "Start is enabled", body.get("reasons"))
    status, body = smoke.json("POST", "/api/jobs", {"posting": posting, "mode": "full", "keywords": keywords,
                                                     "company": company, "role": "Backend Engineer"})
    smoke.check(status == 200 and body.get("slug"), f"submit job for {company}", body)
    return body["slug"]


def check_full_job(smoke: Smoke, posting: str, keywords: list[str]) -> str:
    print("full job")
    status, body = smoke.json("POST", "/api/jobs", {"posting": posting, "mode": "full", "keywords": []})
    smoke.check(status == 400, "full mode without keywords refused", body)

    slug = submit(smoke, posting, keywords, "Smoke Test Co")
    status, body = smoke.json("GET", "/api/jobs")
    smoke.check(body.get("active") == slug and not body.get("canStart"), "Start disabled while a job is active", body.get("reasons"))

    job = smoke.wait_job(slug, {"done"})
    smoke.check(len(job["tasks"]) >= 5, "board lists the tasks", [task["id"] for task in job["tasks"]])
    verdicts = [(review["id"], review["verdict"]) for review in job["reviews"]]
    smoke.check(("T04", "REVISE") in verdicts and any(v == "PASS" for _, v in verdicts), "review timeline has REVISE then PASS", verdicts)
    revise = next(review for review in job["reviews"] if review["id"] == "T04")
    smoke.check(revise["issues"] and revise["revisionTask"] == "T02r2", "REVISE carries issues and its revision task", revise)
    smoke.check(job["log"] and "final/resume.docx" in job["final"], "log tail and final/ listed", job["final"])

    status, data, headers = smoke.request("GET", f"/api/jobs/{slug}/file?path=final/resume.docx")
    smoke.check(status == 200 and data[:2] == b"PK" and "attachment" in headers.get("Content-Disposition", ""),
                "download resume.docx", status)
    status, data, _ = smoke.request("GET", f"/api/jobs/{slug}/file?path=final/resume.md&inline=1")
    smoke.check(status == 200 and b"[F" not in data, "final resume.md has no citations", data[:100])

    status, body = smoke.json("GET", f"/api/jobs/{slug}/tests")
    smoke.check(status == 200 and body.get("problems") and all(p["passed"] for p in body["problems"]), "Coach tests all pass", body)
    return slug


def check_cancel(smoke: Smoke, posting: str, keywords: list[str]) -> str:
    print("cancel")
    slug = submit(smoke, posting, keywords, "Cancelled Corp")
    time.sleep(2)
    status, body = smoke.json("POST", f"/api/jobs/{slug}/cancel")
    smoke.check(status == 200 and body.get("ok"), "cancel the running job", body)
    job = smoke.wait_job(slug, {"cancelled"}, timeout=30)
    open_tasks = [task["id"] for task in job["tasks"] if task["status"] in ("todo", "in_progress")]
    smoke.check(not open_tasks, "no open tasks after cancel", open_tasks)
    time.sleep(5)  # the fake team must not keep dispatching
    _, later = smoke.json("GET", f"/api/jobs/{slug}")
    smoke.check(len(later["tasks"]) == len(job["tasks"]), "no new tasks after cancel", [task["id"] for task in later["tasks"]])
    status, body = smoke.json("GET", "/api/jobs")
    smoke.check(body.get("active") is None and body.get("canStart"), "ACTIVE cleared", body.get("reasons"))
    return slug


def check_refusals(smoke: Smoke, slug: str) -> None:
    print("refusals")
    for path in ("../../.env", "..%2F..%2F.env", "../../profile/fact_bank.json", "/etc/passwd", "C:/Windows/win.ini"):
        status, data, _ = smoke.request("GET", f"/api/jobs/{slug}/file?path={path}")
        smoke.check(status in (400, 404) and b"OFFER_READY" not in data, f"file path {path} refused", status)
    for bad in ("Bad_Slug", "%2E%2E", "a..b", "a%20b", "%2E%2E%2Fprofile"):
        status, _, _ = smoke.request("GET", f"/api/jobs/{bad}")
        # Next answers dot segments with a 308 to the normalized URL before any route runs.
        smoke.check(status in (308, 400, 404), f"bad slug {bad} refused", status)
        status, data, _ = smoke.request("GET", f"/api/jobs/{bad}/file?path=request.md")
        smoke.check(status in (308, 400, 404) and b"team_hash" not in data, f"file route with bad slug {bad} refused", status)
    status, _, _ = smoke.request("GET", "/api/jobs/no-such-job")
    smoke.check(status == 404, "missing job is 404", status)
    status, _, _ = smoke.request("GET", "/api/ops/zz")
    smoke.check(status == 400, "bad op id refused", status)
    status, body = smoke.json("GET", "/api/team/status")
    smoke.check(status == 200 and body.get("online") is True and body.get("backend") == "local", "team status online", body)
    for page in ("/", "/profile", "/jobs", "/jobs/new", f"/jobs/{slug}", "/compare", f"/compare/{slug}"):
        status, _, _ = smoke.request("GET", page)
        smoke.check(status == 200, f"page {page}", status)


def check_compare(smoke: Smoke, slug: str) -> None:
    print("compare")
    base = f"/api/compare/{slug}"
    status, body = smoke.json("GET", base)
    runs = [run["name"] for run in body.get("runs", [])]
    smoke.check(status == 200 and runs == ["team"] and "metrics.json" in body.get("missing", []) and body.get("metrics") is None,
                "GET compare with no eval files lists what is missing", body.get("missing"))

    for bad in ("Bad_Slug", "a..b", "a%20b"):
        status, _, _ = smoke.request("GET", f"/api/compare/{bad}")
        smoke.check(status in (308, 400, 404), f"compare with bad slug {bad} refused", status)
        status, _ = smoke.json("POST", f"/api/compare/{bad}", {"action": "evaluate"})
        smoke.check(status in (308, 400, 404), f"compare POST with bad slug {bad} refused", status)
    status, _ = smoke.json("GET", "/api/compare/no-such-job")
    smoke.check(status == 404, "compare for a missing job is 404", status)
    status, body = smoke.json("POST", base, {"action": "rm -rf"})
    smoke.check(status == 400, "unknown compare action refused", body)
    status, body = smoke.json("POST", base, {"action": "baseline", "backend": "gemini", "n": 2})
    smoke.check(status == 400, "unknown baseline backend refused", body)
    status, body = smoke.json("POST", base, {"action": "baseline", "backend": "openai", "n": "2; dir"})
    smoke.check(status == 400, "non-numeric baseline n refused", body)

    status, body = smoke.json("GET", f"{base}/file?run=team&path=outputs/writer/resume.md")
    smoke.check(status == 200 and "[F" in body.get("text", ""), "viewer serves the team's cited resume", status)
    for query in ("run=team&path=../../.env", "run=team&path=request.md", "run=../team&path=outputs/writer/resume.md",
                  "run=team&path=outputs%2F..%2F..%2F..%2F.env"):
        status, data, _ = smoke.request("GET", f"{base}/file?{query}")
        smoke.check(status == 400 and b"OFFER_READY" not in data, f"viewer refuses {query}", status)
    status, _, _ = smoke.request("GET", f"{base}/file?run=baseline-openai-9&path=outputs/writer/resume.md")
    smoke.check(status == 404, "viewer: unknown run is 404", status)

    for backend, n in (("openai", 2), ("claude", 1)):
        status, body = smoke.json("POST", base, {"action": "baseline", "backend": backend, "n": n})
        smoke.check(status == 200 and body.get("op"), f"start {backend} baseline op", body)
        op = smoke.wait_op(body["op"], timeout=300)
        smoke.check(op.get("status") == "done", f"{backend} baseline op done", op.get("output"))
    status, body = smoke.json("GET", base)
    runs = {run["name"]: run for run in body.get("runs", [])}
    smoke.check(list(runs) == ["team", "baseline-openai-1", "baseline-openai-2", "baseline-claude-1"],
                "baseline runs listed in run order", list(runs))
    smoke.check(all(runs[name]["runJson"] and "validation" in runs[name]["runJson"] for name in runs if name != "team"),
                "each baseline reports its run.json validation", [runs[name]["runJsonState"] for name in runs])
    status, body = smoke.json("POST", base, {"action": "baseline", "backend": "openai", "n": 2})
    smoke.check(status == 409, "a second baseline run never overwrites", body)
    status, body = smoke.json("GET", f"{base}/file?run=baseline-openai-1&path=outputs/writer/resume.md")
    smoke.check(status == 200 and body.get("text"), "viewer serves a baseline resume", status)

    for action, label in (("evaluate", "evaluate"), ("judge", "judge"), ("sample", "sample claims")):
        status, body = smoke.json("POST", base, {"action": action})
        smoke.check(status == 200 and body.get("op"), f"start {label} op", body)
        op = smoke.wait_op(body["op"], timeout=600)
        smoke.check(op.get("status") == "done", f"{label} op done", op.get("output"))

    status, body = smoke.json("GET", base)
    metrics_runs = list((body.get("metrics") or {}).get("runs", {}))
    smoke.check(metrics_runs[:1] == ["team"] and "baseline-claude-1" in metrics_runs, "metrics cover the team and every baseline", metrics_runs)
    judges = body.get("judges", {})
    smoke.check(all("team" in (judges.get(judge) or {}).get("summary", {}) for judge in ("openai", "claude")),
                "both judge families summarize the team", list(judges))
    sample = (body.get("humanSample") or {}).get("units", [])
    smoke.check(len(sample) == 20 and all("id" not in unit and unit["key"].startswith("u") for unit in sample),
                "human sample has 20 units with the source hidden", len(sample))

    status, body = smoke.json("POST", base, {"action": "human_check", "answers": {"team/../../x#1": "SUPPORTED"}})
    smoke.check(status == 400, "human check with an unknown unit id refused", body)
    status, body = smoke.json("POST", base, {"action": "human_check", "answers": {sample[0]["key"]: "MAYBE"}})
    smoke.check(status == 400, "human check with a bad verdict refused", body)
    answers = {unit["key"]: "SUPPORTED" for unit in sample}
    status, body = smoke.json("POST", base, {"action": "human_check", "answers": answers})
    agreement = ((body.get("humanCheck") or {}).get("agreement") or {})
    smoke.check(status == 200 and body.get("saved") == 20 and not body.get("agreementError"), "human check saved", body)
    smoke.check(all(agreement.get(judge, {}).get("compared") == 20 for judge in ("openai", "claude")),
                "agreement computed for both judges", agreement)


# ---------------------------------------------------------------- setup and teardown

def wait_for_server(base_url: str, process: subprocess.Popen, timeout: float = 60) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SmokeFailure(f"next start exited with {process.returncode}")
        try:
            with urllib.request.urlopen(base_url + "/api/team/status", timeout=10):
                return
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            time.sleep(1)
    raise SmokeFailure("the app did not come up")


def stop_process(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        process.terminate()
    try:
        process.wait(timeout=15)
    except subprocess.TimeoutExpired:
        process.kill()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Smoke-test the web app against a sandbox with the fake team.")
    parser.add_argument("--port", type=int, default=3917, help="port for next start (default 3917)")
    parser.add_argument("--keep", action="store_true", help="leave the sandbox in place for inspection")
    parser.add_argument("--skip-build", action="store_true", help="reuse the existing web/.next build")
    args = parser.parse_args(argv)

    if not args.skip_build:
        npm = "npm.cmd" if os.name == "nt" else "npm"
        build = subprocess.run([npm, "run", "build"], cwd=WEB_DIR, capture_output=True, text=True)
        if build.returncode != 0:
            print(build.stdout[-3000:] + build.stderr[-3000:], file=sys.stderr)
            print("FAILED: npm run build", file=sys.stderr)
            return 1

    sandbox = Path(tempfile.mkdtemp(prefix="or-smoke-")) / "root"
    make_sandbox.build(sandbox)
    env = {**os.environ, "REPO_ROOT": str(sandbox), "OFFER_READY_FAKE_MODELS": "1", "HERDR_BACKEND": "local",
           "FAKE_AGENT_DELAY": "0.3", "PYTHONIOENCODING": "utf-8"}
    env.pop("CODE_ROOT", None)
    print(f"sandbox {sandbox}")

    def run_script(*script_args: str) -> subprocess.CompletedProcess:
        return subprocess.run([common.python_bin(), str(common.scripts_dir() / script_args[0]), *script_args[1:]],
                              env=env, cwd=sandbox, capture_output=True, text=True, timeout=120)

    base_url = f"http://127.0.0.1:{args.port}"
    server = None
    server_log = None
    smoke = Smoke(base_url)
    try:
        launched = run_script("launch.py", "--fake")
        if launched.returncode != 0:
            raise SmokeFailure(f"launch.py --fake failed: {launched.stderr.strip()}")
        next_bin = WEB_DIR / "node_modules" / "next" / "dist" / "bin" / "next"
        server_log = open(sandbox / "tmp" / "next.log", "w", encoding="utf-8")
        server = subprocess.Popen(["node", str(next_bin), "start", "-p", str(args.port), "-H", "127.0.0.1"],
                                  cwd=WEB_DIR, env=env, stdout=server_log, stderr=subprocess.STDOUT)
        wait_for_server(base_url, server)

        posting = (FIXTURES / "posting_sample.md").read_text(encoding="utf-8")
        check_profile(smoke)
        keywords = check_keywords(smoke, posting)
        done_slug = check_full_job(smoke, posting, keywords)
        check_cancel(smoke, posting, keywords)
        check_refusals(smoke, done_slug)
        check_compare(smoke, done_slug)
        print(f"PASSED: {smoke.passed} checks")
        return 0
    except (SmokeFailure, urllib.error.URLError, KeyError, TypeError) as error:
        print(f"FAILED after {smoke.passed} checks: {error}", file=sys.stderr)
        log = sandbox / "tmp" / "next.log"
        if log.exists():
            print("--- next.log (tail)\n" + "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-30:]), file=sys.stderr)
        return 1
    finally:
        run_script("launch.py", "--close")
        if server:
            stop_process(server)
        if server_log:
            server_log.close()
        if args.keep:
            print(f"kept {sandbox}")
        else:
            time.sleep(1)
            try:
                make_sandbox.safe_rmtree(sandbox)
                sandbox.parent.rmdir()
            except OSError as error:
                print(f"note: could not remove {sandbox}: {error}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
