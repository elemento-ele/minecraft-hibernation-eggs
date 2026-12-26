# PocketMine-MP + Hibernation

PocketMine-MP: Bedrock server written in PHP, with its own plugin ecosystem. x86_64.

> **Warning: PocketMine-MP upstream is archived.** The pmmp/PocketMine-MP
> repository was archived on 2026-07-09 and the PMMP team will not publish
> further updates. The final release is 5.44.3 (2026-07-06), made for
> Bedrock 1.26.30. Current Bedrock clients (1.26.71 in this repo) may not
> be able to join a PocketMine server. Reinstalling this egg keeps fetching
> that same final release. For current clients, use the Vanilla Bedrock,
> PowerNukkitX or Endstone eggs instead.

Egg file: [`eggs/egg-pocketmine-hibernation.json`](../../eggs/egg-pocketmine-hibernation.json). General import steps: [../IMPORT.md](../IMPORT.md).

## Install

Install downloads the latest PocketMine-MP release phar plus the matching PHP binary from PocketMine's PHP-Binaries (version read from the release `build_info.json`). No Java, no BDS.

## Wake behaviour (Bedrock wrapper)

MSH cannot do Bedrock, so this egg uses `bedrock/bedrock_hibernation.py`, embedded in the install script. While sleeping it answers RakNet pings (UDP) and the NetherNet probe `GET /v1/join` (TCP) on the allocation port without waking. A real join (RakNet Open Connection Request, or NetherNet `POST /v1/join/<id>`) starts the server and hands it the same port; the held NetherNet POST is forwarded to the real server when signaling is up, so the join can finish without a manual rejoin if the client waits. Slow boots may still need one rejoin. After `TBSES` empty seconds (player count from NetherNet status, RakNet pong fallback) it stops cleanly and sleeps again. Typing `start` in the panel console always wakes manually. Detail: [../BEDROCK.md](../BEDROCK.md).

## Ports / allocations

1 allocation with **TCP and UDP on the same port number**. UDP = RakNet/gameplay, TCP = NetherNet signaling for current clients. UDP-only allocations can still wake from older RakNet clients, but current clients need TCP.

## Runtime

Panel image: Python 3.12 (runs the Python wrapper). The server itself runs on the PHP binary downloaded at install.

## Notes

- PocketMine plugins are PHP plugins for PocketMine only - BDS packs and Nukkit plugins do not load.
- There is no version variable: reinstall takes the latest PocketMine release and its PHP. Pin by not reinstalling if you need to stay put.

## Known limits

- PocketMine-MP is end-of-support: upstream archived 2026-07-09, final release 5.44.3 for Bedrock 1.26.30, and it will not update again. A client newer than that may not join, and reinstalling only fetches the same final release. Use Vanilla Bedrock, PowerNukkitX or Endstone for current clients.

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

PocketMine + PHP downloads checked live 2026-12-25. A join from a real current Bedrock client is not verified yet.
