# Minecraft Hibernation Eggs for Pterodactyl

[![Validate eggs](https://github.com/elemento-ele/minecraft-hibernation-eggs/actions/workflows/validate-eggs.yml/badge.svg)](https://github.com/elemento-ele/minecraft-hibernation-eggs/actions/workflows/validate-eggs.yml)

Pterodactyl eggs that run a Minecraft Java server **only while players are online**.
Joining the server wakes it up. When it stays empty, it stops and frees the RAM.
The server list still answers while it sleeps, showing it is hibernating.

Built on [MSH - Minecraft Server Hibernation](https://github.com/gekware/minecraft-server-hibernation)
by gekigek99, expanding the original
[gekware hibernation egg](https://github.com/gekware/minecraft-server-hibernation-pterodactyl-egg)
(which had Paper, Fabric and Forge) to every Java software that can work this way.

## Eggs (27: 22 Java + 5 Bedrock)

| Egg | Software | Notes |
|---|---|---|
| `egg-vanilla-hibernation.json` | Vanilla | Official Mojang jar |
| `egg-paper-hibernation.json` | Paper | |
| `egg-purpur-hibernation.json` | Purpur | |
| `egg-folia-hibernation.json` | Folia | Region-threaded, plugins must support Folia |
| `egg-leaf-hibernation.json` | Leaf | Paper fork |
| `egg-canvas-hibernation.json` | Canvas | Folia fork |
| `egg-pufferfish-hibernation.json` | Pufferfish | Up to 1.21, `MC_VERSION` like `1.21` |
| `egg-spigot-hibernation.json` | Spigot | Built with BuildTools at install, slow |
| `egg-craftbukkit-hibernation.json` | CraftBukkit | Built with BuildTools at install, slow |
| `egg-fabric-hibernation.json` | Fabric | |
| `egg-quilt-hibernation.json` | Quilt | |
| `egg-legacy-fabric-hibernation.json` | Legacy Fabric | Minecraft 1.13.2 and below |
| `egg-forge-hibernation.json` | Forge | Installer based, `unix_args.txt` start |
| `egg-neoforge-hibernation.json` | NeoForge | Installer based, `unix_args.txt` start |
| `egg-arclight-hibernation.json` | Arclight | Hybrid mods + plugins, loader selectable |
| `egg-mohist-hibernation.json` | Mohist | Hybrid Forge + plugins |
| `egg-youer-hibernation.json` | Youer | Hybrid NeoForge + plugins |
| `egg-banner-hibernation.json` | Banner | Hybrid Fabric + plugins |
| `egg-sponge-vanilla-hibernation.json` | SpongeVanilla | |
| `egg-custom-jar-hibernation.json` | Custom Jar | Any Java server jar from your own URL (`DL_PATH`, admin) |
| `egg-modrinth-modpack-hibernation.json` | Modrinth Modpack | `.mrpack` from `MODPACK_URL` or `MODRINTH_SLUG`: loader auto-installed (Fabric/Quilt/Forge/NeoForge/Vanilla), server-side files only, overrides applied |
| `egg-paper-geyser-hibernation.json` | Paper + Geyser Crossplay | Java + Bedrock players; Bedrock needs a second allocation (`GEYSER_PORT`, TCP+UDP, NetherNet transport on) and can only join while awake, Java join wakes |

### Bedrock eggs

MSH cannot do Bedrock, so Bedrock eggs use our own wrapper:
[`bedrock/bedrock_hibernation.py`](bedrock/bedrock_hibernation.py), embedded into
each egg install script. While sleeping it answers both transports on the
allocation port: RakNet server-list pings (UDP, older clients) and the
NetherNet signaling probe `GET /v1/join` (TCP, current 26.60+ clients),
showing "Hibernating - join to wake" without waking. A real join attempt
(RakNet Open Connection Request, or NetherNet `POST /v1/join/<id>` with the
WebRTC SDP offer) starts the server and hands it the same port. The
NetherNet POST is held during boot and forwarded to the real server's
signaling endpoint, so the join can finish without a manual rejoin if the
client waits; slow boots may still need one rejoin. Player count is read
from the server's own NetherNet status, with RakNet pong as fallback, and
after `TBSES` empty seconds it stops the server cleanly and sleeps again.
Needs **TCP and UDP on the same allocation port**. Vanilla Bedrock /
Endstone eggs set `transport=nethernet` in `server.properties`.

> **NetherNet status (2026-12-26):** wake support is implemented and
> unit/integration tested with a fake signaling server (sleeping
> `GET /v1/join`, POST wake + forward, empty hibernate, console wake,
> wake IP allowlist). A join from a **real current Bedrock client is not
> verified yet** - no Bedrock client was available for testing. Typing
> `start` in the panel console always wakes manually.

| Egg | Software | Notes |
|---|---|---|
| `egg-vanilla-bedrock-hibernation.json` | Vanilla Bedrock | Official BDS, x86_64 |
| `egg-pocketmine-hibernation.json` | PocketMine-MP | PHP binary included, x86_64. **Upstream archived 2026-07-09, final release for Bedrock 1.26.30 - current clients may not join** |
| `egg-nukkit-hibernation.json` | Nukkit | Java runtime downloaded at install |
| `egg-powernukkitx-hibernation.json` | PowerNukkitX | Java runtime downloaded at install |
| `egg-endstone-hibernation.json` | Endstone | BDS + Python/C++ plugins, x86_64 |

Not included, on purpose:
- **Proxies** (Velocity, BungeeCord, Waterfall): a proxy must stay online to route players;
  hibernating it breaks the network. Hibernate the backend servers instead.
- **Limbo servers**: they are already near-zero resource.
- **Other modpack installers** (CurseForge, FTB, Technic): Modrinth packs have
  their own egg above. For the rest, use the Forge / NeoForge / Fabric egg and
  put the modpack files in, or the Custom Jar egg.
- **Discontinued softwares** with no live download (Glowstone, Magma, Crucible):
  use Custom Jar with your own jar URL if you still have one.
- **SpongeForge / Krypton and similar mods**: use the Forge / NeoForge / Fabric egg
  and add the mod to `mods/`.

## How it works

- MSH (`msh_server.bin`) listens on the **panel allocation port** - that is the port players join.
- Minecraft itself runs on `INTERNAL_PORT` (default `25575`, inside the container only).
  It must be different from the allocation port.
- A join attempt starts Minecraft; the player is told to wait / reconnect.
- After `TBSES` seconds with no players (default 120), MSH stops Minecraft cleanly
  (`stop` command, kill after `KILL_TIME` seconds if it hangs).
- `SUSPEND_ALLOW=1` freezes the process instead of stopping it: faster wake, but RAM stays used.
  Default is `0` = full stop, RAM freed. That is the point of hibernation.
- Reinstalling updates the server software and MSH. World and configs are kept.
  `msh-config.json` start command is refreshed, your hibernation texts are kept.
- If the primary MSH download host is unreachable at install, Java eggs fall
  back to the official MSH GitHub release asset for your CPU arch. This only
  happens with the default `MSH_D_URL`; an admin-set mirror stays authoritative.

## Install

Full step-by-step guide with allocations and troubleshooting: [docs/IMPORT.md](docs/IMPORT.md)

1. Panel -> Admin -> Nests -> Import Egg -> pick a file from `eggs/`, nest: Minecraft.
2. Create the server. Pick the Java image matching your Minecraft version
   (26.x = Java 25, 1.20.5-1.21.x = Java 21, 1.18-1.20.4 = Java 17, 1.17 = Java 16/17,
   1.16 and below = Java 8/11). First image in the list is the default.
3. Set `MC_VERSION` (`latest` or a version like `1.21.11`), accept the EULA, start.
4. First start takes longer (software download + world creation). After that,
   stop/start from the panel controls MSH; Minecraft wakes on join.

## Docs

- [Egg guides](docs/eggs/README.md) - one page per egg: ports, variables,
  limits, honest test status
- [Import guide](docs/IMPORT.md) - step-by-step egg import
- [Panel setup](docs/PANEL-SETUP.md) - allocations, TCP/UDP, Java images
- [Variables](docs/VARIABLES.md) - full variable reference for all eggs
- [Bedrock](docs/BEDROCK.md) - RakNet + NetherNet wake, TCP+UDP rule
- [Paper + Geyser](docs/GEYSER.md) - second allocation, Java wakes only
- [Modrinth Modpack](docs/MODPACK.md) - URL vs slug, server files, overrides
- [Updating](docs/UPDATING.md) - reinstall: what is kept, what is overwritten
- [Troubleshooting](docs/TROUBLESHOOTING.md) - wake, ports, Java version, downloads
- [Security](docs/SECURITY.md) - download variables and wake limits
- [Architecture](docs/ARCHITECTURE.md) - MSH Java flow, Bedrock wrapper flow
- [Changelog](CHANGELOG.md) - v1.2.0 and v1.1.0

## Variables

| Variable | Default | Meaning |
|---|---|---|
| `MC_VERSION` | `latest` | Minecraft version. Change + reinstall to switch |
| `SERVER_JARFILE` | `server.jar` | Server jar name |
| `INTERNAL_PORT` | `25575` | Minecraft port inside container, not the allocation port |
| `TBSES` | `120` | Empty seconds before hibernating |
| `KILL_TIME` | `30` | Seconds before force-kill if clean stop hangs |
| `SUSPEND_ALLOW` | `0` | `1` = freeze instead of stop |
| `SUSPEND_REFRESH` | `30` | Refresh interval for a suspended server |
| `WL_IMPORT` | `0` | `1` = only whitelisted players can wake the server |
| `DEBUG_LVL` | `2` | MSH log level 0-3 |
| `DL_PATH` | empty | Admin only: direct jar URL, overrides normal download |
| `MSH_D_URL` | gekware builds | Admin only: MSH binary base URL |

Software-specific variables (`BUILD_NUMBER`, `FORGE_VERSION`, `NEOFORGE_VERSION`,
`LOADER_VERSION`, `ARCLIGHT_LOADER`) are in each egg. Bedrock eggs also have
`HIB_IPV6` (1 = dual-stack IPv6+IPv4 wake listener, default) and
`WAKE_ALLOWED_IPS` (comma-separated IPs allowed to wake, empty = anyone;
a player-name allowlist cannot be checked before join, the server still
enforces its own allowlist). Modrinth Modpack egg: `MODPACK_URL` or
`MODRINTH_SLUG` + `MODPACK_VERSION`.

## Notes / known limits

- Spigot and CraftBukkit have no prebuilt jar (legal), so install compiles them with
  BuildTools. That takes minutes and Spigot's Jenkins sometimes blocks datacenter IPs
  with Cloudflare; if install fails there, build the jar elsewhere and use `DL_PATH`.
- Forge/NeoForge old versions (pre-1.17) start from a jar, new versions from
  `unix_args.txt`; the install script detects and sets the right start command.
- Hibernation text is edited in `msh-config.json` (`InfoHibernation`, `InfoStarting`).
- One allocation is enough. Plugins that need their own port (Geyser, Dynmap, voice chat)
  still need extra allocations, and their port must not equal `INTERNAL_PORT`.
- Query is enabled on the internal port so MSH can count players.

## Test status

Honest status, updated as tests run. "Download checked" means the official download
URL/API answered live; it is not a full panel install test.

| Check | Status |
|---|---|
| All 27 eggs: JSON valid, variables, install script syntax (CI) | ✅ every push |
| Java download URLs/APIs (Vanilla, Paper, Folia, Leaf, Purpur, Canvas, Pufferfish, Fabric, Legacy Fabric, Quilt, Forge, NeoForge, Arclight, Mohist, Youer, Banner, SpongeVanilla) | ✅ checked 2026-12-25 |
| Spigot/CraftBukkit BuildTools download | ⚠️ Cloudflare-blocked from some IPs, `DL_PATH` fallback |
| Paper egg install + MSH wake-on-join start (local) | ✅ 2026-12-25 |
| Bedrock downloads (BDS, PocketMine + PHP, Nukkit, PowerNukkitX) | ✅ checked 2026-12-25 |
| Version/protocol defaults (Java 26.4.1 = protocol 779, Bedrock 1.26.71 = protocol 2259) | ✅ checked 2026-12-26 |
| Bedrock NetherNet wake (sleeping `GET /v1/join`, POST wake + forward to server signaling) | ✅ implemented + integration tested vs fake signaling server 2026-12-26 |
| Bedrock auto-wake from a real current (26.60+) client | ⚠️ not verified, no Bedrock client available; console `start` wakes manually |
| Modrinth Modpack egg install (fabric pack: server files, sha1, overrides, client-only + unsafe paths skipped) | ✅ local install test 2026-12-26, real pack on panel not tested |
| All 28 download endpoints used by eggs (`tools/check_download_links.py`) | ⚠️ checked 2026-12-27: 25 answered, BuildTools 403 warning (known Cloudflare block), Arclight + PocketMine GitHub API checks hit the unauthenticated rate limit (403, not dead links). Checker now sends `GITHUB_TOKEN`/`GH_TOKEN` to api.github.com only when set. Weekly scheduled check is live (`.github/workflows/check-download-links.yml`, added 2026-12-26) |
| Java/Bedrock/Geyser panel test servers | ⚠️ not run 2026-12-26: no panel login in this session and VM100 SSH route reset; live servers left untouched, local tests above instead |
| Bedrock wrapper tests (`tools/test_bedrock_wrapper.py`: ping/pong, NetherNet GET/POST, allowlist, hibernate cycle) | ✅ 2026-12-26 and run in CI on every push (added 2026-12-26); RakNet UDP send skipped in the local test VM (UDP blocked there) |
| Paper egg panel install + start + hibernating (MSH listening, ~25MB RAM) | ✅ 2026-12-25 |
| Full join + wake + hibernate cycle, every egg | ⏳ testing in progress |

## Troubleshooting

- **Server list shows hibernating, join does nothing:** first boot is slow. Wait 30-60s
  and rejoin. Check console for the Minecraft start log.
- **Wake works, server stops while playing:** player count is read by query (Java) /
  pong (Bedrock). A plugin hiding players can make the server look empty. Raise `TBSES`
  to test.
- **Port already in use:** `INTERNAL_PORT` must differ from the allocation port, and
  plugin ports (Geyser etc.) must differ from both.
- **Wrong Java version error:** pick the docker image matching `MC_VERSION`
  (see Install step 2), then restart.
- **Bedrock server never wakes:** allocation must include **TCP and UDP on
  the same port** (TCP = NetherNet signaling for current clients, UDP =
  RakNet/gameplay). Check `WAKE_ALLOWED_IPS` too. Type `start` in the panel
  console to wake manually and separate wake problems from server problems.
- **Install fails downloading:** check the console URL, the upstream may be down or
  blocking the node IP. `DL_PATH` (admin) overrides the jar download on Java eggs.

## Regenerating eggs

Eggs are generated, do not edit the JSON by hand:

```bash
python3 tools/generate_eggs.py
python3 tools/generate_bedrock_eggs.py
```

## Credit

- MSH and the original hibernation egg: [gekware](https://github.com/gekware) (MIT).
- Server softwares belong to their own projects; these eggs only download them
  from their official sources at install time.
