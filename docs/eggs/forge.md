# Forge + Hibernation

Minecraft Forge: the long-running mod loader. Mods go in `mods/`.

Egg file: [`eggs/egg-forge-hibernation.json`](../../eggs/egg-forge-hibernation.json). General import steps: [../IMPORT.md](../IMPORT.md).

## Install

Install resolves `MC_VERSION` + `FORGE_VERSION` (`latest`/`recommended` via Forge promotions), downloads the Forge installer and runs `--installServer` (Temurin JDK container). Newer Forge starts from `unix_args.txt`; pre-1.17 style installs produce a jar. The install script detects which and writes the right MSH start command.

## Wake behaviour (MSH)

MSH listens on the panel allocation port - that is the port players join. Minecraft itself runs on `INTERNAL_PORT` (default 25575, container-internal only). A join attempt starts Minecraft; the player waits/reconnects. After `TBSES` seconds with no players (counted by query), MSH stops Minecraft cleanly (`stop`, kill after `KILL_TIME` if it hangs) and RAM is freed. `SUSPEND_ALLOW=1` freezes instead of stopping: faster wake, RAM stays used.

## Ports / allocations

1 allocation, TCP. Do not allocate `INTERNAL_PORT`; it must differ from the allocation port. Plugins needing their own port (Dynmap, voice chat, Geyser) still need extra allocations, also different from `INTERNAL_PORT`.

## Runtime

Java images offered: Java 25, Java 21, Java 17, Java 11, Java 8. First image is the default; match it to `MC_VERSION` (26.x = Java 25, 1.20.5-1.21.x = Java 21, 1.18-1.20.4 = Java 17, 1.17 = Java 16/17, 1.16 and below = Java 8/11).

## Notes

- `SERVER_JARFILE` only matters for old jar-style installs; args-style installs ignore it and use `unix_args.txt`.
- Mods must match Minecraft + Forge version exactly. A wrong-version mod usually stops boot - check the console log.

## Known limits

- If you set admin `DL_PATH`, install skips the Forge installer and starts that jar directly - only do that with a jar that really starts a Forge server.

## Variables

| Variable | Default | Who can edit | Meaning |
|---|---|---|---|
| `MC_VERSION` | `latest` | user | Minecraft version, or latest. Changing it needs a reinstall. |
| `SERVER_JARFILE` | `server.jar` | user | Server jar file name. |
| `FORGE_VERSION` | `latest` | user | Forge version, or latest / recommended. |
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

Download promotions API checked live 2026-12-25. Full panel join + wake + hibernate cycle for this egg is not verified yet.
