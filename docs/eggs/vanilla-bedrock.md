# Vanilla Bedrock + Hibernation

Vanilla Bedrock: official Bedrock Dedicated Server (BDS), x86_64.

Egg file: [`eggs/egg-vanilla-bedrock-hibernation.json`](../../eggs/egg-vanilla-bedrock-hibernation.json). General import steps: [../IMPORT.md](../IMPORT.md).

## Install

Install downloads BDS from Mojang's links API (`BEDROCK_VERSION=latest`) or a pinned version zip. Reinstall keeps existing `server.properties`, `permissions.json` and `allowlist.json`. Egg sets `transport=nethernet` and both server ports to the allocation port.

## Wake behaviour (Bedrock wrapper)

MSH cannot do Bedrock, so this egg uses `bedrock/bedrock_hibernation.py`, embedded in the install script. While sleeping it answers RakNet pings (UDP) and the NetherNet probe `GET /v1/join` (TCP) on the allocation port without waking. A real join (RakNet Open Connection Request, or NetherNet `POST /v1/join/<id>`) starts the server and hands it the same port; the held NetherNet POST is forwarded to the real server when signaling is up, so the join can finish without a manual rejoin if the client waits. Slow boots may still need one rejoin. After `TBSES` empty seconds (player count from NetherNet status, RakNet pong fallback) it stops cleanly and sleeps again. Typing `start` in the panel console always wakes manually. Detail: [../BEDROCK.md](../BEDROCK.md).

## Ports / allocations

1 allocation with **TCP and UDP on the same port number**. UDP = RakNet/gameplay, TCP = NetherNet signaling for current clients. UDP-only allocations can still wake from older RakNet clients, but current clients need TCP.

## Runtime

Panel image: Python 3.12 (runs the Python wrapper). The server itself is the official BDS binary.

## Notes

- `LD_LIBRARY_PATH=.` is required by the `bedrock_server` binary - do not clear it.
- BDS is x86_64 only. On an ARM node this egg will not run.

## Known limits

- BDS updates can change protocol; the hibernating list values (`BEDROCK_PROTOCOL`, `BEDROCK_VERSION_NAME`) are refreshed from the real server after first wake.

## Variables

| Variable | Default | Who can edit | Meaning |
|---|---|---|---|
| `BEDROCK_VERSION` | `latest` | user | Bedrock server version like 1.26.71.1, or latest. |
| `LD_LIBRARY_PATH` | `.` | user | Needed by bedrock_server binary. |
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

BDS download checked live 2026-12-25. Wrapper wake is integration tested vs a fake signaling server; a join from a real current Bedrock client is not verified yet.
