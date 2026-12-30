#!/usr/bin/env python3
"""Tests for tools/check_download_links.py. No live network: urlopen and
the per-endpoint check are mocked.

Run: python3 tools/test_check_download_links.py
"""
import contextlib
import importlib.util
import io
import json
import os
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location(
    "check_download_links",
    os.path.join(ROOT, "tools", "check_download_links.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, n=-1):
        return b"x" * min(n, 10) if n and n > 0 else b""


def test_checks_table_shape():
    assert len(mod.CHECKS) == 29, len(mod.CHECKS)
    names = [c[0] for c in mod.CHECKS]
    assert len(names) == len(set(names)), "duplicate check names"
    for name, url, method, required in mod.CHECKS:
        assert url.startswith("https://"), (name, url)
        assert method in ("GET", "HEAD"), (name, method)
        assert isinstance(required, bool), name
    print("ok: CHECKS table shape (29 unique https endpoints)")


def test_check_success():
    seen = {}

    def fake_urlopen(req, timeout=None):
        seen["method"] = req.get_method()
        seen["ua"] = req.headers.get("User-agent")
        seen["timeout"] = timeout
        return FakeResponse()

    orig = mod.urllib.request.urlopen
    mod.urllib.request.urlopen = fake_urlopen
    try:
        status, err = mod.check("x", "https://example.invalid/", "GET")
    finally:
        mod.urllib.request.urlopen = orig
    assert (status, err) == (200, ""), (status, err)
    assert seen["method"] == "GET"
    assert "hibernation-eggs" in seen["ua"]
    assert seen["timeout"] == 25
    print("ok: check() success returns status, sends UA + timeout")


def test_github_token_only_for_github_api():
    env = {"GITHUB_TOKEN": "test-token"}
    gh = mod.headers_for("https://api.github.com/repos/x/y/releases", env)
    assert gh["Authorization"] == "Bearer test-token", gh
    # Token must never leak to other hosts, including lookalikes.
    for url in ("https://example.invalid/", "https://api.github.com.evil.invalid/",
                "https://github.com/jqlang/jq/releases/latest/download/jq-linux-amd64"):
        assert "Authorization" not in mod.headers_for(url, env), url
    # GH_TOKEN fallback, and no header at all without a token.
    assert mod.headers_for("https://api.github.com/x",
                           {"GH_TOKEN": "t2"})["Authorization"] == "Bearer t2"
    assert "Authorization" not in mod.headers_for("https://api.github.com/x", {})
    print("ok: GitHub token sent only to api.github.com")


def test_check_http_error():
    def fake_urlopen(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)

    orig = mod.urllib.request.urlopen
    mod.urllib.request.urlopen = fake_urlopen
    try:
        status, err = mod.check("x", "https://example.invalid/", "HEAD")
    finally:
        mod.urllib.request.urlopen = orig
    assert status == 403, status
    assert "403" in err
    print("ok: check() HTTP error returns code, does not raise")


def test_check_network_error():
    def fake_urlopen(req, timeout=None):
        raise OSError("dns boom")

    orig = mod.urllib.request.urlopen
    mod.urllib.request.urlopen = fake_urlopen
    try:
        status, err = mod.check("x", "https://example.invalid/", "GET")
    finally:
        mod.urllib.request.urlopen = orig
    assert status is None
    assert "dns boom" in err
    print("ok: check() network error returns None + message")


def run_main(checks, results, argv=None):
    """Run mod.main() with patched CHECKS/check; return (exit_code, stdout)."""
    orig_checks, orig_check = mod.CHECKS, mod.check
    mod.CHECKS = checks
    seen_timeouts = []
    def fake_check(name, url, method, timeout=25):
        seen_timeouts.append(timeout)
        return results[name]
    mod.check = fake_check
    run_main.seen_timeouts = seen_timeouts
    buf = io.StringIO()
    code = 0
    try:
        with contextlib.redirect_stdout(buf):
            mod.main(argv or [])
    except SystemExit as e:
        code = e.code
    finally:
        mod.CHECKS, mod.check = orig_checks, orig_check
    return code, buf.getvalue()


def test_main_all_ok():
    checks = [("A", "https://a.invalid/", "GET", True),
              ("B", "https://b.invalid/", "HEAD", False)]
    code, out = run_main(checks, {"A": (200, ""), "B": (301, "")})
    assert code == 0, out
    assert "checked 2 endpoints, 0 required failures" in out
    print("ok: main() exits 0 when all endpoints answer")


def test_main_required_failure():
    checks = [("A", "https://a.invalid/", "GET", True)]
    code, out = run_main(checks, {"A": (404, "not found")})
    assert code == 1, out
    assert "FAIL A" in out and "dead required endpoints: A" in out
    print("ok: main() exits 1 on required endpoint failure")


def test_main_optional_failure_is_warning():
    checks = [("A", "https://a.invalid/", "GET", True),
              ("BuildTools", "https://b.invalid/", "HEAD", False)]
    code, out = run_main(checks, {"A": (200, ""), "BuildTools": (403, "blocked")})
    assert code == 0, out
    assert "WARN BuildTools" in out
    assert "0 required failures" in out
    print("ok: main() warns (not fails) on optional endpoint failure")


def test_main_json_output():
    checks = [("A", "https://a.invalid/", "GET", True),
              ("BuildTools", "https://b.invalid/", "HEAD", False)]
    code, out = run_main(checks, {"A": (200, ""), "BuildTools": (403, "blocked")},
                         argv=["--json"])
    assert code == 0, out
    data = json.loads(out)
    assert data["checked"] == 2
    assert data["required_failures"] == []
    assert data["results"][0] == {"name": "A", "url": "https://a.invalid/",
                                  "method": "GET", "required": True,
                                  "status": 200, "error": "", "ok": True}
    assert data["results"][1]["ok"] is False
    # Required failure still exits 1 in JSON mode.
    code, out = run_main([("A", "https://a.invalid/", "GET", True)],
                         {"A": (404, "not found")}, argv=["--json"])
    assert code == 1, out
    assert json.loads(out)["required_failures"] == ["A"]
    print("ok: main(--json) prints JSON results, exit code unchanged")


def test_main_timeout_option():
    checks = [("A", "https://a.invalid/", "GET", True)]
    code, out = run_main(checks, {"A": (200, "")})
    assert code == 0 and run_main.seen_timeouts == [25], out
    code, out = run_main(checks, {"A": (200, "")}, argv=["--timeout", "5"])
    assert code == 0 and run_main.seen_timeouts == [5.0], out
    code, out = run_main(checks, {"A": (200, "")}, argv=["--timeout", "0"])
    assert code == 2 and "usage:" in out, out
    code, out = run_main(checks, {"A": (200, "")}, argv=["--timeout"])
    assert code == 2 and "usage:" in out, out
    print("ok: main(--timeout) passes timeout through, default 25, bad value exits 2")


def test_main_help_and_unknown_flag_run_no_checks():
    checks = [("A", "https://a.invalid/", "GET", True)]
    for flag in ("--help", "-h"):
        code, out = run_main(checks, {"A": (200, "")}, argv=[flag])
        assert code == 0 and "usage:" in out, out
        assert run_main.seen_timeouts == [], "help must not check endpoints"
    code, out = run_main(checks, {"A": (200, "")}, argv=["--bogus"])
    assert code == 2 and "usage:" in out, out
    assert run_main.seen_timeouts == [], "unknown flag must not check endpoints"
    print("ok: main(--help) exits 0 and unknown flag exits 2, neither checks")


if __name__ == "__main__":
    test_checks_table_shape()
    test_check_success()
    test_github_token_only_for_github_api()
    test_check_http_error()
    test_check_network_error()
    test_main_all_ok()
    test_main_required_failure()
    test_main_optional_failure_is_warning()
    test_main_json_output()
    test_main_timeout_option()
    test_main_help_and_unknown_flag_run_no_checks()
    print("all download-link checker tests passed")
