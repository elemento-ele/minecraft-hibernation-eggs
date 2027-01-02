#!/usr/bin/env python3
"""Tests for the egg generators. Generators write to <root>/eggs based on
their own file location, so tests copy them (plus the Bedrock wrapper)
into a temp tree and run them there. Real eggs are never overwritten.

Run: python3 tools/test_generate_eggs.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_tree(td):
    os.makedirs(os.path.join(td, "tools"))
    os.makedirs(os.path.join(td, "bedrock"))
    for name in ("generate_eggs.py", "generate_bedrock_eggs.py"):
        shutil.copy(os.path.join(ROOT, "tools", name),
                    os.path.join(td, "tools", name))
    shutil.copy(os.path.join(ROOT, "bedrock", "bedrock_hibernation.py"),
                os.path.join(td, "bedrock", "bedrock_hibernation.py"))


def run_generators(td):
    for name in ("generate_eggs.py", "generate_bedrock_eggs.py"):
        r = subprocess.run([sys.executable, os.path.join(td, "tools", name)],
                           capture_output=True, text=True)
        assert r.returncode == 0, (name, r.stdout, r.stderr)


def load_eggs(td):
    eggs = {}
    for filename in sorted(os.listdir(os.path.join(td, "eggs"))):
        with open(os.path.join(td, "eggs", filename)) as f:
            eggs[filename] = json.load(f)
    return eggs


def without_exported_at(eggs):
    cleaned = {}
    for filename, egg in eggs.items():
        egg = dict(egg)
        egg.pop("exported_at", None)
        cleaned[filename] = egg
    return cleaned


def main():
    # --help / unknown flags: usage only, no eggs written. A help flag
    # that regenerates churns exported_at in every egg file.
    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        for name in ("generate_eggs.py", "generate_bedrock_eggs.py"):
            for flag, code in (("--help", 0), ("-h", 0), ("--bogus", 2)):
                r = subprocess.run(
                    [sys.executable, os.path.join(td, "tools", name), flag],
                    capture_output=True, text=True)
                assert r.returncode == code, (name, flag, r.returncode, r.stdout)
                assert "usage:" in r.stdout, (name, flag, r.stdout)
        assert not os.path.exists(os.path.join(td, "eggs")), \
            "help/unknown flag must not write eggs"
        print("ok: generators --help exits 0, unknown flag exits 2, neither writes eggs")

    with tempfile.TemporaryDirectory() as td:
        make_tree(td)
        run_generators(td)
        eggs = load_eggs(td)

        # Count: 22 Java + 5 Bedrock = 27, same filenames as the real repo.
        assert len(eggs) == 27, sorted(eggs)
        real = set(os.listdir(os.path.join(ROOT, "eggs")))
        assert set(eggs) == real, (sorted(set(eggs) ^ real))
        print("ok: generators produce the same 27 egg filenames as the repo")

        # Naming convention + unique display names.
        names = []
        for filename, egg in eggs.items():
            assert re.fullmatch(r"egg-[a-z0-9-]+-hibernation\.json",
                                filename), filename
            assert egg["name"].endswith("+ Hibernation"), egg["name"]
            names.append(egg["name"])
        assert len(names) == len(set(names)), "duplicate egg names"
        print("ok: egg filenames and display names follow the convention")

        # Family split: Java eggs start MSH, Bedrock eggs start the wrapper
        # and embed its source in the install script.
        java = [e for e in eggs.values() if "msh_server.bin" in e["startup"]]
        bedrock = [e for e in eggs.values()
                   if "bedrock_hibernation.py" in e["startup"]]
        assert len(java) == 22, len(java)
        assert len(bedrock) == 5, len(bedrock)
        wrapper = open(os.path.join(
            ROOT, "bedrock", "bedrock_hibernation.py")).read().strip()
        for egg in bedrock:
            script = egg["scripts"]["installation"]["script"]
            assert wrapper in script, egg["name"]
        print("ok: 22 MSH Java eggs, 5 Bedrock eggs with wrapper embedded")

        # Every Java egg falls back to the official MSH GitHub release
        # when the primary host fails, but only with the default
        # MSH_D_URL so an admin-set mirror stays authoritative.
        for egg in java:
            script = egg["scripts"]["installation"]["script"]
            assert "api.github.com/repos/gekware/minecraft-server-hibernation/releases/latest" in script, egg["name"]
            assert '[ "$MSH_D_URL" = "https://msh.gekware.net/builds/egg/" ]' in script, egg["name"]
        print("ok: Java eggs have default-only MSH GitHub release fallback")

        # Generated eggs match the committed eggs except exported_at.
        # (If this fails, regenerate eggs and commit the result.)
        real_eggs = {}
        for filename in real:
            with open(os.path.join(ROOT, "eggs", filename)) as f:
                real_eggs[filename] = json.load(f)
        assert without_exported_at(eggs) == without_exported_at(real_eggs), \
            "generated eggs differ from committed eggs; regenerate"
        print("ok: generated eggs match committed eggs (except exported_at)")

        # Determinism: a second run changes nothing except exported_at.
        run_generators(td)
        eggs2 = load_eggs(td)
        assert without_exported_at(eggs) == without_exported_at(eggs2)
        print("ok: generators are deterministic (except exported_at)")

    print("all generator tests passed")


if __name__ == "__main__":
    main()
