# Egg guides

One page per egg (27 eggs): what the software is, how install downloads it,
wake behaviour, ports/allocations, runtime, that egg's variables with
defaults, known limits, and honest test status.

General import steps for every egg: [../IMPORT.md](../IMPORT.md).
All variables in one place: [../VARIABLES.md](../VARIABLES.md).

## Java plugin servers (MSH wake)

- [Vanilla](vanilla.md) - official Mojang jar, no plugins/mods
- [Paper](paper.md) - plugin server, most common choice
- [Purpur](purpur.md) - Paper fork, extra config options
- [Folia](folia.md) - region-threaded Paper fork, plugins must support Folia
- [Leaf](leaf.md) - Paper fork, performance patches
- [Canvas](canvas.md) - Folia fork
- [Pufferfish](pufferfish.md) - Paper fork, up to 1.21 (`MC_VERSION` like `1.21`)
- [Spigot](spigot.md) - compiled with BuildTools at install, slow
- [CraftBukkit](craftbukkit.md) - compiled with BuildTools at install, slow
- [SpongeVanilla](sponge-vanilla.md) - SpongeAPI plugins only

## Java mod loaders (MSH wake)

- [Fabric](fabric.md)
- [Quilt](quilt.md)
- [Legacy Fabric](legacy-fabric.md) - Minecraft 1.13.2 and below, Java 8 default
- [Forge](forge.md) - installer based, `unix_args.txt` start on new versions
- [NeoForge](neoforge.md) - installer based, `unix_args.txt` start

## Hybrid: mods + plugins (MSH wake)

- [Arclight](arclight.md) - loader selectable: neoforge / forge / fabric
- [Mohist](mohist.md) - Forge mods + plugins
- [Youer](youer.md) - NeoForge mods + plugins
- [Banner](banner.md) - Fabric mods + plugins

## Special Java eggs (MSH wake)

- [Custom Jar](custom-jar.md) - any Java server jar from your own URL (`DL_PATH`, admin)
- [Modrinth Modpack](modrinth-modpack.md) - `.mrpack` from `MODPACK_URL` or `MODRINTH_SLUG`; detail in [../MODPACK.md](../MODPACK.md)
- [Paper + Geyser Crossplay](paper-geyser.md) - Java + Bedrock players; Bedrock needs a second allocation and can only join while awake; detail in [../GEYSER.md](../GEYSER.md)

## Bedrock eggs (wrapper wake)

Needs TCP and UDP on the same allocation port. Detail: [../BEDROCK.md](../BEDROCK.md).

- [Vanilla Bedrock](vanilla-bedrock.md) - official BDS, x86_64
- [PocketMine-MP](pocketmine.md) - PHP binary included, x86_64
- [Nukkit](nukkit.md) - Java runtime downloaded at install
- [PowerNukkitX](powernukkitx.md) - Java runtime downloaded at install
- [Endstone](endstone.md) - BDS + Python/C++ plugins, x86_64

## Not included, on purpose

- Proxies (Velocity, BungeeCord, Waterfall): a proxy must stay online to
  route players. Hibernate the backend servers instead.
- Limbo servers: already near-zero resource.
- Other modpack installers (CurseForge, FTB, Technic): use the
  Forge/NeoForge/Fabric egg and put the pack files in, or Custom Jar.
- Discontinued softwares with no live download (Glowstone, Magma, Crucible):
  use Custom Jar with your own jar URL if you still have one.
