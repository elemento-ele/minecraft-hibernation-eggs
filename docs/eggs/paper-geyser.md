# Paper + Geyser Crossplay + Hibernation

Paper + Geyser Crossplay: Java and Bedrock players on one Paper server (Geyser + Floodgate).

Egg file: [`eggs/egg-paper-geyser-hibernation.json`](../../eggs/egg-paper-geyser-hibernation.json). General import steps: [../IMPORT.md](../IMPORT.md).

## Install

Install downloads Paper (Fill API, `MC_VERSION` + `BUILD_NUMBER`) plus Geyser-Spigot and Floodgate jars into `plugins/`. Geyser config is written by the egg: Bedrock on `GEYSER_PORT`, remote Paper on `INTERNAL_PORT`, auth-type floodgate, NetherNet transport on.

## Wake behaviour (MSH, Java side)

MSH listens on the main allocation port (Java). A Java join wakes Minecraft on `INTERNAL_PORT`; after `TBSES` empty seconds MSH stops it cleanly and frees RAM. Bedrock players join through Geyser on `GEYSER_PORT` only while the server is awake - a Bedrock join alone cannot wake it. Detail: [../GEYSER.md](../GEYSER.md).

## Ports / allocations

2 allocations: main Java port (TCP) + `GEYSER_PORT` with **TCP and UDP on the same port number** (NetherNet signaling + gameplay). `GEYSER_PORT` must match the second allocation exactly and must differ from `INTERNAL_PORT` and the main port.

## Runtime

Java images offered: Java 25, Java 21, Java 17, Java 11, Java 8. First image is the default; match it to `MC_VERSION` (26.x = Java 25, 1.20.5-1.21.x = Java 21, 1.18-1.20.4 = Java 17, 1.17 = Java 16/17, 1.16 and below = Java 8/11).

## Notes

- Bedrock players join on `GEYSER_PORT`, Java players on the main allocation. They are different ports on purpose.
- A Bedrock join alone cannot wake the sleeping server - MSH only sees the Java port. A Java join (or console start) wakes it, then Bedrock players can join.

## Known limits

- First Bedrock join may show a trust-on-first-use prompt for HTTP signaling; that is normal for NetherNet.
- Floodgate lets Bedrock players join without a Java account; check Floodgate config if you want different auth.

## Variables

| Variable | Default | Who can edit | Meaning |
|---|---|---|---|
| `MC_VERSION` | `latest` | user | Minecraft version, or latest. Changing it needs a reinstall. |
| `SERVER_JARFILE` | `server.jar` | user | Server jar file name. |
| `BUILD_NUMBER` | `latest` | user | Paper build number, or latest. |
| `GEYSER_PORT` | `19132` | user | Port Bedrock players join on (TCP signaling + UDP gameplay). Must be a second allocation on this server. |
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

Geyser/Floodgate download endpoints checked live 2026-12-26. A real Bedrock join through Geyser on a live panel is not verified yet.
