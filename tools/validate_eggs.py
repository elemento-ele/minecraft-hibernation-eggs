#!/usr/bin/env python3
"""Validate every egg in eggs/: JSON shape, variables, install script syntax."""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errors = []

files = sorted(glob.glob(os.path.join(ROOT, "eggs", "*.json")))
if not files:
    errors.append("no eggs found")

for path in files:
    name = os.path.basename(path)
    try:
        egg = json.load(open(path))
    except Exception as e:
        errors.append(f"{name}: invalid JSON: {e}")
        continue
    if egg.get("meta", {}).get("version") != "PTDL_v2":
        errors.append(f"{name}: meta.version is not PTDL_v2")
    for field in ("name", "author", "description", "startup", "docker_images", "config", "scripts", "variables"):
        if not egg.get(field):
            errors.append(f"{name}: missing {field}")
    if not egg.get("docker_images"):
        errors.append(f"{name}: no docker_images")

    var_names = [v["env_variable"] for v in egg.get("variables", [])]
    if len(var_names) != len(set(var_names)):
        errors.append(f"{name}: duplicate variable names")
    for v in egg.get("variables", []):
        for field in ("name", "env_variable", "default_value", "rules"):
            if field not in v:
                errors.append(f"{name}: variable {v.get('env_variable')} missing {field}")

    # Every {{VAR}} in startup must be a panel builtin or a defined variable
    builtins = {"SERVER_PORT", "SERVER_MEMORY", "SERVER_IP"}
    for var in re.findall(r"\{\{([A-Z_]+)\}\}", egg.get("startup", "")):
        if var not in builtins and var not in var_names:
            errors.append(f"{name}: startup uses undefined variable {var}")

    # Config files JSON must parse
    try:
        json.loads(egg["config"]["files"])
        json.loads(egg["config"]["startup"])
    except Exception as e:
        errors.append(f"{name}: config JSON invalid: {e}")

    # Install script must be valid bash
    script = egg.get("scripts", {}).get("installation", {}).get("script", "")
    if not script:
        errors.append(f"{name}: empty install script")
    else:
        with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as t:
            t.write(script)
            tmp = t.name
        r = subprocess.run(["bash", "-n", tmp], capture_output=True, text=True)
        os.unlink(tmp)
        if r.returncode != 0:
            errors.append(f"{name}: install script bash syntax: {r.stderr.strip()}")

print(f"checked {len(files)} eggs")
if errors:
    print("\n".join("ERROR " + e for e in errors))
    sys.exit(1)
print("all eggs valid")
