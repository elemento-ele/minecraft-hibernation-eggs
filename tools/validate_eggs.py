#!/usr/bin/env python3
"""Validate every egg in eggs/: JSON shape, variables, install script syntax,
duplicate names, variable defaults vs rules, config paths, placeholders,
and docs coverage (every egg listed in README.md, with a per-egg guide in
docs/eggs/ linked from docs/eggs/README.md)."""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

# Parse strictly before checking: --help prints usage, and a typo'd
# flag fails instead of silently running the full validation.
if sys.argv[1:]:
    print("usage: validate_eggs.py")
    print("Validate every egg in eggs/. No options.")
    sys.exit(0 if sys.argv[1:] in (["-h"], ["--help"]) else 2)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errors = []

files = sorted(glob.glob(os.path.join(ROOT, "eggs", "*.json")))
seen_names = {}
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

    # --- stronger checks ---
    if not re.fullmatch(r"egg-[a-z0-9-]+-hibernation\.json", name):
        errors.append(f"{name}: filename must be egg-<slug>-hibernation.json")
    egg_name = egg.get("name", "")
    if egg_name in seen_names:
        errors.append(f"{name}: duplicate egg name {egg_name!r} (also {seen_names[egg_name]})")
    seen_names[egg_name] = name
    if not egg_name.endswith("+ Hibernation"):
        errors.append(f"{name}: name should end with '+ Hibernation'")
    if len(egg.get("description", "")) < 40:
        errors.append(f"{name}: description too short")
    if "generated" not in egg.get("_comment", "").lower():
        errors.append(f"{name}: missing generated-by _comment (edit generators, not JSON)")
    for img_name, img in egg.get("docker_images", {}).items():
        if "/" not in img or ":" not in img:
            errors.append(f"{name}: docker image {img_name}={img} lacks registry/tag")
    inst = egg.get("scripts", {}).get("installation", {})
    if not inst.get("container") or inst.get("entrypoint") != "bash":
        errors.append(f"{name}: installation container/entrypoint missing or not bash")
    if "__" in script and re.search(r"__[A-Z]+__", script):
        errors.append(f"{name}: install script has unreplaced __PLACEHOLDER__")
    if "set -e" not in script:
        errors.append(f"{name}: install script missing set -e")
    # config file paths must be relative and safe
    try:
        for cfg_path in json.loads(egg["config"]["files"]):
            if cfg_path.startswith("/") or ".." in cfg_path.split("/"):
                errors.append(f"{name}: unsafe config path {cfg_path}")
    except Exception:
        pass  # already reported above
    # variable names + defaults against simple rules
    for v in egg.get("variables", []):
        env = v.get("env_variable", "")
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*", env):
            errors.append(f"{name}: bad env_variable {env!r}")
        default = str(v.get("default_value", ""))
        rules = v.get("rules", "")
        m = re.search(r"between:(\d+),(\d+)", rules)
        if m and default:
            try:
                if not (int(m.group(1)) <= int(default) <= int(m.group(2))):
                    errors.append(f"{name}: {env} default {default} outside {rules}")
            except ValueError:
                errors.append(f"{name}: {env} default {default!r} is not an integer")
        m = re.search(r"(?:^|\|)in:([^|]+)", rules)
        if m and default and default not in m.group(1).split(","):
            errors.append(f"{name}: {env} default {default!r} not in {m.group(1)}")
        m = re.search(r"max:(\d+)", rules)
        if m and len(default) > int(m.group(1)):
            errors.append(f"{name}: {env} default longer than max:{m.group(1)}")
    # hibernation essentials per family
    if "bedrock_hibernation.py" in egg.get("startup", ""):
        for req in ("TBSES", "KILL_TIME", "HIB_IPV6", "WAKE_ALLOWED_IPS"):
            if req not in var_names:
                errors.append(f"{name}: Bedrock egg missing variable {req}")
        if "NetherNet" not in script and "/v1/join" not in script:
            errors.append(f"{name}: Bedrock wrapper embedded without NetherNet signaling")
    elif "msh_server.bin" in egg.get("startup", ""):
        for req in ("MC_VERSION", "INTERNAL_PORT", "TBSES", "DL_PATH", "MSH_D_URL"):
            if req not in var_names:
                errors.append(f"{name}: Java egg missing variable {req}")
        internal = next((v for v in egg["variables"] if v["env_variable"] == "INTERNAL_PORT"), None)
        if internal and str(internal["default_value"]) == "25565":
            errors.append(f"{name}: INTERNAL_PORT default must not be the usual allocation port 25565")
    else:
        errors.append(f"{name}: startup is neither MSH nor Bedrock wrapper")
    # allocation port + port-variable sanity
    if "{{SERVER_PORT}}" not in egg.get("startup", ""):
        errors.append(f"{name}: startup must use {{{{SERVER_PORT}}}} (allocation port)")
    if not egg.get("config", {}).get("stop"):
        errors.append(f"{name}: config.stop is empty")
    defaults = {v["env_variable"]: str(v.get("default_value", ""))
                for v in egg.get("variables", [])}
    for port_var in ("INTERNAL_PORT", "GEYSER_PORT"):
        if port_var in defaults and defaults[port_var]:
            try:
                port = int(defaults[port_var])
                if not 1024 <= port <= 65535:
                    errors.append(f"{name}: {port_var} default {port} outside 1024-65535")
            except ValueError:
                errors.append(f"{name}: {port_var} default {defaults[port_var]!r} is not a port number")
    if (defaults.get("GEYSER_PORT") and defaults.get("INTERNAL_PORT")
            and defaults["GEYSER_PORT"] == defaults["INTERNAL_PORT"]):
        errors.append(f"{name}: GEYSER_PORT default must differ from INTERNAL_PORT")


# Docs coverage: a new egg must not ship undocumented. Every egg file is
# listed in the README table, has a guide docs/eggs/<slug>.md, and that
# guide is linked from the docs/eggs/README.md index.
def read_text(rel):
    try:
        with open(os.path.join(ROOT, rel)) as f:
            return f.read()
    except OSError:
        errors.append(f"missing {rel} (needed for docs coverage check)")
        return ""


readme = read_text("README.md")
guide_index = read_text(os.path.join("docs", "eggs", "README.md"))
for path in files:
    name = os.path.basename(path)
    m = re.fullmatch(r"egg-([a-z0-9-]+)-hibernation\.json", name)
    if not m:
        continue  # bad filename already reported above
    slug = m.group(1)
    if name not in readme:
        errors.append(f"{name}: not listed in README.md")
    if not os.path.isfile(os.path.join(ROOT, "docs", "eggs", slug + ".md")):
        errors.append(f"{name}: missing guide docs/eggs/{slug}.md")
    elif slug + ".md" not in guide_index:
        errors.append(f"{name}: guide docs/eggs/{slug}.md not linked "
                      "from docs/eggs/README.md")

print(f"checked {len(files)} eggs")
if errors:
    print("\n".join("ERROR " + e for e in errors))
    sys.exit(1)
print("all eggs valid")
