# Legacy Fabric + Hibernation

Legacy Fabric: Fabric loader backported to old Minecraft versions, 1.13.2 and below.

Egg file: [`eggs/egg-legacy-fabric-hibernation.json`](../../eggs/egg-legacy-fabric-hibernation.json). General import steps: [../IMPORT.md](../IMPORT.md).

## Install

Install uses Legacy Fabric meta (`meta.legacyfabric.net`) the same way as the Fabric egg: `MC_VERSION`, `LOADER_VERSION`, `INSTALLER_VERSION`. Default Java image is 8, because old Minecraft needs old Java.

## Wake behaviour (MSH)

MSH listens on the panel allocation port - that is the port players join. Minecraft itself runs on `INTERNAL_PORT` (default 25575, container-internal only). A join attempt starts Minecraft; the player waits/reconnects. After `TBSES` seconds with no players (counted by query), MSH stops Minecraft cleanly (`stop`, kill after `KILL_TIME` if it hangs) and RAM is freed. `SUSPEND_ALLOW=1` freezes instead of stopping: faster wake, RAM stays used.

## Ports / allocations

1 allocation, TCP. Do not allocate `INTERNAL_PORT`; it must differ from the allocation port. Plugins needing their own port (Dynmap, voice chat, Geyser) still need extra allocations, also different from `INTERNAL_PORT`.

## Runtime

Java images offered: Java 8, Java 25, Java 21, Java 17, Java 11. First image is the default; match it to `MC_VERSION` (26.x = Java 25, 1.20.5-1.21.x = Java 21, 1.18-1.20.4 = Java 17, 1.17 = Java 16/17, 1.16 and below = Java 8/11).

## Notes

- Set `MC_VERSION` to an old version like `1.12.2` or `1.8.9` - `latest` here means the newest version Legacy Fabric supports, not current Minecraft.
- Old versions have old security bugs. Keep the server whitelisted and do not expose it more than needed.

## Known limits

- Modern Fabric mods will not run; only mods built for that old version + Legacy Fabric.

## Variables

| Variable | Default | Who can edit | Meaning |
|---|---|---|---|
| `MC_VERSION` | `latest` | user | Minecraft version, or latest. Changing it needs a reinstall. |
| `SERVER_JARFILE` | `fabric-server-launch.jar` | user | Server jar file name. |
| `LOADER_VERSION` | `latest` | user | Loader version, or latest. |
| `INSTALLER_VERSION` | `latest` | user | Installer version, or latest. |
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

Download meta API checked live 2026-12-25. Full panel join + wake + hibernate cycle for this egg is not verified yet.
