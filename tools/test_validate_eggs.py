#!/usr/bin/env python3
"""Tests for tools/validate_eggs.py.

The validator is a top-level script (not importable), so each test copies
it plus the real eggs into a temp tree and runs it there as a subprocess.
Real eggs in this repo are never modified.

Run: python3 tools/test_validate_eggs.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_tree(td):
    os.makedirs(os.path.join(td, "tools"))
    shutil.copy(os.path.join(ROOT, "tools", "validate_eggs.py"),
                os.path.join(td, "tools", "validate_eggs.py"))
    shutil.copytree(os.path.join(ROOT, "eggs"), os.path.join(td, "eggs"))
    # Validator also checks docs coverage against these.
    shutil.copy(os.path.join(ROOT, "README.md"), os.path.join(td, "README.md"))
    shutil.copytree(os.path.join(ROOT, "docs", "eggs"),
                    os.path.join(td, "docs", "eggs"))


def run_validator(td, *args):
    return subprocess.run(
        [sys.executable, os.path.join(td, "tools", "validate_eggs.py"), *args],
        capture_output=True, text=True)


def edit_egg(td, filename, mutate):
    path = os.path.join(td, "eggs", filename)
    egg = json.load(open(path))
    mutate(egg)
    with open(path, "w") as f:
        json.dump(egg, f, indent=4)


def expect_fail(td, needle, what):
    r = run_validator(td)
    assert r.returncode == 1, f"{what}: validator passed, output:\n{r.stdout}"
    assert needle in r.stdout, f"{what}: {needle!r} not in output:\n{r.stdout}"
    print(f"ok: rejects {what}")


def main():
    # Real eggs, copied as-is, must validate.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        r = run_validator(td)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "checked 27 eggs" in r.stdout, r.stdout
        assert "all eggs valid" in r.stdout, r.stdout
        print("ok: real eggs validate")

    # Duplicate egg name.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        edit_egg(td, "egg-purpur-hibernation.json",
                 lambda e: e.update(name="Paper + Hibernation"))
        expect_fail(td, "duplicate egg name", "duplicate egg name")

    # Bad filename pattern.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        os.rename(os.path.join(td, "eggs", "egg-paper-hibernation.json"),
                  os.path.join(td, "eggs", "PaperEgg.json"))
        expect_fail(td, "filename must be", "bad egg filename")

    # Missing required Java variable.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        edit_egg(td, "egg-paper-hibernation.json",
                 lambda e: e.update(variables=[
                     v for v in e["variables"]
                     if v["env_variable"] != "INTERNAL_PORT"]))
        expect_fail(td, "missing variable INTERNAL_PORT",
                    "Java egg without INTERNAL_PORT")

    # Variable default outside its rules.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        def break_default(egg):
            for v in egg["variables"]:
                if v["env_variable"] == "TBSES":
                    v["default_value"] = "5"  # rules: between:10,86400
        edit_egg(td, "egg-paper-hibernation.json", break_default)
        expect_fail(td, "outside", "default outside variable rules")

    # Broken install script syntax.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        edit_egg(td, "egg-paper-hibernation.json",
                 lambda e: e["scripts"]["installation"].update(
                     script="#!/bin/bash\nset -e\nif [ ; then\n"))
        expect_fail(td, "bash syntax", "install script with bash syntax error")

    # Invalid JSON.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        with open(os.path.join(td, "eggs", "egg-paper-hibernation.json"),
                  "w") as f:
            f.write("{not json")
        expect_fail(td, "invalid JSON", "egg with invalid JSON")

    # Startup without the allocation port placeholder.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        edit_egg(td, "egg-paper-hibernation.json",
                 lambda e: e.update(startup=e["startup"].replace(
                     "{{SERVER_PORT}}", "25565")))
        expect_fail(td, "startup must use {{SERVER_PORT}}",
                    "startup without SERVER_PORT")

    # INTERNAL_PORT default outside the valid port range.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        def break_port(egg):
            for v in egg["variables"]:
                if v["env_variable"] == "INTERNAL_PORT":
                    v["default_value"] = "80"
                    v["rules"] = "required|integer"
        edit_egg(td, "egg-paper-hibernation.json", break_port)
        expect_fail(td, "outside 1024-65535", "INTERNAL_PORT below 1024")

    # GEYSER_PORT default equal to INTERNAL_PORT.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        def clash_ports(egg):
            for v in egg["variables"]:
                if v["env_variable"] == "GEYSER_PORT":
                    v["default_value"] = "25575"
        edit_egg(td, "egg-paper-geyser-hibernation.json", clash_ports)
        expect_fail(td, "GEYSER_PORT default must differ",
                    "GEYSER_PORT equal to INTERNAL_PORT")

    # Egg guide missing from docs/eggs/.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        os.remove(os.path.join(td, "docs", "eggs", "paper.md"))
        expect_fail(td, "missing guide docs/eggs/paper.md",
                    "egg without a guide")

    # Egg not listed in README.md.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        readme = os.path.join(td, "README.md")
        text = open(readme).read().replace("egg-paper-hibernation.json",
                                           "egg-paper.json")
        with open(readme, "w") as f:
            f.write(text)
        expect_fail(td, "not listed in README.md",
                    "egg missing from README")

    # Guide not linked from the docs/eggs index.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        index = os.path.join(td, "docs", "eggs", "README.md")
        text = open(index).read().replace("paper.md", "paper-guide.md")
        with open(index, "w") as f:
            f.write(text)
        expect_fail(td, "not linked from docs/eggs/README.md",
                    "guide missing from docs index")

    # --help prints usage without validating; unknown flag exits 2.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        for flag, code in (("--help", 0), ("-h", 0), ("--bogus", 2)):
            r = run_validator(td, flag)
            assert r.returncode == code, (flag, r.returncode, r.stdout)
            assert "usage:" in r.stdout, (flag, r.stdout)
            assert "checked" not in r.stdout, (flag, r.stdout)
        print("ok: validator --help exits 0, unknown flag exits 2, neither validates")

    print("all validator tests passed")


if __name__ == "__main__":
    main()
