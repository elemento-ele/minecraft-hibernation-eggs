# Variable reference

Every variable in every egg, checked against the egg JSON files in `eggs/`
(27 eggs). Defaults below are the egg defaults; a panel admin can change
values per server. Changing most variables needs a restart to take effect;
version/download variables (`MC_VERSION`, loader/build versions,
`MODPACK_URL`/`MODRINTH_SLUG`, `DL_PATH`) need a reinstall.

Admin-only variables are not viewable/editable by normal users in the panel.
That is deliberate for `DL_PATH` and `MSH_D_URL`: they control what code is
downloaded and run. See [SECURITY.md](SECURITY.md).

## Shared by Java and Bedrock eggs

| Variable | Default | Who can edit | Used by | Meaning |
|---|---|---|---|---|
| `TBSES` | `120` | user | all 27 eggs | Seconds with no players before the server hibernates. |
| `KILL_TIME` | `30` | user | all 27 eggs | Seconds to wait for a clean stop before killing the server process (MSH on Java eggs, wrapper on Bedrock eggs). |

## Java eggs (MSH)

| Variable | Default | Who can edit | Used by | Meaning |
|---|---|---|---|---|
| `MC_VERSION` | `latest` | user | Arclight, Banner, Canvas, CraftBukkit, Custom Jar, Fabric, Folia, Forge, Leaf, Legacy Fabric, Modrinth Modpack, Mohist, NeoForge, Paper + Geyser Crossplay, Paper, Pufferfish, Purpur, Quilt, Spigot, SpongeVanilla, Vanilla, Youer | Minecraft version, or latest. Changing it needs a reinstall. |
| `SERVER_JARFILE` | `server.jar` (19 eggs), `fabric-server-launch.jar` (Fabric, Legacy Fabric), `quilt-server-launch.jar` (Quilt) | user | Arclight, Banner, Canvas, CraftBukkit, Custom Jar, Fabric, Folia, Forge, Leaf, Legacy Fabric, Modrinth Modpack, Mohist, NeoForge, Paper + Geyser Crossplay, Paper, Pufferfish, Purpur, Quilt, Spigot, SpongeVanilla, Vanilla, Youer | Server jar file name. |
| `INTERNAL_PORT` | `25575` | user | Arclight, Banner, Canvas, CraftBukkit, Custom Jar, Fabric, Folia, Forge, Leaf, Legacy Fabric, Modrinth Modpack, Mohist, NeoForge, Paper + Geyser Crossplay, Paper, Pufferfish, Purpur, Quilt, Spigot, SpongeVanilla, Vanilla, Youer | Port Minecraft itself uses inside the container. Must be different from the panel allocation port (players join on the allocation port, MSH forwards to this port). |
| `SUSPEND_ALLOW` | `0` | user | Arclight, Banner, Canvas, CraftBukkit, Custom Jar, Fabric, Folia, Forge, Leaf, Legacy Fabric, Modrinth Modpack, Mohist, NeoForge, Paper + Geyser Crossplay, Paper, Pufferfish, Purpur, Quilt, Spigot, SpongeVanilla, Vanilla, Youer | 1 = suspend (freeze) the process instead of stopping it. Faster wake, RAM stays used. 0 = full stop, RAM freed. |
| `SUSPEND_REFRESH` | `30` | user | Arclight, Banner, Canvas, CraftBukkit, Custom Jar, Fabric, Folia, Forge, Leaf, Legacy Fabric, Modrinth Modpack, Mohist, NeoForge, Paper + Geyser Crossplay, Paper, Pufferfish, Purpur, Quilt, Spigot, SpongeVanilla, Vanilla, Youer | How often a suspended server is briefly refreshed so it does not watchdog-crash. |
| `WL_IMPORT` | `0` | user | Arclight, Banner, Canvas, CraftBukkit, Custom Jar, Fabric, Folia, Forge, Leaf, Legacy Fabric, Modrinth Modpack, Mohist, NeoForge, Paper + Geyser Crossplay, Paper, Pufferfish, Purpur, Quilt, Spigot, SpongeVanilla, Vanilla, Youer | 1 = MSH imports whitelist.json so only whitelisted players can wake the server. |
| `DEBUG_LVL` | `2` | user | Arclight, Banner, Canvas, CraftBukkit, Custom Jar, Fabric, Folia, Forge, Leaf, Legacy Fabric, Modrinth Modpack, Mohist, NeoForge, Paper + Geyser Crossplay, Paper, Pufferfish, Purpur, Quilt, Spigot, SpongeVanilla, Vanilla, Youer | MSH log level 0-3. |
| `MSH_D_URL` | `https://msh.gekware.net/builds/egg/` | admin only (not shown to users) | Arclight, Banner, Canvas, CraftBukkit, Custom Jar, Fabric, Folia, Forge, Leaf, Legacy Fabric, Modrinth Modpack, Mohist, NeoForge, Paper + Geyser Crossplay, Paper, Pufferfish, Purpur, Quilt, Spigot, SpongeVanilla, Vanilla, Youer | Base URL for MSH binaries (msh-linux-amd64.bin / msh-linux-arm64.bin). |
| `DL_PATH` | `(empty)` | admin only (not shown to users) | Arclight, Banner, Canvas, CraftBukkit, Custom Jar, Fabric, Folia, Forge, Leaf, Legacy Fabric, Modrinth Modpack, Mohist, NeoForge, Paper + Geyser Crossplay, Paper, Pufferfish, Purpur, Quilt, Spigot, SpongeVanilla, Vanilla, Youer | Direct URL to a server jar. Overrides the normal download. Admin only. |

## Software-specific (Java)

| Variable | Default | Who can edit | Used by | Meaning |
|---|---|---|---|---|
| `BUILD_NUMBER` | `latest` | user | Canvas, Folia, Leaf, Paper + Geyser Crossplay, Paper, Purpur | Build number for that software, or latest. |
| `LOADER_VERSION` | `latest` | user | Fabric, Legacy Fabric | Loader version, or latest. |
| `INSTALLER_VERSION` | `latest` | user | Fabric, Legacy Fabric | Installer version, or latest. |
| `FORGE_VERSION` | `latest` | user | Forge | Forge version, or latest / recommended. |
| `NEOFORGE_VERSION` | `latest` | user | NeoForge | NeoForge version like 21.1.200, or latest. |
| `ARCLIGHT_LOADER` | `neoforge` | user | Arclight | Loader: neoforge, forge or fabric. |
| `GEYSER_PORT` | `19132` | user | Paper + Geyser Crossplay | Port Bedrock players join on (TCP signaling + UDP gameplay). Must be a second allocation on this server. |
| `MODPACK_URL` | `(empty)` | user | Modrinth Modpack | Direct download URL of a .mrpack file. Leave empty to use MODRINTH_SLUG. |
| `MODRINTH_SLUG` | `(empty)` | user | Modrinth Modpack | Modrinth modpack slug like fabulously-optimized. Used when MODPACK_URL is empty; newest version file is installed. |
| `MODPACK_VERSION` | `latest` | user | Modrinth Modpack | Modrinth version number/id for the slug, or latest. |

## Bedrock eggs (wrapper)

| Variable | Default | Who can edit | Used by | Meaning |
|---|---|---|---|---|
| `BEDROCK_VERSION` | `latest` | user | Vanilla Bedrock | Bedrock server version like 1.26.71.1, or latest. |
| `LD_LIBRARY_PATH` | `.` | user | Vanilla Bedrock | Needed by bedrock_server binary. |
| `PYTHONPATH` | `.endstone-packages` | user | Endstone | Where Endstone is installed. |
| `HIB_MOTD` | `Bedrock Server` | user | Endstone, Nukkit, PocketMine-MP, PowerNukkitX, Vanilla Bedrock | Server name shown in the list while hibernating (before first wake). |
| `BEDROCK_PROTOCOL` | `2259` | user | Endstone, Nukkit, PocketMine-MP, PowerNukkitX, Vanilla Bedrock | Protocol number shown while hibernating, before first wake. After first wake the real server reply is remembered automatically. |
| `BEDROCK_VERSION_NAME` | `1.26.71` | user | Endstone, Nukkit, PocketMine-MP, PowerNukkitX, Vanilla Bedrock | Version name shown while hibernating, before first wake. |
| `MAX_PLAYERS` | `10` | user | Endstone, Nukkit, PocketMine-MP, PowerNukkitX, Vanilla Bedrock | Max players shown in the server list while hibernating. |
| `HIB_IPV6` | `1` | user | Endstone, Nukkit, PocketMine-MP, PowerNukkitX, Vanilla Bedrock | 1 = wrapper listens on IPv6+IPv4 while hibernating (falls back to IPv4). 0 = IPv4 only. |
| `WAKE_ALLOWED_IPS` | `(empty)` | user | Endstone, Nukkit, PocketMine-MP, PowerNukkitX, Vanilla Bedrock | Comma-separated IPs allowed to wake the server. Empty = anyone. Player-name allowlist cannot be checked before join; the server still enforces its own allowlist. |

## Notes

- `TBSES` is the main hibernation knob: empty seconds before sleeping.
  Minimum 10, maximum 86400 in the egg rules.
- `INTERNAL_PORT` (Java) must differ from the allocation port and from any
  plugin port such as `GEYSER_PORT`. It is container-internal; do not
  allocate it in the panel.
- `WAKE_ALLOWED_IPS` (Bedrock) limits who can wake, by IP. It is not a
  player allowlist: names cannot be checked before join. The server's own
  allowlist still applies after wake.
- `WL_IMPORT=1` (Java) makes MSH import `whitelist.json` so only
  whitelisted players can wake the server.
- Per-egg variable tables: [eggs/](eggs/README.md).
