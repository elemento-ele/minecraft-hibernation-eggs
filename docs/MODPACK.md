# Modrinth Modpack egg guide

Egg: [`eggs/egg-modrinth-modpack-hibernation.json`](../eggs/egg-modrinth-modpack-hibernation.json),
per-egg page: [eggs/modrinth-modpack.md](eggs/modrinth-modpack.md).
Only Modrinth `.mrpack` packs are supported. CurseForge/FTB/Technic packs
are not; use a loader egg and put pack files in by hand.

> Honest status: local install test passed 2026-12-26 (Fabric pack:
> server files, sha1, overrides order, client-only + unsafe paths
> skipped, loader jar). A real pack on a live panel is not tested yet.

## Pick the pack: URL or slug

Set exactly one source:

- `MODPACK_URL`: direct download URL of a `.mrpack` file. Wins if both
  are set. Must serve the file directly (a Modrinth web page URL will
  not work).
- `MODRINTH_SLUG`: Modrinth project slug, e.g. `fabulously-optimized`,
  plus `MODPACK_VERSION` (`latest` default, or a version number/id).
  Install asks the Modrinth API for that project's versions and takes the
  first `.mrpack` file of the newest version, or of the version matching
  `MODPACK_VERSION` by version number or id.

If neither is set, install fails with a clear message. Changing the pack
or version needs a reinstall.

Pick the Java docker image for the **pack's** Minecraft version before
installing. The pack index decides the version at install; `MC_VERSION`
is overwritten from the pack and does not choose it.

## What install actually does

In order, from the egg install script:

1. Download the `.mrpack` (URL, or resolved through the Modrinth API).
2. Unzip to a temp folder and require `modrinth.index.json`; a zip
   without it is rejected as not a valid `.mrpack`.
3. Read the Minecraft version from `dependencies.minecraft` in the index.
   Missing = install fails.
4. Download server-side files from the index `files` list:
   - files with `env.server: unsupported` are skipped (client-only mods,
     resource packs, shaders);
   - unsafe paths are skipped (absolute paths, `../` traversal);
   - each downloaded file is sha1-checked against the index hash when
     present; a mismatch fails the install.
5. Apply `overrides/` then `server-overrides/` over the server folder,
   in that order, so `server-overrides` wins.
6. Install the loader named in index dependencies:
   - `fabric-loader`: Fabric server launch jar for that loader version;
   - `quilt-loader`: Quilt installer, server install, launch jar copied
     to `SERVER_JARFILE`;
   - `neoforge`: NeoForge installer `--installServer`, start from
     `unix_args.txt`;
   - `forge`: Forge installer `--installServer`, start from
     `unix_args.txt` if present, else the built jar;
   - no loader dependency: Vanilla server jar for the pack's Minecraft
     version.
7. Download MSH and write `msh-config.json` / `server.properties` like
   every Java egg (allocation port wakes, `INTERNAL_PORT` inside,
   query on for player counting).

Wake/hibernate after install is normal MSH behaviour; see
[ARCHITECTURE.md](ARCHITECTURE.md).

## Reinstall behaviour (important)

- Reinstall re-downloads pack files and re-applies overrides. Local
  edits to pack files (mods, configs shipped in overrides) can be
  overwritten. World data is not part of the pack and is kept.
- Switching pack, slug version, or `MODPACK_URL` + reinstall is how you
  update/switch. Back up the server first: a new pack version can need a
  different Java image, and world/mod changes are not reversible by the
  egg.
- Files from an old pack that the new pack does not contain are not
  cleaned up by the egg. Switching to a very different pack on the same
  server can leave stray mods/configs; a fresh server is cleaner.

## Limits

- The pack must mark client-only files correctly (`env.server`). A pack
  that ships client mods as required will install them on the server and
  may crash boot; that is a pack bug, fixable only by removing those
  files after install (they return on reinstall).
- Only the first download URL per file in the index is used.
- No CurseForge/FTB support, no pack search UI, no auto-update: updates
  are a manual variable change + reinstall.
- Trust: overrides and server files are pack-controlled content. Only
  install packs you trust. See [SECURITY.md](SECURITY.md).

## Troubleshooting

- "Set MODPACK_URL or MODRINTH_SLUG": neither variable is set.
- "No .mrpack file found for slug ... version ...": slug/version wrong,
  or that version has no `.mrpack` file.
- sha1 mismatch: corrupted download or pack file changed upstream.
  Reinstall once; if it repeats, the pack is broken.
- Boot crash right after install: wrong Java image for the pack version,
  or client-only mods installed as required. Check the console log first.
  More: [TROUBLESHOOTING.md](TROUBLESHOOTING.md).
