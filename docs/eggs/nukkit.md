# Nukkit + Hibernation

Nukkit: Bedrock server written in Java (CloudburstMC).

Egg file: [`eggs/egg-nukkit-hibernation.json`](../../eggs/egg-nukkit-hibernation.json). General import steps: [../IMPORT.md](../IMPORT.md).

## Install

Install downloads a Java 21 runtime (Adoptium) into `jre/` if missing, then the newest Nukkit 1.0-SNAPSHOT jar from OpenCollab maven. The panel image itself is Python 3.12 (for the wrapper); Java comes from the install.

## Wake behaviour (Bedrock wrapper)

MSH cannot do Bedrock, so this egg uses `bedrock/bedrock_hibernation.py`, embedded in the install script. While sleeping it answers RakNet pings (UDP) and the NetherNet probe `GET /v1/join` (TCP) on the allocation port without waking. A real join (RakNet Open Connection Request, or NetherNet `POST /v1/join/<id>`) starts the server and hands it the same port; the held NetherNet POST is forwarded to the real server when signaling is up, so the join can finish without a manual rejoin if the client waits. Slow boots may still need one rejoin. After `TBSES` empty seconds (player count from NetherNet status, RakNet pong fallback) it stops cleanly and sleeps again. Typing `start` in the panel console always wakes manually. Detail: [../BEDROCK.md](../BEDROCK.md).

## Ports / allocations

1 allocation with **TCP and UDP on the same port number**. UDP = RakNet/gameplay, TCP = NetherNet signaling for current clients. UDP-only allocations can still wake from older RakNet clients, but current clients need TCP.

## Runtime

Panel image: Python 3.12 (runs the Python wrapper). The server itself runs on a Java 21 runtime downloaded at install into `jre/`.

## Notes

- Nukkit plugins are Java jars for Nukkit's API - not Bukkit plugins, not PocketMine plugins.
- Snapshot builds move: reinstall can change the exact Nukkit build. There is no version pin variable.

## Known limits

- If the snapshot metadata has no jar build, install fails clearly instead of downloading a wrong file.

## Variables

| Variable | Default | Who can edit | Meaning |
|---|---|---|---|
| `TBSES` | `120` | user | Seconds with no players before the server hibernates. |
| `KILL_TIME` | `30` | user | Seconds to wait for a clean stop before killing the server. |
| `HIB_MOTD` | `Bedrock Server` | user | Server name shown in the list while hibernating (before first wake). |
| `BEDROCK_PROTOCOL` | `2259` | user | Protocol number shown while hibernating, before first wake. After first wake the real server reply is remembered automatically. |
| `BEDROCK_VERSION_NAME` | `1.26.71` | user | Version name shown while hibernating, before first wake. |
| `MAX_PLAYERS` | `10` | user | Max players shown in the server list while hibernating. |
| `HIB_IPV6` | `1` | user | 1 = wrapper listens on IPv6+IPv4 while hibernating (falls back to IPv4). 0 = IPv4 only. |
| `WAKE_ALLOWED_IPS` | `(empty)` | user | Comma-separated IPs allowed to wake the server. Empty = anyone. Player-name allowlist cannot be checked before join; the server still enforces its own allowlist. |

Full reference for every egg: [../VARIABLES.md](../VARIABLES.md).

## Test status (honest)

Nukkit metadata + Adoptium JRE endpoints checked live 2026-12-26. A join from a real current Bedrock client is not verified yet.
