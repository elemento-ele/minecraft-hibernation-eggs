#!/usr/bin/env python3
"""Check the real download APIs/URLs the eggs use at install time.

Run: python3 tools/check_download_links.py [--json] [--timeout SECONDS]
Exit 1 if a required endpoint is dead. Known IP-blocked endpoints
(Spigot BuildTools behind Cloudflare) are warnings, not failures.
With --json, prints one JSON object (results + summary) instead of
human lines, for CI/scripts; exit code is unchanged.
If GITHUB_TOKEN (or GH_TOKEN) is set, it is sent only to
api.github.com, so the two GitHub API checks do not fail on the
unauthenticated rate limit (seen 2026-12-27) instead of a dead link.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (hibernation-eggs; +https://github.com/elemento-ele/minecraft-hibernation-eggs)"

# (name, url, method, required)
CHECKS = [
    # MSH primary is a warning only: it blocks some networks (2026-12-28)
    # and the Java eggs fall back to the official GitHub release below.
    ("MSH binary", "https://msh.gekware.net/builds/egg/msh-linux-amd64.bin", "GET", False),  # HEAD unsupported there
    ("MSH GitHub release fallback", "https://api.github.com/repos/gekware/minecraft-server-hibernation/releases/latest", "GET", True),
    ("static jq", "https://github.com/jqlang/jq/releases/latest/download/jq-linux-amd64", "HEAD", True),
    ("static busybox", "https://busybox.net/downloads/binaries/1.35.0-x86_64-linux-musl/busybox", "HEAD", False),
    ("Vanilla manifest", "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json", "GET", True),
    ("Paper/Folia API", "https://fill.papermc.io/v3/projects/paper", "GET", True),
    ("Leaf API", "https://dl.leafmc.one/v3/projects/leaf", "GET", True),
    ("Purpur API", "https://api.purpurmc.org/v2/purpur", "GET", True),
    ("Canvas API", "https://canvasmc.io/api/v2/builds?project=canvas", "GET", True),
    ("Pufferfish CI", "https://ci.pufferfish.host/job/Pufferfish-1.21/lastSuccessfulBuild/api/json", "GET", True),
    ("Spigot BuildTools", "https://hub.spigotmc.org/jenkins/job/BuildTools/lastSuccessfulBuild/artifact/target/BuildTools.jar", "HEAD", False),
    ("Fabric meta", "https://meta.fabricmc.net/v2/versions/game", "GET", True),
    ("Legacy Fabric meta", "https://meta.legacyfabric.net/v2/versions/game", "GET", True),
    ("Quilt meta", "https://meta.quiltmc.org/v3/versions/game", "GET", True),
    ("Forge promotions", "https://files.minecraftforge.net/net/minecraftforge/forge/promotions_slim.json", "GET", True),
    ("NeoForge metadata", "https://maven.neoforged.net/releases/net/neoforged/neoforge/maven-metadata.xml", "GET", True),
    ("Arclight releases", "https://api.github.com/repos/IzzelAliz/Arclight/releases?per_page=1", "GET", True),
    ("Mohist API", "https://api.mohistmc.com/project/mohist/versions", "GET", True),
    ("Youer API", "https://api.mohistmc.com/project/youer/versions", "GET", True),
    ("Banner API", "https://api.mohistmc.com/project/banner/versions", "GET", True),
    ("SpongeVanilla API", "https://dl-api.spongepowered.org/v2/groups/org.spongepowered/artifacts/spongevanilla", "GET", True),
    ("Geyser download", "https://download.geysermc.org/v2/projects/geyser/versions/latest/builds/latest/downloads/spigot", "HEAD", True),
    ("Floodgate download", "https://download.geysermc.org/v2/projects/floodgate/versions/latest/builds/latest/downloads/spigot", "HEAD", True),
    ("Modrinth API", "https://api.modrinth.com/v2/project/fabulously-optimized/version", "GET", True),
    ("Bedrock BDS links", "https://net-secondary.web.minecraft-services.net/api/v1.0/download/links", "GET", True),
    ("PocketMine releases", "https://api.github.com/repos/pmmp/PocketMine-MP/releases/latest", "GET", True),
    ("Nukkit metadata", "https://repo.opencollab.dev/maven-snapshots/cn/nukkit/nukkit/1.0-SNAPSHOT/maven-metadata.xml", "GET", True),
    ("PowerNukkitX jar", "https://github.com/PowerNukkitX/PowerNukkitX/releases/latest/download/powernukkitx.jar", "HEAD", True),
    ("Adoptium JRE", "https://api.adoptium.net/v3/binary/latest/21/ga/linux/x64/jre/hotspot/normal/eclipse", "HEAD", True),
]


def headers_for(url, environ=None):
    """Request headers; GitHub token goes to api.github.com only."""
    headers = {"User-Agent": UA, "Range": "bytes=0-2047"}
    environ = os.environ if environ is None else environ
    token = environ.get("GITHUB_TOKEN") or environ.get("GH_TOKEN")
    if token and urllib.parse.urlparse(url).hostname == "api.github.com":
        headers["Authorization"] = f"Bearer {token}"
        headers["Accept"] = "application/vnd.github+json"
    return headers


def check(name, url, method, timeout=25):
    req = urllib.request.Request(url, method=method, headers=headers_for(url))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if method == "GET":
                r.read(2048)
            return r.status, ""
    except urllib.error.HTTPError as e:
        return e.code, str(e)
    except Exception as e:  # DNS, TLS, timeout...
        return None, str(e)


USAGE = "usage: check_download_links.py [--json] [--timeout SECONDS]"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    # Parse strictly before any network check: --help must not run the
    # checks, and a typo'd flag must fail instead of silently checking.
    if "-h" in argv or "--help" in argv:
        print(USAGE)
        print("Check the download APIs/URLs the eggs use at install time.")
        print("Exit 1 if a required endpoint is dead; known IP-blocked")
        print("endpoints (Spigot BuildTools) are warnings, not failures.")
        return
    as_json = False
    timeout = 25
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--json":
            as_json = True
        elif arg == "--timeout":
            try:
                timeout = float(argv[i + 1])
                if timeout <= 0:
                    raise ValueError
            except (IndexError, ValueError):
                print(USAGE)
                sys.exit(2)
            i += 1
        else:
            print(USAGE)
            sys.exit(2)
        i += 1
    failures = []
    results = []
    for name, url, method, required in CHECKS:
        status, err = check(name, url, method, timeout=timeout)
        ok = status is not None and 200 <= status < 400
        results.append({"name": name, "url": url, "method": method,
                        "required": required, "status": status,
                        "error": err, "ok": ok})
        if not as_json:
            label = "OK  " if ok else ("FAIL" if required else "WARN")
            print(f"{label} {name}: {status or err} {url}")
        if not ok and required:
            failures.append(name)
    if as_json:
        print(json.dumps({"checked": len(CHECKS),
                          "required_failures": failures,
                          "results": results}, indent=2))
    else:
        print(f"checked {len(CHECKS)} endpoints, {len(failures)} required failures")
        if failures:
            print("dead required endpoints: " + ", ".join(failures))
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
