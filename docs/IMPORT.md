# Import guide

Step by step: import a hibernation egg into Pterodactyl and create a server
that only runs while players are online.

> Screenshots are not included yet. This is a text guide only, no fake
> screenshots. Real panel screenshots are still to do.

## 1. Get the egg file

Download the release zip from the GitHub releases page, or take a single
file from the `eggs/` folder in this repo. You need one `.json` file per
software, for example `egg-paper-hibernation.json`.

## 2. Import into the panel

1. Panel -> **Admin** -> **Nests** -> pick your Minecraft nest
   (or create one, e.g. "Minecraft").
2. **Import Egg** -> choose the `.json` file -> import.
3. Repeat for every software you want to offer. Importing an egg again
   creates a second copy, it does not update servers that already exist.
   To update an existing server, reinstall it after importing the new egg
   and switching the server to the new egg (Admin -> server -> Startup),
   or replace the egg files on the server by hand. World and configs are
   kept on reinstall.

## 3. Create the server: allocations

Allocations are the ports players join on. This is the part people get
wrong, so check it before first start.

| Egg type | Allocations needed |
|---|---|
| Java (Paper, Fabric, Forge, Modrinth Modpack, ...) | 1 allocation, TCP. Players join this port, MSH wakes Minecraft on `INTERNAL_PORT` (default 25575, container-internal only, do not allocate it). |
| Bedrock (Vanilla Bedrock, Endstone, PocketMine, Nukkit, PowerNukkitX) | 1 allocation with **both TCP and UDP on the same port number**. UDP = RakNet/gameplay, TCP = NetherNet signaling (`GET/POST /v1/join`). Current Bedrock clients (26.60+) need the TCP side to wake the server. |
| Paper + Geyser Crossplay | 2 allocations: main Java port (TCP) + `GEYSER_PORT` with **TCP and UDP on the same port number** for Bedrock players (NetherNet). `GEYSER_PORT` must match the second allocation exactly. |

If your panel/node only gives UDP for the Bedrock allocation, RakNet
clients can still wake the server, but current NetherNet clients cannot.
Typing `start` in the panel console always wakes it manually.

Also make sure no other allocation or plugin port equals `INTERNAL_PORT`
(Java eggs) - MSH/Minecraft use it inside the container.

## 4. Pick the Java image (Java eggs)

First image in the egg list is the default. Match it to `MC_VERSION`:

| Minecraft | Java image |
|---|---|
| 26.x | Java 25 |
| 1.20.5 - 1.21.x | Java 21 |
| 1.18 - 1.20.4 | Java 17 |
| 1.17 | Java 16/17 |
| 1.16 and below | Java 8/11 |

For the Modrinth Modpack egg, the pack decides the Minecraft version at
install time, so pick the image for the pack's version before installing.
If install logs show `UnsupportedClassVersionError`, the image is too old:
change the image and reinstall.

Bedrock eggs use the Python 3.12 image, nothing to pick.

## 5. Variables to set

- `MC_VERSION`: `latest` or a version like `1.21.11`. Changing it needs a
  reinstall to take effect.
- Accept the EULA when the panel asks (Java eggs).
- `TBSES`: empty seconds before hibernating (default 120).
- Modrinth Modpack egg: set `MODPACK_URL` (direct `.mrpack` link) **or**
  `MODRINTH_SLUG` (e.g. `fabulously-optimized`), then reinstall.
- Bedrock eggs: `WAKE_ALLOWED_IPS` (optional, comma-separated IPs that may
  wake the server, empty = anyone) and `HIB_IPV6` (1 = dual-stack wake
  listener, default).
- `DL_PATH` (admin only, Java eggs): direct jar URL that overrides the
  normal download, for example when an upstream blocks your node IP.

## 6. First start

1. Start the server from the panel. First start downloads the software
   (and MSH on Java eggs), so it takes longer.
2. Console shows the hibernation listener ready
   (`listening for new clients`). The server is now sleeping and using
   very little RAM. That is correct, it is not crashed.
3. Join from Minecraft on the allocation port. Java: you are told the
   server is starting, rejoin after a few seconds. Bedrock NetherNet:
   the join request is held while the server boots and forwarded when
   signaling is up; if boot is slow you may get an error and must rejoin
   once. Bedrock RakNet: rejoin once if boot is slow.
4. Leave the server empty for `TBSES` seconds. It stops cleanly and goes
   back to hibernating. The server list still answers, showing it is
   hibernating.

## Troubleshooting

- **Server list shows hibernating, join does nothing (Java):** wait
  30-60s for first boot and rejoin. Check the console for the Minecraft
  start log and errors.
- **Bedrock never wakes:** allocation must have TCP+UDP on the same port
  (NetherNet) or at least UDP (older RakNet clients). Check
  `WAKE_ALLOWED_IPS` is empty or contains your IP. Wake manually with
  `start` in the console to separate wake problems from server problems.
- **Bedrock joins while awake but not from sleep:** same as above, the
  sleeping wrapper only sees the join if TCP (NetherNet) or UDP (RakNet)
  reaches the allocation port.
- **Geyser Bedrock players cannot join:** `GEYSER_PORT` must be a real
  second allocation with TCP+UDP, and the server must be awake (Java join
  or console `start` first). A Bedrock join alone cannot wake the Geyser
  egg. First join may show a "trust on first use" prompt, that is normal
  for HTTP signaling.
- **Server stops while playing:** player count is read by query (Java) /
  NetherNet status or RakNet pong (Bedrock). A plugin hiding players can
  make it look empty. Raise `TBSES` to test.
- **Port already in use:** `INTERNAL_PORT` must differ from the allocation
  port, and plugin ports (Geyser, Dynmap, voice chat) must differ from both.
- **Install fails downloading:** read the failing URL in the console. The
  upstream may be down or blocking the node IP (Spigot BuildTools is
  known to do this). Java eggs: build/download the jar elsewhere and set
  `DL_PATH` (admin), then reinstall.
- **Wrong Java version:** change the docker image to match `MC_VERSION`
  (table above), then restart/reinstall.
