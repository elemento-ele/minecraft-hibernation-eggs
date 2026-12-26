# Endstone + Hibernation

Endstone: Bedrock Dedicated Server plus Python/C++ plugins. x86_64.

Egg file: [`eggs/egg-endstone-hibernation.json`](../../eggs/egg-endstone-hibernation.json). General import steps: [../IMPORT.md](../IMPORT.md).

## Install

Install pip-installs Endstone into `.endstone-packages/` (manylinux x86_64 wheel, Python 3.12) in a `python:3.12-slim` install container. Egg sets `transport=nethernet` and both server ports to the allocation port, like Vanilla Bedrock.

## Wake behaviour (Bedrock wrapper)

MSH cannot do Bedrock, so this egg uses `bedrock/bedrock_hibernation.py`, embedded in the install script. While sleeping it answers RakNet pings (UDP) and the NetherNet probe `GET /v1/join` (TCP) on the allocation port without waking. A real join (RakNet Open Connection Request, or NetherNet `POST /v1/join/<id>`) starts the server and hands it the same port; the held NetherNet POST is forwarded to the real server when signaling is up, so the join can finish without a manual rejoin if the client waits. Slow boots may still need one rejoin. After `TBSES` empty seconds (player count from NetherNet status, RakNet pong fallback) it stops cleanly and sleeps again. Typing `start` in the panel console always wakes manually. Detail: [../BEDROCK.md](../BEDROCK.md).

## Ports / allocations

1 allocation with **TCP and UDP on the same port number**. UDP = RakNet/gameplay, TCP = NetherNet signaling for current clients. UDP-only allocations can still wake from older RakNet clients, but current clients need TCP.

## Runtime

Panel image: Python 3.12 (runs the Python wrapper). The server itself is BDS driven by Endstone from `.endstone-packages/`.

## Notes

- Endstone plugins are Python/C++ Endstone plugins; BDS behaviour packs still work as BDS content, PocketMine/Nukkit plugins do not.
- `PYTHONPATH=.endstone-packages` points at the install target - do not clear it.

## Known limits

- x86_64 only (wheel platform is pinned in install). ARM nodes will not work.

## Variables

| Variable | Default | Who can edit | Meaning |
|---|---|---|---|
| `PYTHONPATH` | `.endstone-packages` | user | Where Endstone is installed. |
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

Wrapper wake is integration tested vs a fake signaling server; Endstone on a live panel and a real Bedrock client join are not verified yet.
