# Updating and reinstalling

How updates work for these eggs, what reinstall keeps, and what it
overwrites. Read before switching Minecraft version, software, or pack.

## The short version

- There is no in-place auto-update. Updating = change variables (or import
  a newer egg) + **reinstall** in the panel.
- Reinstall re-downloads the server software and MSH (Java eggs) or the
  wrapper + software (Bedrock eggs).
- World and configs are kept on reinstall. Pack files and managed config
  keys can be overwritten (details below).
- Back up before a version/software/pack switch. The egg cannot undo a
  world upgrade.

## Java eggs (MSH)

Reinstall does:

- Download the software again for the current `MC_VERSION` / build /
  loader variables (or `DL_PATH` if an admin set it).
- Download MSH again from `MSH_D_URL`.
- Refresh `msh-config.json`: server folder/file name, start command,
  stop command are updated. Your hibernation texts
  (`InfoHibernation`, `InfoStarting`) and other existing settings in a
  valid `msh-config.json` are kept. If the file is missing or invalid
  JSON, a fresh default config is written.
- `server.properties` is only created if missing; an existing one is
  kept. Note the panel config-file rules still apply the egg's managed
  keys (server port = `INTERNAL_PORT`, query on, etc.) at start.
- World, plugins/mods folders, and other files are not deleted by
  reinstall. Old software jars are replaced (`SERVER_JARFILE`).

Switching Minecraft version: set `MC_VERSION`, check the Java docker
image matches the new version (26.x = Java 25, 1.20.5-1.21.x = Java 21,
1.18-1.20.4 = Java 17, 1.17 = Java 16/17, 1.16 and below = Java 8/11),
then reinstall. Downgrading Minecraft on an existing world can corrupt
it; back up first and prefer a fresh world for downgrades.

Switching software (e.g. Paper -> Purpur): import the other egg, switch
the server to it in Admin -> server -> Startup, reinstall. Plugins/mods
from the old software stay in their folders; remove incompatible ones
yourself. Hybrid/loader switches (Arclight loader, Fabric -> Forge) are
the risky ones: test on a copy if players care about the world.

## Bedrock eggs (wrapper)

Reinstall does:

- Rewrite `bedrock_hibernation.py` from the egg (so wrapper updates land
  by importing the new egg + reinstall).
- Download the software again: BDS (Vanilla Bedrock, keeps existing
  `server.properties`/`permissions.json`/`allowlist.json` when present),
  PocketMine phar + PHP, Nukkit/PowerNukkitX jar (+ Java runtime if
  missing), Endstone into `.endstone-packages/`.
- World and configs are kept. Remembered hibernating list replies
  (`.hibernation-pong.txt`, `.hibernation-nethernet.json`) are kept and
  refresh after the next wake.

Bedrock protocol moves with client updates. If current clients cannot
join an awake server, the software is too old: reinstall for the newest
build (or set `BEDROCK_VERSION` on Vanilla Bedrock). Wake behaviour
itself is wrapper code; see [BEDROCK.md](BEDROCK.md).

## Modpack egg

Reinstall re-downloads pack files, re-applies `overrides/` then
`server-overrides/`, and reinstalls the loader. Local edits to pack
files can be overwritten; world is kept. Old-pack files the new pack
does not contain are not cleaned up. Detail: [MODPACK.md](MODPACK.md).

## Updating the egg itself

Importing a newer egg file creates a second egg copy; it does not update
existing servers. To move a server: import new egg, switch server to it
(Admin -> server -> Startup), check variables (new variables get their
defaults), reinstall, start, and test join + wake + hibernate.

Release notes say what changed: [../CHANGELOG.md](../CHANGELOG.md).
Before updating a public server, check the honest test status in the
README - a feature can be implemented and locally tested without being
verified on a live panel or real client yet.
