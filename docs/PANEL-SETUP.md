# Panel setup guide (admin)

For the panel admin importing eggs and creating servers. User-facing
step-by-step: [IMPORT.md](IMPORT.md). Per-egg pages: [eggs/](eggs/README.md).

## 1. Get and import eggs

- Take egg JSON files from `eggs/` in this repo (or the release zip).
  One file per software, e.g. `egg-paper-hibernation.json`.
- Panel -> Admin -> Nests -> Minecraft nest (create one if needed) ->
  Import Egg -> choose the file.
- Importing the same egg again creates a second copy. It does not update
  existing servers. Moving a server to a newer egg: switch it in
  Admin -> server -> Startup, then reinstall. See [UPDATING.md](UPDATING.md).
- Eggs are generated; never hand-edit the JSON in the panel to "fix" a
  variable. Fix the generator in this repo and re-import, or the next
  import overwrites your edit silently.

## 2. Allocations (the part people get wrong)

| Egg type | Allocations |
|---|---|
| Java (Paper, Fabric, Forge, Modpack, ...) | 1 allocation, TCP. Players join it; MSH wakes Minecraft on `INTERNAL_PORT` (default 25575, container-internal, do not allocate). |
| Bedrock (Vanilla Bedrock, Endstone, PocketMine, Nukkit, PowerNukkitX) | 1 allocation, **TCP and UDP on the same port number**. UDP = RakNet/gameplay, TCP = NetherNet signaling. |
| Paper + Geyser | 2 allocations: main Java TCP + `GEYSER_PORT` TCP+UDP same number. |

Rules that prevent most support tickets:

- `INTERNAL_PORT` must differ from the allocation port and from every
  plugin port (`GEYSER_PORT`, Dynmap, voice chat). Do not allocate it.
- Bedrock/Geyser TCP+UDP must be the same number, not two different
  ports. If your node/panel setup cannot give TCP+UDP on one number,
  current Bedrock clients cannot wake/join through NetherNet; say so to
  users instead of debugging the egg.
- One hibernating server per allocation port, obviously: while sleeping
  MSH/wrapper owns the port, while awake the server owns it.

## 3. Docker image

Java eggs offer Java 25/21/17/11/8 images; first in the list is the
default for that egg. Match image to `MC_VERSION`:

| Minecraft | Java image |
|---|---|
| 26.x | Java 25 |
| 1.20.5 - 1.21.x | Java 21 |
| 1.18 - 1.20.4 | Java 17 |
| 1.17 | Java 16/17 |
| 1.16 and below | Java 8/11 |

Exceptions by design: Pufferfish defaults Java 21 (up to 1.21), Legacy
Fabric Java 8 (1.13.2 and below), Mohist/Banner/Modpack Java 21.
Modpack: image must match the pack's Minecraft version, chosen before
install. Bedrock eggs use the Python 3.12 image; Nukkit/PowerNukkitX
download their own Java 21 runtime at install, PocketMine its PHP.

Install containers differ per egg (Debian installer, Temurin JDK for
BuildTools/Forge/NeoForge/Quilt/Modpack, python:3.12-slim for Endstone).
Nodes need outbound internet at install: software, MSH, and small static
tools are downloaded then. No outbound = no install.

## 4. Variables an admin should set/check

Full reference: [VARIABLES.md](VARIABLES.md).

- `MC_VERSION`: `latest` or exact version. Change + reinstall to switch.
- EULA: Java eggs carry the panel EULA feature; accept it at creation.
- `TBSES`: empty seconds before hibernating (default 120). Lower saves
  more RAM, higher avoids sleep/wake churn for short breaks.
- Admin-only `DL_PATH` / `MSH_D_URL`: leave default/empty unless you
  deliberately override downloads. They control code that runs at
  reinstall; keep them admin-only. See [SECURITY.md](SECURITY.md).
- Bedrock: `WAKE_ALLOWED_IPS` if only known IPs should wake;
  `HIB_IPV6` default on.
- Geyser: `GEYSER_PORT` must equal the second allocation.
- Modpack: `MODPACK_URL` or `MODRINTH_SLUG` (+ `MODPACK_VERSION`)
  before first install.

## 5. First start checklist

1. Start the server. First start is after install download; console
   should reach the hibernation listener (`listening for new clients`).
   Sleeping with low RAM is correct, not a crash.
2. Join from the real client on the allocation port (Java), or
   TCP+UDP allocation (Bedrock). Expect a wait/reconnect on first wake.
3. Leave it empty for `TBSES` seconds; confirm it stops and the list
   shows hibernating.
4. Only then hand it to users. If step 2/3 fails, use
   [TROUBLESHOOTING.md](TROUBLESHOOTING.md) before changing variables at
   random.

Honest limit: full join + wake + hibernate is not verified for every
egg, and real Bedrock client wake is not verified yet (README test
status). Test the exact egg + version you plan to sell/offer.
