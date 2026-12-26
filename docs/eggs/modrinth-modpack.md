# Modrinth Modpack + Hibernation

Modrinth Modpack: installs a `.mrpack` modpack as a hibernating Java server.

Egg file: [`eggs/egg-modrinth-modpack-hibernation.json`](../../eggs/egg-modrinth-modpack-hibernation.json). General import steps: [../IMPORT.md](../IMPORT.md).

## Install

Set `MODPACK_URL` (direct `.mrpack` link) or `MODRINTH_SLUG` (+ `MODPACK_VERSION`, default `latest`). Install reads `modrinth.index.json`, downloads server-side files only, checks sha1, applies `overrides/` then `server-overrides/`, and installs the matching loader (Fabric/Quilt/Forge/NeoForge/Vanilla). Full detail: [../MODPACK.md](../MODPACK.md).

## Wake behaviour (MSH)

MSH listens on the panel allocation port - that is the port players join. Minecraft itself runs on `INTERNAL_PORT` (default 25575, container-internal only). A join attempt starts Minecraft; the player waits/reconnects. After `TBSES` seconds with no players (counted by query), MSH stops Minecraft cleanly (`stop`, kill after `KILL_TIME` if it hangs) and RAM is freed. `SUSPEND_ALLOW=1` freezes instead of stopping: faster wake, RAM stays used.

## Ports / allocations

1 allocation, TCP. Do not allocate `INTERNAL_PORT`; it must differ from the allocation port. Plugins needing their own port (Dynmap, voice chat, Geyser) still need extra allocations, also different from `INTERNAL_PORT`.

## Runtime

Java images offered: Java 21, Java 25, Java 17, Java 11, Java 8. First image is the default; match it to `MC_VERSION` (26.x = Java 25, 1.20.5-1.21.x = Java 21, 1.18-1.20.4 = Java 17, 1.17 = Java 16/17, 1.16 and below = Java 8/11).

## Notes

- Pick the Java image for the pack's Minecraft version before installing - the pack decides the version, not `MC_VERSION` (install overwrites it from the pack index).
- Client-only files (`env.server: unsupported`) are skipped, so a client pack can still make a clean server if the pack marks files correctly.

## Known limits

- Reinstall re-downloads pack files and re-applies overrides; local edits to pack files can be overwritten. Back up before switching pack/version.

## Variables

| Variable | Default | Who can edit | Meaning |
|---|---|---|---|
| `MC_VERSION` | `latest` | user | Minecraft version, or latest. Changing it needs a reinstall. |
| `SERVER_JARFILE` | `server.jar` | user | Server jar file name. |
| `MODPACK_URL` | `(empty)` | user | Direct download URL of a .mrpack file. Leave empty to use MODRINTH_SLUG. |
| `MODRINTH_SLUG` | `(empty)` | user | Modrinth modpack slug like fabulously-optimized. Used when MODPACK_URL is empty; newest version file is installed. |
| `MODPACK_VERSION` | `latest` | user | Modrinth version number/id for the slug, or latest. |
| `INTERNAL_PORT` | `25575` | user | Port Minecraft itself uses inside the container. Must be different from the panel allocation port (players join on the allocation port, MSH forwards to this port). |
| `TBSES` | `120` | user | Seconds with no players before the server hibernates. |
| `KILL_TIME` | `30` | user | Seconds MSH waits for a clean stop before killing the server process. |
| `SUSPEND_ALLOW` | `0` | user | 1 = suspend (freeze) the process instead of stopping it. Faster wake, RAM stays used. 0 = full stop, RAM freed. |
| `SUSPEND_REFRESH` | `30` | user | How often a suspended server is briefly refreshed so it does not watchdog-crash. |
| `WL_IMPORT` | `0` | user | 1 = MSH imports whitelist.json so only whitelisted players can wake the server. |
| `DEBUG_LVL` | `2` | user | MSH log level 0-3. |
| `MSH_D_URL` | `https://msh.gekware.net/builds/egg/` | admin only | Base URL for MSH binaries (msh-linux-amd64.bin / msh-linux-arm64.bin). |
| `DL_PATH` | `(empty)` | admin only | Direct URL to a server jar. Overrides the normal download. Admin only. |

Full reference for every egg: [../VARIABLES.md](../VARIABLES.md).

## Test status (honest)

Local install test passed 2026-12-26 (Fabric pack: server files, sha1, overrides order, client-only + unsafe paths skipped). A real pack on a live panel is not tested yet.
