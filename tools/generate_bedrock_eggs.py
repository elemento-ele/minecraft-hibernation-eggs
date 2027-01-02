#!/usr/bin/env python3
"""Generate Bedrock hibernation eggs. Wrapper source: bedrock/bedrock_hibernation.py
(it is embedded into each egg install script so eggs are self-contained)."""
import json
import os
import sys
from datetime import datetime, timezone

# Parse strictly before writing anything: --help must not regenerate
# (and churn exported_at in) every Bedrock egg, and a typo'd flag must
# fail instead of silently regenerating.
if sys.argv[1:]:
    print("usage: generate_bedrock_eggs.py")
    print("Regenerate the Bedrock hibernation eggs in eggs/. No options.")
    sys.exit(0 if sys.argv[1:] in (["-h"], ["--help"]) else 2)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "eggs")
WRAPPER = open(os.path.join(ROOT, "bedrock", "bedrock_hibernation.py")).read()

HEADER = r"""#!/bin/bash
set -e
cd /mnt/server
export DEBIAN_FRONTEND=noninteractive
# Old installer images have dead apt repos, so never depend on apt:
# download static jq / busybox binaries when a tool is missing.
case "$(uname -m)" in
  x86_64|amd64) ARCH="amd64"; BB_ARCH="x86_64" ;;
  aarch64|arm64) ARCH="arm64"; BB_ARCH="aarch64" ;;
  *) ARCH="amd64"; BB_ARCH="x86_64" ;;
esac
if ! command -v jq >/dev/null 2>&1; then
  curl -fsSL "https://github.com/jqlang/jq/releases/latest/download/jq-linux-${ARCH}" -o /tmp/jq
  chmod +x /tmp/jq
  jq() { /tmp/jq "$@"; }
fi
if ! command -v unzip >/dev/null 2>&1 || ! command -v tar >/dev/null 2>&1; then
  curl -fsSL "https://busybox.net/downloads/binaries/1.35.0-${BB_ARCH}-linux-musl/busybox" -o /tmp/busybox || true
  if [ -f /tmp/busybox ]; then
    chmod +x /tmp/busybox
    command -v unzip >/dev/null 2>&1 || unzip() { /tmp/busybox unzip "$@"; }
    command -v tar >/dev/null 2>&1 || tar() { /tmp/busybox tar "$@"; }
  fi
fi
UA="Mozilla/5.0 (hibernation-eggs; +https://github.com/elemento-ele/minecraft-hibernation-eggs)"
fetch() { curl -fsSL -A "$UA" "$@"; }

cat > bedrock_hibernation.py <<'PYEOF'
__WRAPPER__
PYEOF
chmod +x bedrock_hibernation.py
"""

JRE_SNIPPET = r"""
if [ ! -x jre/bin/java ]; then
  echo "Downloading Java 21 runtime..."
  fetch "https://api.adoptium.net/v3/binary/latest/21/ga/linux/x64/jre/hotspot/normal/eclipse" -o jre.tar.gz
  mkdir -p jre-tmp && tar xzf jre.tar.gz -C jre-tmp --strip-components=1
  rm -rf jre && mv jre-tmp jre && rm -f jre.tar.gz
fi
"""

SOFTWARES = [
    dict(slug="vanilla-bedrock", name="Vanilla Bedrock",
         desc="Official Bedrock Dedicated Server.",
         command="./bedrock_server",
         extra=[("BEDROCK_VERSION", "Bedrock Version", "latest",
                 "Bedrock server version like 1.26.71.1, or latest.",
                 "required|string|max:30"),
                ("LD_LIBRARY_PATH", "LD Library Path", ".",
                 "Needed by bedrock_server binary.", "required|string|max:60")],
         config_files={"server.properties": {"parser": "properties", "find": {
             "server-port": "{{server.build.default.port}}",
             "server-portv6": "{{server.build.default.port}}",
             "transport": "nethernet"}}},
         snippet=r"""
if [ "${BEDROCK_VERSION:-latest}" = "latest" ]; then
  URL=$(fetch "https://net-secondary.web.minecraft-services.net/api/v1.0/download/links" \
    | jq -r '.result.links[] | select(.downloadType=="serverBedrockLinux") | .downloadUrl')
else
  URL="https://www.minecraft.net/bedrockdedicatedserver/bin-linux/bedrock-server-${BEDROCK_VERSION}.zip"
fi
echo "Downloading Vanilla Bedrock from $URL ..."
fetch "$URL" -o bedrock.zip
# Keep existing world/config files on reinstall
unzip -qo bedrock.zip -x "server.properties" "permissions.json" "allowlist.json" 2>/dev/null || unzip -qo bedrock.zip
rm -f bedrock.zip
chmod +x bedrock_server
"""),
    dict(slug="pocketmine", name="PocketMine-MP",
         desc="PocketMine-MP Bedrock server (PHP). x86_64 nodes only.",
         command="./bin/php7/bin/php ./PocketMine-MP.phar --no-wizard",
         extra=[],
         config_files={"server.properties": {"parser": "properties", "find": {
             "server-port": "{{server.build.default.port}}"}}},
         snippet=r"""
RELEASE=$(fetch "https://api.github.com/repos/pmmp/PocketMine-MP/releases/latest")
TAG=$(echo "$RELEASE" | jq -r '.tag_name')
echo "Downloading PocketMine-MP $TAG ..."
fetch "https://github.com/pmmp/PocketMine-MP/releases/download/$TAG/PocketMine-MP.phar" -o PocketMine-MP.phar
PHP_VER=$(fetch "https://github.com/pmmp/PocketMine-MP/releases/download/$TAG/build_info.json" | jq -r '.php_version')
echo "Downloading PHP $PHP_VER binary..."
fetch "https://github.com/pmmp/PHP-Binaries/releases/download/pm5-php-${PHP_VER}-latest/PHP-${PHP_VER}-Linux-x86_64-PM5.tar.gz" -o php.tar.gz
tar xzf php.tar.gz && rm -f php.tar.gz
chmod +x bin/php7/bin/php
"""),
    dict(slug="nukkit", name="Nukkit",
         desc="Nukkit Bedrock server (Java).",
         command="./jre/bin/java -Xms128M -Xmx{{SERVER_MEMORY}}M -jar server.jar --language eng",
         extra=[],
         config_files={"server.properties": {"parser": "properties", "find": {
             "server-port": "{{server.build.default.port}}"}}},
         snippet=JRE_SNIPPET + r"""
echo "Downloading Nukkit..."
META=$(fetch "https://repo.opencollab.dev/maven-snapshots/cn/nukkit/nukkit/1.0-SNAPSHOT/maven-metadata.xml")
VER=$(echo "$META" | grep -A2 '<extension>jar</extension>' | grep -o '<value>[^<]*</value>' | head -1 | sed 's/<[^>]*>//g')
[ -n "$VER" ] || { echo "Could not resolve Nukkit snapshot version"; exit 1; }
fetch "https://repo.opencollab.dev/maven-snapshots/cn/nukkit/nukkit/1.0-SNAPSHOT/nukkit-${VER}.jar" -o server.jar
"""),
    dict(slug="endstone", name="Endstone", container="python:3.12-slim",
         desc="Endstone Bedrock server (BDS + Python/C++ plugins). x86_64 nodes only.",
         command="./.endstone-packages/bin/endstone",
         extra=[("PYTHONPATH", "Python Path", ".endstone-packages",
                 "Where Endstone is installed.", "required|string|max:60")],
         config_files={"server.properties": {"parser": "properties", "find": {
             "server-port": "{{server.build.default.port}}",
             "server-portv6": "{{server.build.default.port}}",
             "transport": "nethernet"}}},
         snippet=r"""
apt-get install -y -qq python3 python3-pip >/dev/null
echo "Downloading Endstone..."
python3 -m pip install --quiet --break-system-packages --target .endstone-packages \
  --python-version 312 --only-binary=:all: --platform manylinux_2_31_x86_64 endstone
chmod +x .endstone-packages/bin/endstone
"""),
    dict(slug="powernukkitx", name="PowerNukkitX",
         desc="PowerNukkitX Bedrock server (Java).",
         command="./jre/bin/java -Xms128M -Xmx{{SERVER_MEMORY}}M -jar powernukkitx.jar",
         extra=[],
         config_files={"server.properties": {"parser": "properties", "find": {
             "server-port": "{{server.build.default.port}}"}}},
         snippet=JRE_SNIPPET + r"""
echo "Downloading PowerNukkitX..."
fetch "https://github.com/PowerNukkitX/PowerNukkitX/releases/latest/download/powernukkitx.jar" -o powernukkitx.jar
"""),
]


def var(name, display, default, desc, rules, viewable=True, editable=True):
    return {"name": display, "description": desc, "env_variable": name,
            "default_value": default, "user_viewable": viewable,
            "user_editable": editable, "rules": rules, "field_type": "text"}


now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")
for s in SOFTWARES:
    variables = [var(n, d, df, desc, r) for n, d, df, desc, r in s["extra"]] + [
        var("TBSES", "Hibernate After Empty (seconds)", "120",
            "Seconds with no players before the server hibernates.",
            "required|integer|between:10,86400"),
        var("KILL_TIME", "Kill After Stop Fails (seconds)", "30",
            "Seconds to wait for a clean stop before killing the server.",
            "required|integer|between:5,600"),
        var("HIB_MOTD", "Hibernating MOTD", "Bedrock Server",
            "Server name shown in the list while hibernating (before first wake).",
            "required|string|max:60"),
        var("BEDROCK_PROTOCOL", "Bedrock Protocol", "2259",
            "Protocol number shown while hibernating, before first wake. After first wake the real server reply is remembered automatically.",
            "required|integer|between:1,9999"),
        var("BEDROCK_VERSION_NAME", "Bedrock Version Name", "1.26.71",
            "Version name shown while hibernating, before first wake.",
            "required|string|max:30"),
        var("MAX_PLAYERS", "Max Players (hibernating list)", "10",
            "Max players shown in the server list while hibernating.",
            "required|integer|between:1,1000"),
        var("HIB_IPV6", "IPv6 Dual-Stack Wake Listener", "1",
            "1 = wrapper listens on IPv6+IPv4 while hibernating (falls back to IPv4). 0 = IPv4 only.",
            "required|integer|in:0,1"),
        var("WAKE_ALLOWED_IPS", "Wake Allowed IPs", "",
            "Comma-separated IPs allowed to wake the server. Empty = anyone. Player-name allowlist cannot be checked before join; the server still enforces its own allowlist.",
            "nullable|string|max:500"),
    ]
    script = HEADER.replace("__WRAPPER__", WRAPPER.rstrip()) + s["snippet"].strip() + "\n"
    egg = {
        "_comment": "DO NOT EDIT: FILE GENERATED BY tools/generate_bedrock_eggs.py",
        "meta": {"version": "PTDL_v2", "update_url": None},
        "exported_at": now,
        "name": f"{s['name']} + Hibernation",
        "author": "elemento-ele@users.noreply.github.com",
        "description": (f"{s['desc']} With Bedrock hibernation: the server only runs while "
                        "players are online. The server list shows Hibernating, joining "
                        "wakes it (rejoin if boot is slow), empty servers stop and free RAM. "
                        "Needs UDP+TCP on the same allocation port (TCP = NetherNet signaling)."),
        "features": [],
        "docker_images": {"Python 3.12": "ghcr.io/pterodactyl/yolks:python_3.12"},
        "file_denylist": [],
        "startup": ("python3 bedrock_hibernation.py --port {{SERVER_PORT}} "
                    "--timeout {{TBSES}} --kill-time {{KILL_TIME}} -- " + s["command"]),
        "config": {
            "files": json.dumps(s["config_files"], indent=4),
            "startup": json.dumps({"done": "listening for new clients"}),
            "logs": "{}",
            "stop": "^C",
        },
        "scripts": {"installation": {
            "script": script,
            "container": s.get("container", "ghcr.io/pterodactyl/installers:debian"),
            "entrypoint": "bash",
        }},
        "variables": variables,
    }
    path = os.path.join(OUT, f"egg-{s['slug']}-hibernation.json")
    with open(path, "w") as f:
        json.dump(egg, f, indent=4)
        f.write("\n")
    print("wrote", os.path.basename(path))
