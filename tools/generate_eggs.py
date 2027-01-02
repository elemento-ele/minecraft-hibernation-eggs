#!/usr/bin/env python3
"""Generate Pterodactyl hibernation eggs (MSH) for Minecraft Java softwares.

Fresh eggs written for this repo. Concept/credit: gekware MSH +
gekware/minecraft-server-hibernation-pterodactyl-egg (MIT).
Run: python3 tools/generate_eggs.py
"""
import json
import os
import sys
from datetime import datetime, timezone

# Parse strictly before writing anything: --help must not regenerate
# (and churn exported_at in) every Java egg, and a typo'd flag must
# fail instead of silently regenerating.
if sys.argv[1:]:
    print("usage: generate_eggs.py")
    print("Regenerate the Java hibernation eggs in eggs/. No options.")
    sys.exit(0 if sys.argv[1:] in (["-h"], ["--help"]) else 2)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "eggs")
os.makedirs(OUT, exist_ok=True)

JAVA_IMAGES = {
    "25": "ghcr.io/pterodactyl/yolks:java_25",
    "21": "ghcr.io/pterodactyl/yolks:java_21",
    "17": "ghcr.io/pterodactyl/yolks:java_17",
    "11": "ghcr.io/pterodactyl/yolks:java_11",
    "8": "ghcr.io/pterodactyl/yolks:java_8",
}

COMMON_HEADER = r"""#!/bin/bash
# Hibernation egg install script - downloads the server software + MSH.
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

download_msh() {
  local arch
  case "$(uname -m)" in
    x86_64|amd64) arch="amd64" ;;
    aarch64|arm64) arch="arm64" ;;
    *) echo "Unsupported CPU arch: $(uname -m)"; exit 1 ;;
  esac
  echo "Downloading MSH (minecraft-server-hibernation) for $arch..."
  if fetch "${MSH_D_URL}msh-linux-${arch}.bin" -o msh_server.bin && [ -s msh_server.bin ]; then
    :
  elif [ "$MSH_D_URL" = "https://msh.gekware.net/builds/egg/" ]; then
    # Primary host blocks some networks (seen 2026-12-28), so fall back to
    # the official GitHub release asset for this arch. Only with the
    # default MSH_D_URL: an admin-set mirror stays authoritative.
    echo "Primary MSH download failed, trying official GitHub release..."
    local url
    url=$(fetch "https://api.github.com/repos/gekware/minecraft-server-hibernation/releases/latest" \
      | jq -r --arg suffix "linux-${arch}.bin" \
        '[.assets[] | select(.name | endswith($suffix))][0].browser_download_url // empty')
    if [ -z "$url" ]; then
      echo "Could not find MSH linux-${arch} asset in the latest GitHub release."
      exit 1
    fi
    fetch "$url" -o msh_server.bin
  else
    echo "MSH download failed from MSH_D_URL=$MSH_D_URL"
    exit 1
  fi
  if [ ! -s msh_server.bin ]; then
    echo "MSH download produced an empty file."
    exit 1
  fi
  chmod +x msh_server.bin
}

# $1 = start command template stored in msh-config.json
write_configs() {
  local start_cmd="$1"
  if [ -s msh-config.json ] && jq empty msh-config.json 2>/dev/null; then
    jq --arg f "$SERVER_JARFILE" --arg s "$start_cmd" \
      '.Server.Folder="." | .Server.FileName=$f | .Commands.StartServer=$s | .Commands.StopServer="stop"' \
      msh-config.json > msh-config.tmp && mv msh-config.tmp msh-config.json
  else
    cat > msh-config.json <<EOF
{
  "Server": { "Folder": ".", "FileName": "$SERVER_JARFILE", "Version": "26.4.1", "Protocol": 779 },
  "Commands": {
    "StartServer": "$start_cmd",
    "StartServerParam": "-Xms128M -Xmx1024M",
    "StopServer": "stop",
    "StopServerAllowKill": 30
  },
  "Msh": {
    "Debug": 2, "ID": "", "MshPort": 25555, "MshPortQuery": 25555,
    "EnableQuery": true, "TimeBeforeStoppingEmptyServer": 120,
    "SuspendAllow": false, "SuspendRefresh": 30,
    "InfoHibernation": "                   §fserver status:\\n                   §b§lHIBERNATING",
    "InfoStarting": "                   §fserver status:\\n                    §6§lWARMING UP",
    "NotifyUpdate": true, "NotifyMessage": true,
    "Whitelist": [], "WhitelistImport": false,
    "ShowResourceUsage": false, "ShowInternetUsage": false
  }
}
EOF
  fi
  if [ ! -f server.properties ]; then
    cat > server.properties <<EOF
server-ip=0.0.0.0
server-port=${INTERNAL_PORT}
query.port=${INTERNAL_PORT}
enable-query=true
max-tick-time=-1
motd=A Minecraft Server
EOF
  fi
  echo "Done. Players join on the panel allocation port; Minecraft itself runs on internal port ${INTERNAL_PORT}."
}

JAR_START='java <Commands.StartServerParam> -jar <Server.FileName> nogui'
ARGS_START='java <Commands.StartServerParam> @unix_args.txt nogui'
"""

# Each software: slug, display name, description, default java, install container,
# extra variables, download snippet (bash). Snippet must set START_CMD.
SOFTWARES = []


def sw(slug, name, desc, java, container, extra_vars, snippet, jarfile="server.jar", mc_default="latest", config_extra=None):
    SOFTWARES.append(dict(slug=slug, name=name, desc=desc, java=java, container=container,
                          extra=extra_vars, snippet=snippet, jarfile=jarfile, mc=mc_default,
                          config_extra=config_extra or {}))


DEBIAN = "ghcr.io/pterodactyl/installers:debian"
TEMURIN25 = "eclipse-temurin:25-jdk"

FILL_SNIPPET = r"""
PROJECT="__PROJECT__"
API="__API__"
if [ -n "${DL_PATH:-}" ]; then
  fetch "$DL_PATH" -o "$SERVER_JARFILE"
else
  if [ "$MC_VERSION" = "latest" ]; then
    MC_VERSION=$(fetch "$API/projects/$PROJECT" | jq -r '[.versions[][] | select(test("-") | not)][0]')
  fi
  if [ "${BUILD_NUMBER:-latest}" = "latest" ]; then
    URL=$(fetch "$API/projects/$PROJECT/versions/$MC_VERSION/builds/latest" | jq -r '.downloads."server:default".url')
  else
    URL=$(fetch "$API/projects/$PROJECT/versions/$MC_VERSION/builds/$BUILD_NUMBER" | jq -r '.downloads."server:default".url')
  fi
  echo "Downloading $PROJECT $MC_VERSION ..."
  fetch "$URL" -o "$SERVER_JARFILE"
fi
START_CMD="$JAR_START"
"""

sw("vanilla", "Vanilla", "Official Mojang vanilla server.", "25", DEBIAN, [], r"""
if [ -n "${DL_PATH:-}" ]; then
  fetch "$DL_PATH" -o "$SERVER_JARFILE"
else
  MANIFEST=$(fetch "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json")
  if [ "$MC_VERSION" = "latest" ]; then
    MC_VERSION=$(echo "$MANIFEST" | jq -r '.latest.release')
  fi
  VURL=$(echo "$MANIFEST" | jq -r --arg v "$MC_VERSION" '.versions[] | select(.id==$v) | .url')
  [ -n "$VURL" ] || { echo "Minecraft version $MC_VERSION not found"; exit 1; }
  URL=$(fetch "$VURL" | jq -r '.downloads.server.url')
  echo "Downloading Vanilla $MC_VERSION ..."
  fetch "$URL" -o "$SERVER_JARFILE"
fi
START_CMD="$JAR_START"
""")

for slug, name, api in [("paper", "Paper", "https://fill.papermc.io/v3"),
                        ("folia", "Folia", "https://fill.papermc.io/v3"),
                        ("leaf", "Leaf", "https://dl.leafmc.one/v3")]:
    sw(slug, name, f"{name} server software.", "25", DEBIAN,
       [("BUILD_NUMBER", "Build Number", "latest", "Build number, or latest.", "required|string|max:20")],
       FILL_SNIPPET.replace("__PROJECT__", slug).replace("__API__", api))

sw("paper-geyser", "Paper + Geyser Crossplay",
   "Paper with Geyser + Floodgate: Java and Bedrock players on one server. "
   "Java players join on the allocation port and wake the server. Bedrock players join "
   "on GEYSER_PORT (needs a second allocation, TCP+UDP same port, NetherNet transport) "
   "and can only join while the server is awake - a Bedrock join alone cannot wake it.", "25", DEBIAN,
   [("BUILD_NUMBER", "Build Number", "latest", "Paper build number, or latest.", "required|string|max:20"),
    ("GEYSER_PORT", "Geyser Bedrock Port", "19132",
     "Port Bedrock players join on (TCP signaling + UDP gameplay). Must be a second allocation on this server.",
     "required|integer|between:1025,65535")],
   FILL_SNIPPET.replace("__PROJECT__", "paper").replace("__API__", "https://fill.papermc.io/v3") + r"""
mkdir -p plugins
echo "Downloading Geyser + Floodgate..."
fetch "https://download.geysermc.org/v2/projects/geyser/versions/latest/builds/latest/downloads/spigot" -o plugins/Geyser-Spigot.jar
fetch "https://download.geysermc.org/v2/projects/floodgate/versions/latest/builds/latest/downloads/spigot" -o plugins/floodgate-spigot.jar
""",
   config_extra={
       "plugins/Geyser-Spigot/config.yml": {"parser": "yaml", "find": {
           "bedrock.address": "0.0.0.0",
           "bedrock.port": "{{env.GEYSER_PORT}}",
           "remote.address": "127.0.0.1",
           "remote.port": "{{env.INTERNAL_PORT}}",
           "remote.auth-type": "floodgate",
       }},
       # Geyser reads these system properties at startup (NetherNet on,
       # signaling+gameplay on GEYSER_PORT). Full msh-config find repeated
       # because config_extra replaces that file entry.
       "msh-config.json": {"parser": "json", "find": {
           "Server.FileName": "{{env.SERVER_JARFILE}}",
           "Commands.StartServerParam": "-Xms128M -Xmx{{server.build.memory}}M -Dterminal.jline=false -Dterminal.ansi=true -DgeyserTransport=nethernet -DgeyserUdpPort={{env.GEYSER_PORT}}",
           "Commands.StopServerAllowKill": "{{env.KILL_TIME}}",
           "Msh.MshPort": "{{server.build.default.port}}",
           "Msh.MshPortQuery": "{{server.build.default.port}}",
           "Msh.TimeBeforeStoppingEmptyServer": "{{env.TBSES}}",
           "Msh.Debug": "{{env.DEBUG_LVL}}",
       }},
   })

sw("purpur", "Purpur", "Purpur server software (Paper fork).", "25", DEBIAN,
   [("BUILD_NUMBER", "Build Number", "latest", "Build number, or latest.", "required|string|max:20")], r"""
if [ -n "${DL_PATH:-}" ]; then
  fetch "$DL_PATH" -o "$SERVER_JARFILE"
else
  if [ "$MC_VERSION" = "latest" ]; then
    MC_VERSION=$(fetch "https://api.purpurmc.org/v2/purpur" | jq -r '.metadata.current')
  fi
  echo "Downloading Purpur $MC_VERSION build ${BUILD_NUMBER:-latest} ..."
  fetch "https://api.purpurmc.org/v2/purpur/$MC_VERSION/${BUILD_NUMBER:-latest}/download" -o "$SERVER_JARFILE"
fi
START_CMD="$JAR_START"
""")

sw("canvas", "Canvas", "CanvasMC server software (Folia fork).", "25", DEBIAN,
   [("BUILD_NUMBER", "Build Number", "latest", "Canvas build number, or latest.", "required|string|max:20")], r"""
if [ -n "${DL_PATH:-}" ]; then
  fetch "$DL_PATH" -o "$SERVER_JARFILE"
else
  BUILDS=$(fetch "https://canvasmc.io/api/v2/builds?project=canvas")
  if [ "${BUILD_NUMBER:-latest}" != "latest" ]; then
    URL=$(echo "$BUILDS" | jq -r --argjson b "$BUILD_NUMBER" '.builds[] | select(.buildNumber==$b) | .downloadUrl' | head -1)
  elif [ "$MC_VERSION" != "latest" ]; then
    URL=$(echo "$BUILDS" | jq -r --arg v "$MC_VERSION" '.builds[] | select(.channelVersion==$v) | .downloadUrl' | head -1)
  else
    URL=$(echo "$BUILDS" | jq -r '.builds[0].downloadUrl')
  fi
  [ -n "$URL" ] && [ "$URL" != "null" ] || { echo "Canvas build not found for MC_VERSION=$MC_VERSION BUILD_NUMBER=${BUILD_NUMBER:-latest}"; exit 1; }
  echo "Downloading Canvas ..."
  fetch "$URL" -o "$SERVER_JARFILE"
fi
START_CMD="$JAR_START"
""")

sw("pufferfish", "Pufferfish", "Pufferfish server software (Paper fork, up to 1.21). MC_VERSION is the job version like 1.21, 1.20, 1.19.", "21", DEBIAN, [], r"""
if [ -n "${DL_PATH:-}" ]; then
  fetch "$DL_PATH" -o "$SERVER_JARFILE"
else
  if [ "$MC_VERSION" = "latest" ]; then MC_VERSION="1.21"; fi
  JOB="Pufferfish-$MC_VERSION"
  ART=$(fetch "https://ci.pufferfish.host/job/$JOB/lastSuccessfulBuild/api/json" | jq -r '.artifacts[0].relativePath')
  [ -n "$ART" ] && [ "$ART" != "null" ] || { echo "Pufferfish job $JOB not found"; exit 1; }
  echo "Downloading Pufferfish $MC_VERSION ..."
  fetch "https://ci.pufferfish.host/job/$JOB/lastSuccessfulBuild/artifact/$ART" -o "$SERVER_JARFILE"
fi
START_CMD="$JAR_START"
""")

for slug, name in [("spigot", "Spigot"), ("craftbukkit", "CraftBukkit")]:
    sw(slug, name, f"{name} built with Spigot BuildTools. Install takes some minutes.", "25", TEMURIN25, [], r"""
if [ -n "${DL_PATH:-}" ]; then
  fetch "$DL_PATH" -o "$SERVER_JARFILE"
else
  if ! command -v git >/dev/null 2>&1; then
    apt-get update -qq && apt-get install -y -qq git >/dev/null
  fi
  git config --global user.email "egg@localhost" || true
  git config --global user.name "egg" || true
  fetch "https://hub.spigotmc.org/jenkins/job/BuildTools/lastSuccessfulBuild/artifact/target/BuildTools.jar" -o BuildTools.jar
  echo "Building __NAME__ $MC_VERSION with BuildTools (slow) ..."
  java -jar BuildTools.jar --rev "$MC_VERSION"
  BUILT=$(ls __PREFIX__-*.jar 2>/dev/null | head -1)
  [ -n "$BUILT" ] || { echo "BuildTools did not produce a __NAME__ jar"; exit 1; }
  mv "$BUILT" "$SERVER_JARFILE"
  rm -rf BuildTools.jar Bukkit CraftBukkit Spigot BuildData apache-maven-* work
fi
START_CMD="$JAR_START"
""".replace("__NAME__", name).replace("__PREFIX__", slug))

FABRIC_SNIPPET = r"""
META="__META__"
if [ -n "${DL_PATH:-}" ]; then
  fetch "$DL_PATH" -o "$SERVER_JARFILE"
else
  if [ "$MC_VERSION" = "latest" ]; then
    MC_VERSION=$(fetch "$META/versions/game" | jq -r '[.[] | select(.stable==true)][0].version')
  fi
  if [ "${LOADER_VERSION:-latest}" = "latest" ]; then
    LOADER_VERSION=$(fetch "$META/versions/loader" | jq -r '[.[] | select(.stable==true)][0].version')
  fi
  if [ "${INSTALLER_VERSION:-latest}" = "latest" ]; then
    INSTALLER_VERSION=$(fetch "$META/versions/installer" | jq -r '[.[] | select(.stable==true)][0].version')
  fi
  echo "Downloading __NAME__ $MC_VERSION loader $LOADER_VERSION ..."
  fetch "$META/versions/loader/$MC_VERSION/$LOADER_VERSION/$INSTALLER_VERSION/server/jar" -o "$SERVER_JARFILE"
fi
START_CMD="$JAR_START"
"""
LOADER_VARS = [("LOADER_VERSION", "Loader Version", "latest", "Loader version, or latest.", "required|string|max:30"),
               ("INSTALLER_VERSION", "Installer Version", "latest", "Installer version, or latest.", "required|string|max:30")]
sw("fabric", "Fabric", "Fabric modded server.", "25", DEBIAN, LOADER_VARS,
   FABRIC_SNIPPET.replace("__META__", "https://meta.fabricmc.net/v2").replace("__NAME__", "Fabric"),
   jarfile="fabric-server-launch.jar")
sw("legacy-fabric", "Legacy Fabric", "Legacy Fabric for old Minecraft versions (1.13.2 and below).", "8", DEBIAN, LOADER_VARS,
   FABRIC_SNIPPET.replace("__META__", "https://meta.legacyfabric.net/v2").replace("__NAME__", "Legacy Fabric"),
   jarfile="fabric-server-launch.jar")

sw("quilt", "Quilt", "Quilt modded server.", "25", TEMURIN25, [], r"""
if [ -n "${DL_PATH:-}" ]; then
  fetch "$DL_PATH" -o "$SERVER_JARFILE"
else
  if [ "$MC_VERSION" = "latest" ]; then
    MC_VERSION=$(fetch "https://meta.quiltmc.org/v3/versions/game" | jq -r '[.[] | select(.stable==true)][0].version')
  fi
  INSTALLER_URL=$(fetch "https://meta.quiltmc.org/v3/versions/installer" | jq -r '.[0].url')
  fetch "$INSTALLER_URL" -o quilt-installer.jar
  echo "Installing Quilt $MC_VERSION ..."
  java -jar quilt-installer.jar install server "$MC_VERSION" --install-dir=. --download-server
  rm -f quilt-installer.jar
  [ -f quilt-server-launch.jar ] || { echo "Quilt install failed: quilt-server-launch.jar missing"; exit 1; }
fi
START_CMD="$JAR_START"
""", jarfile="quilt-server-launch.jar")

sw("forge", "Forge", "Minecraft Forge modded server.", "25", TEMURIN25,
   [("FORGE_VERSION", "Forge Version", "latest", "Forge version, or latest / recommended.", "required|string|max:30")], r"""
if [ -n "${DL_PATH:-}" ]; then
  fetch "$DL_PATH" -o "$SERVER_JARFILE"
  START_CMD="$JAR_START"
else
  PROMOS=$(fetch "https://files.minecraftforge.net/net/minecraftforge/forge/promotions_slim.json")
  if [ "$MC_VERSION" = "latest" ]; then
    MC_VERSION=$(echo "$PROMOS" | jq -r '.promos | keys[] | select(endswith("-latest")) | rtrimstr("-latest")' | sort -V | tail -1)
  fi
  if [ "${FORGE_VERSION:-latest}" = "latest" ] || [ "${FORGE_VERSION:-latest}" = "recommended" ]; then
    FORGE_VERSION=$(echo "$PROMOS" | jq -r --arg k "$MC_VERSION-$FORGE_VERSION" '.promos[$k] // empty')
    if [ -z "$FORGE_VERSION" ]; then
      FORGE_VERSION=$(echo "$PROMOS" | jq -r --arg k "$MC_VERSION-latest" '.promos[$k] // empty')
    fi
  fi
  [ -n "$FORGE_VERSION" ] || { echo "No Forge build for Minecraft $MC_VERSION"; exit 1; }
  echo "Installing Forge $MC_VERSION-$FORGE_VERSION ..."
  fetch "https://maven.minecraftforge.net/net/minecraftforge/forge/$MC_VERSION-$FORGE_VERSION/forge-$MC_VERSION-$FORGE_VERSION-installer.jar" -o forge-installer.jar
  java -jar forge-installer.jar --installServer
  rm -f forge-installer.jar forge-installer.jar.log
  ARGS=$(find libraries/net/minecraftforge/forge -name unix_args.txt 2>/dev/null | head -1)
  if [ -n "$ARGS" ]; then
    cp "$ARGS" unix_args.txt
    START_CMD="$ARGS_START"
  else
    BUILT=$(ls forge-*.jar 2>/dev/null | grep -v installer | head -1)
    [ -n "$BUILT" ] || { echo "Forge install failed: no unix_args.txt and no forge jar"; exit 1; }
    mv "$BUILT" "$SERVER_JARFILE"
    START_CMD="$JAR_START"
  fi
fi
""")

sw("neoforge", "NeoForge", "NeoForge modded server. Set NEOFORGE_VERSION for a specific build; MC_VERSION latest uses newest NeoForge.", "25", TEMURIN25,
   [("NEOFORGE_VERSION", "NeoForge Version", "latest", "NeoForge version like 21.1.200, or latest.", "required|string|max:30")], r"""
if [ -n "${DL_PATH:-}" ]; then
  fetch "$DL_PATH" -o "$SERVER_JARFILE"
  START_CMD="$JAR_START"
else
  if [ "${NEOFORGE_VERSION:-latest}" = "latest" ]; then
    META=$(fetch "https://maven.neoforged.net/releases/net/neoforged/neoforge/maven-metadata.xml")
    if [ "$MC_VERSION" = "latest" ]; then
      NEOFORGE_VERSION=$(echo "$META" | sed -n 's:.*<release>\(.*\)</release>.*:\1:p' | head -1)
    else
      # 1.21.1 -> prefix 21.1. ; 26.3 -> prefix 26.3.
      PREFIX=$(echo "$MC_VERSION" | sed 's/^1\.//')
      NEOFORGE_VERSION=$(echo "$META" | sed -n 's:.*<version>\(.*\)</version>.*:\1:p' | grep "^${PREFIX}\." | grep -v - | sort -V | tail -1)
    fi
  fi
  [ -n "$NEOFORGE_VERSION" ] || { echo "No NeoForge build found for MC_VERSION=$MC_VERSION"; exit 1; }
  echo "Installing NeoForge $NEOFORGE_VERSION ..."
  fetch "https://maven.neoforged.net/releases/net/neoforged/neoforge/$NEOFORGE_VERSION/neoforge-$NEOFORGE_VERSION-installer.jar" -o neoforge-installer.jar
  java -jar neoforge-installer.jar --installServer
  rm -f neoforge-installer.jar neoforge-installer.jar.log
  ARGS=$(find libraries/net/neoforged/neoforge -name unix_args.txt 2>/dev/null | head -1)
  [ -n "$ARGS" ] || { echo "NeoForge install failed: unix_args.txt missing"; exit 1; }
  cp "$ARGS" unix_args.txt
  START_CMD="$ARGS_START"
fi
""")

sw("arclight", "Arclight", "Arclight hybrid server (mods + plugins).", "25", DEBIAN,
   [("ARCLIGHT_LOADER", "Arclight Loader", "neoforge", "Loader: neoforge, forge or fabric.", "required|string|in:neoforge,forge,fabric")], r"""
if [ -n "${DL_PATH:-}" ]; then
  fetch "$DL_PATH" -o "$SERVER_JARFILE"
else
  RELEASES=$(fetch "https://api.github.com/repos/IzzelAliz/Arclight/releases?per_page=30")
  if [ "$MC_VERSION" = "latest" ]; then
    URL=$(echo "$RELEASES" | jq -r --arg l "arclight-${ARCLIGHT_LOADER}-" '[.[].assets[] | select(.name | startswith($l))][0].browser_download_url // empty')
  else
    URL=$(echo "$RELEASES" | jq -r --arg l "arclight-${ARCLIGHT_LOADER}-${MC_VERSION}-" '[.[].assets[] | select(.name | startswith($l))][0].browser_download_url // empty')
  fi
  [ -n "$URL" ] || { echo "No Arclight $ARCLIGHT_LOADER build for MC_VERSION=$MC_VERSION"; exit 1; }
  echo "Downloading Arclight ..."
  fetch "$URL" -o "$SERVER_JARFILE"
fi
START_CMD="$JAR_START"
""")

MOHIST_SNIPPET = r"""
PROJECT="__PROJECT__"
if [ -n "${DL_PATH:-}" ]; then
  fetch "$DL_PATH" -o "$SERVER_JARFILE"
else
  if [ "$MC_VERSION" = "latest" ]; then
    # API also lists versions without builds, pick newest version that has one
    for V in $(fetch "https://api.mohistmc.com/project/$PROJECT/versions" | jq -r '.[].name' | sort -Vr); do
      if curl -fsSI -A "$UA" "https://api.mohistmc.com/project/$PROJECT/$V/builds/latest/download" >/dev/null 2>&1; then
        MC_VERSION="$V"; break
      fi
    done
  fi
  echo "Downloading __NAME__ $MC_VERSION ..."
  fetch "https://api.mohistmc.com/project/$PROJECT/$MC_VERSION/builds/latest/download" -o "$SERVER_JARFILE"
fi
START_CMD="$JAR_START"
"""
sw("mohist", "Mohist", "Mohist hybrid server (Forge mods + plugins).", "21", DEBIAN, [],
   MOHIST_SNIPPET.replace("__PROJECT__", "mohist").replace("__NAME__", "Mohist"))
sw("youer", "Youer", "Youer hybrid server (NeoForge mods + plugins).", "25", DEBIAN, [],
   MOHIST_SNIPPET.replace("__PROJECT__", "youer").replace("__NAME__", "Youer"))
sw("banner", "Banner", "Banner hybrid server (Fabric mods + plugins).", "21", DEBIAN, [],
   MOHIST_SNIPPET.replace("__PROJECT__", "banner").replace("__NAME__", "Banner"))

sw("sponge-vanilla", "SpongeVanilla", "SpongeVanilla server software.", "25", DEBIAN, [], r"""
if [ -n "${DL_PATH:-}" ]; then
  fetch "$DL_PATH" -o "$SERVER_JARFILE"
else
  API="https://dl-api.spongepowered.org/v2/groups/org.spongepowered/artifacts/spongevanilla"
  VERSION=""
  if [ "$MC_VERSION" = "latest" ]; then
    # newest Minecraft tag that actually has a recommended SpongeVanilla build
    for V in $(fetch "$API" | jq -r '.tags.minecraft[]' | grep -v -); do
      VERSION=$(fetch "$API/versions?tags=minecraft:$V&recommended=true" | jq -r '.artifacts | keys[0] // empty')
      if [ -n "$VERSION" ]; then MC_VERSION="$V"; break; fi
    done
  else
    VERSION=$(fetch "$API/versions?tags=minecraft:$MC_VERSION&recommended=true" | jq -r '.artifacts | keys[0] // empty')
  fi
  [ -n "$VERSION" ] || { echo "No SpongeVanilla build for Minecraft $MC_VERSION"; exit 1; }
  URL=$(fetch "$API/versions/$VERSION" | jq -r '[.assets[] | select(.classifier=="" and .extension=="jar")][0].downloadUrl // empty')
  [ -n "$URL" ] || { echo "SpongeVanilla download asset not found"; exit 1; }
  echo "Downloading SpongeVanilla $VERSION ..."
  fetch "$URL" -o "$SERVER_JARFILE"
fi
START_CMD="$JAR_START"
""")

sw("modrinth-modpack", "Modrinth Modpack",
   "Modrinth modpack (.mrpack) server: set MODPACK_URL to a direct .mrpack link or MODRINTH_SLUG to a Modrinth project slug. "
   "Install reads modrinth.index.json, installs the matching loader (Fabric/Quilt/Forge/NeoForge/Vanilla), downloads server-side files only "
   "(env.server unsupported skipped, sha1 checked), applies overrides + server-overrides. Pick the Java image matching the pack Minecraft version.",
   "21", TEMURIN25,
   [("MODPACK_URL", "Modpack .mrpack URL", "",
     "Direct download URL of a .mrpack file. Leave empty to use MODRINTH_SLUG.",
     "nullable|string|max:500"),
    ("MODRINTH_SLUG", "Modrinth Project Slug", "",
     "Modrinth modpack slug like fabulously-optimized. Used when MODPACK_URL is empty; newest version file is installed.",
     "nullable|string|max:100"),
    ("MODPACK_VERSION", "Modrinth Version", "latest",
     "Modrinth version number/id for the slug, or latest.",
     "required|string|max:60")], r"""
# --- resolve .mrpack ---
if [ -n "${MODPACK_URL:-}" ]; then
  echo "Downloading modpack from MODPACK_URL ..."
  fetch "$MODPACK_URL" -o pack.mrpack
elif [ -n "${MODRINTH_SLUG:-}" ]; then
  echo "Resolving Modrinth project $MODRINTH_SLUG ..."
  VERSIONS=$(fetch "https://api.modrinth.com/v2/project/${MODRINTH_SLUG}/version")
  if [ "${MODPACK_VERSION:-latest}" = "latest" ]; then
    PACK_URL=$(echo "$VERSIONS" | jq -r '[.[].files[] | select(.filename | endswith(".mrpack"))][0].url // empty')
  else
    PACK_URL=$(echo "$VERSIONS" | jq -r --arg v "$MODPACK_VERSION" '[.[] | select(.version_number==$v or .id==$v) | .files[] | select(.filename | endswith(".mrpack"))][0].url // empty')
  fi
  [ -n "$PACK_URL" ] || { echo "No .mrpack file found for slug $MODRINTH_SLUG version ${MODPACK_VERSION:-latest}"; exit 1; }
  fetch "$PACK_URL" -o pack.mrpack
else
  echo "Set MODPACK_URL (direct .mrpack link) or MODRINTH_SLUG in the egg variables."
  exit 1
fi
rm -rf .mrpack-tmp && mkdir -p .mrpack-tmp
unzip -qo pack.mrpack -d .mrpack-tmp
[ -f .mrpack-tmp/modrinth.index.json ] || { echo "Not a valid .mrpack: modrinth.index.json missing"; exit 1; }
INDEX=.mrpack-tmp/modrinth.index.json
MC_VERSION=$(jq -r '.dependencies.minecraft // empty' "$INDEX")
[ -n "$MC_VERSION" ] || { echo "modrinth.index.json has no minecraft dependency"; exit 1; }
echo "Modpack: $(jq -r '.name // "unnamed"' "$INDEX") $(jq -r '.versionId // ""' "$INDEX") for Minecraft $MC_VERSION"

# --- download server-side files (skip env.server=unsupported), sha1 check ---
COUNT=0
while IFS=$'\t' read -r FPATH SHA1 URL; do
  case "$FPATH" in
    /*|*../*|../*|*/..) echo "Skipping unsafe path in pack: $FPATH"; continue ;;
  esac
  mkdir -p "$(dirname "$FPATH")"
  fetch "$URL" -o "$FPATH"
  if [ -n "$SHA1" ] && [ "$SHA1" != "null" ]; then
    echo "$SHA1  $FPATH" | sha1sum -c - >/dev/null || { echo "sha1 mismatch for $FPATH"; exit 1; }
  fi
  COUNT=$((COUNT+1))
done <<EOF_FILES
$(jq -r '.files[] | select((.env.server // "required") != "unsupported") | [.path, (.hashes.sha1 // ""), .downloads[0]] | @tsv' "$INDEX")
EOF_FILES
echo "Downloaded $COUNT server-side pack files."

# --- overrides (server-overrides wins) ---
for D in overrides server-overrides; do
  if [ -d ".mrpack-tmp/$D" ]; then
    cp -rf ".mrpack-tmp/$D/." ./
    echo "Applied $D/"
  fi
done
FABRIC_VER=$(jq -r '.dependencies["fabric-loader"] // empty' "$INDEX")
QUILT_VER=$(jq -r '.dependencies["quilt-loader"] // empty' "$INDEX")
FORGE_VER=$(jq -r '.dependencies.forge // empty' "$INDEX")
NEOFORGE_VER=$(jq -r '.dependencies.neoforge // empty' "$INDEX")
rm -rf .mrpack-tmp pack.mrpack

if [ -n "$FABRIC_VER" ]; then
  INSTALLER_VER=$(fetch "https://meta.fabricmc.net/v2/versions/installer" | jq -r '[.[] | select(.stable==true)][0].version')
  echo "Installing Fabric loader $FABRIC_VER ..."
  fetch "https://meta.fabricmc.net/v2/versions/loader/$MC_VERSION/$FABRIC_VER/$INSTALLER_VER/server/jar" -o "$SERVER_JARFILE"
  START_CMD="$JAR_START"
elif [ -n "$QUILT_VER" ]; then
  echo "Installing Quilt loader $QUILT_VER ..."
  INSTALLER_URL=$(fetch "https://meta.quiltmc.org/v3/versions/installer" | jq -r '.[0].url')
  fetch "$INSTALLER_URL" -o quilt-installer.jar
  java -jar quilt-installer.jar install server "$MC_VERSION" "$QUILT_VER" --install-dir=. --download-server
  rm -f quilt-installer.jar
  [ -f quilt-server-launch.jar ] || { echo "Quilt install failed"; exit 1; }
  cp quilt-server-launch.jar "$SERVER_JARFILE"
  START_CMD="$JAR_START"
elif [ -n "$NEOFORGE_VER" ]; then
  echo "Installing NeoForge $NEOFORGE_VER ..."
  fetch "https://maven.neoforged.net/releases/net/neoforged/neoforge/$NEOFORGE_VER/neoforge-$NEOFORGE_VER-installer.jar" -o neoforge-installer.jar
  java -jar neoforge-installer.jar --installServer
  rm -f neoforge-installer.jar neoforge-installer.jar.log
  ARGS=$(find libraries/net/neoforged/neoforge -name unix_args.txt 2>/dev/null | head -1)
  [ -n "$ARGS" ] || { echo "NeoForge install failed: unix_args.txt missing"; exit 1; }
  cp "$ARGS" unix_args.txt
  START_CMD="$ARGS_START"
elif [ -n "$FORGE_VER" ]; then
  echo "Installing Forge $MC_VERSION-$FORGE_VER ..."
  fetch "https://maven.minecraftforge.net/net/minecraftforge/forge/$MC_VERSION-$FORGE_VER/forge-$MC_VERSION-$FORGE_VER-installer.jar" -o forge-installer.jar
  java -jar forge-installer.jar --installServer
  rm -f forge-installer.jar forge-installer.jar.log
  ARGS=$(find libraries/net/minecraftforge/forge -name unix_args.txt 2>/dev/null | head -1)
  if [ -n "$ARGS" ]; then
    cp "$ARGS" unix_args.txt
    START_CMD="$ARGS_START"
  else
    BUILT=$(ls forge-*.jar 2>/dev/null | grep -v installer | head -1)
    [ -n "$BUILT" ] || { echo "Forge install failed"; exit 1; }
    mv "$BUILT" "$SERVER_JARFILE"
    START_CMD="$JAR_START"
  fi
else
  echo "No loader in pack dependencies, installing Vanilla $MC_VERSION ..."
  MANIFEST=$(fetch "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json")
  VURL=$(echo "$MANIFEST" | jq -r --arg v "$MC_VERSION" '.versions[] | select(.id==$v) | .url')
  [ -n "$VURL" ] || { echo "Minecraft version $MC_VERSION not found"; exit 1; }
  URL=$(fetch "$VURL" | jq -r '.downloads.server.url')
  fetch "$URL" -o "$SERVER_JARFILE"
  START_CMD="$JAR_START"
fi
""")

sw("custom-jar", "Custom Jar", "Any Minecraft Java server jar from your own download URL (DL_PATH). Use for softwares without their own egg.", "25", DEBIAN, [], r"""
[ -n "${DL_PATH:-}" ] || { echo "DL_PATH is empty: set a direct server jar download URL in the egg variables (admin)."; exit 1; }
echo "Downloading custom server jar ..."
fetch "$DL_PATH" -o "$SERVER_JARFILE"
START_CMD="$JAR_START"
""")


def var(name, display, default, desc, rules, viewable=True, editable=True):
    return {
        "name": display, "description": desc, "env_variable": name,
        "default_value": default, "user_viewable": viewable,
        "user_editable": editable, "rules": rules, "field_type": "text",
    }


def common_vars(s):
    vs = [
        var("MC_VERSION", "Minecraft Version", s["mc"],
            "Minecraft version, or latest. Changing it needs a reinstall.",
            "required|string|max:30"),
        var("SERVER_JARFILE", "Server Jar File", s["jarfile"],
            "Server jar file name.", "required|string|max:60"),
    ]
    for name, display, default, desc, rules in s["extra"]:
        vs.append(var(name, display, default, desc, rules))
    vs += [
        var("INTERNAL_PORT", "Internal Minecraft Port", "25575",
            "Port Minecraft itself uses inside the container. Must be different from the panel allocation port (players join on the allocation port, MSH forwards to this port).",
            "required|integer|between:1025,65535"),
        var("TBSES", "Hibernate After Empty (seconds)", "120",
            "Seconds with no players before the server hibernates.",
            "required|integer|between:10,86400"),
        var("KILL_TIME", "Kill After Stop Fails (seconds)", "30",
            "Seconds MSH waits for a clean stop before killing the server process.",
            "required|integer|between:5,600"),
        var("SUSPEND_ALLOW", "Suspend Instead Of Stop", "0",
            "1 = suspend (freeze) the process instead of stopping it. Faster wake, RAM stays used. 0 = full stop, RAM freed.",
            "required|integer|in:0,1"),
        var("SUSPEND_REFRESH", "Suspend Refresh (seconds)", "30",
            "How often a suspended server is briefly refreshed so it does not watchdog-crash.",
            "required|integer|between:5,3600"),
        var("WL_IMPORT", "Import Whitelist", "0",
            "1 = MSH imports whitelist.json so only whitelisted players can wake the server.",
            "required|integer|in:0,1"),
        var("DEBUG_LVL", "MSH Debug Level", "2",
            "MSH log level 0-3.", "required|integer|between:0,3"),
        var("MSH_D_URL", "MSH Download URL", "https://msh.gekware.net/builds/egg/",
            "Base URL for MSH binaries (msh-linux-amd64.bin / msh-linux-arm64.bin).",
            "required|string|max:200", viewable=False, editable=False),
        var("DL_PATH", "Download Path", "",
            "Direct URL to a server jar. Overrides the normal download. Admin only.",
            "nullable|string|max:500", viewable=False, editable=False),
    ]
    return vs


def docker_images(default_java):
    order = [default_java] + [j for j in ["25", "21", "17", "11", "8"] if j != default_java]
    return {f"Java {j}": JAVA_IMAGES[j] for j in order}


CONFIG_FILES = json.dumps({
    "msh-config.json": {
        "parser": "json",
        "find": {
            "Server.FileName": "{{env.SERVER_JARFILE}}",
            "Commands.StartServerParam": "-Xms128M -Xmx{{server.build.memory}}M -Dterminal.jline=false -Dterminal.ansi=true",
            "Commands.StopServerAllowKill": "{{env.KILL_TIME}}",
            "Msh.MshPort": "{{server.build.default.port}}",
            "Msh.MshPortQuery": "{{server.build.default.port}}",
            "Msh.TimeBeforeStoppingEmptyServer": "{{env.TBSES}}",
            "Msh.Debug": "{{env.DEBUG_LVL}}",
        },
    },
    "server.properties": {
        "parser": "properties",
        "find": {
            "server-ip": "0.0.0.0",
            "server-port": "{{env.INTERNAL_PORT}}",
            "query.port": "{{env.INTERNAL_PORT}}",
            "enable-query": "true",
            "max-tick-time": "-1",
        },
    },
}, indent=4)

STARTUP = ("./msh_server.bin -port {{SERVER_PORT}} -d {{DEBUG_LVL}} "
           "-file {{SERVER_JARFILE}} -allowkill {{KILL_TIME}} -timeout {{TBSES}} "
           "-suspendrefresh {{SUSPEND_REFRESH}} "
           "$( [[ ${WL_IMPORT} -eq 1 ]] && echo \" -wlimport\") "
           "$( [[ ${SUSPEND_ALLOW} -eq 1 ]] && echo \" -suspendallow\")")

now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")
for s in SOFTWARES:
    script = COMMON_HEADER + s["snippet"].strip() + "\ndownload_msh\nwrite_configs \"$START_CMD\"\n"
    egg = {
        "_comment": "DO NOT EDIT: FILE GENERATED BY tools/generate_eggs.py - edit that file and regenerate.",
        "meta": {"version": "PTDL_v2", "update_url": None},
        "exported_at": now,
        "name": f"{s['name']} + Hibernation",
        "author": "elemento-ele@users.noreply.github.com",
        "description": (f"{s['desc']} With MSH hibernation: the server only runs while players are online, "
                        "joining wakes it up, empty servers stop and free RAM. "
                        "Players join on the panel allocation port."),
        "features": ["eula"],
        "docker_images": docker_images(s["java"]),
        "file_denylist": [],
        "startup": STARTUP,
        "config": {
            "files": json.dumps({**json.loads(CONFIG_FILES), **s["config_extra"]}, indent=4),
            "startup": json.dumps({"done": "listening for new clients"}),
            "logs": "{}",
            "stop": "^C",
        },
        "scripts": {"installation": {
            "script": script,
            "container": s["container"],
            "entrypoint": "bash",
        }},
        "variables": common_vars(s),
    }
    path = os.path.join(OUT, f"egg-{s['slug']}-hibernation.json")
    with open(path, "w") as f:
        json.dump(egg, f, indent=4)
        f.write("\n")
    print("wrote", os.path.basename(path))

print(len(SOFTWARES), "eggs")
