# Changelog

Dates are the day the work landed in this repo. Test claims stay honest:
"download checked" is not a full panel install test, and a real Bedrock
client join is not verified yet (see README test status).

## Unreleased

- Generators and validator: `--help`/`-h` now prints usage and exits 0
  without regenerating eggs or running validation, and an unknown flag
  exits 2 instead of being silently ignored (2027-01-02). Before this,
  `generate_eggs.py --help` rewrote every Java egg. Tests added to
  `tools/test_generate_eggs.py` and `tools/test_validate_eggs.py`.
  All 29 download endpoints rechecked the same day: 28 answered,
  BuildTools 403 warning, 0 required failures.
- Link checker: `--help`/`-h` now prints usage and exits 0 without
  running the 29 network checks, and an unknown flag exits 2 instead of
  being silently ignored (2026-12-30). All 29 endpoints rechecked the
  same day: 28 answered, BuildTools 403 warning, 0 required failures.
  Java/Bedrock version and protocol defaults rechecked, still current.
- Java eggs: MSH download falls back to the official GitHub release asset
  when the primary host (`msh.gekware.net`) fails, which blocks some
  networks (seen 2026-12-28). Only with the default `MSH_D_URL`, so an
  admin-set mirror stays authoritative. Link checker now covers the
  fallback release API (29 endpoints) and treats the primary host as a
  warning. Not yet panel-tested; existing servers are unaffected.

## v1.2.0 - 2026-12-26

27 eggs: 22 Java + 5 Bedrock. Full notes: [docs/RELEASE-v1.2.0.md](docs/RELEASE-v1.2.0.md).

### New

- Modrinth Modpack egg: `MODPACK_URL` (direct `.mrpack` link) or
  `MODRINTH_SLUG` + `MODPACK_VERSION`. Install reads `modrinth.index.json`,
  installs the matching loader (Fabric/Quilt/Forge/NeoForge/Vanilla),
  downloads server-side files only (`env.server: unsupported` skipped,
  sha1 checked, unsafe paths skipped), applies `overrides/` then
  `server-overrides/`.
- Bedrock NetherNet wake: wrapper answers `GET /v1/join` (TCP signaling
  probe) while sleeping without waking, wakes on `POST /v1/join/<id>`,
  holds that request during boot and forwards it to the real server's
  signaling endpoint. RakNet wake kept for older clients. Player count
  from NetherNet status, RakNet pong fallback. Allocation needs TCP+UDP
  on the same port. Vanilla Bedrock / Endstone set `transport=nethernet`.
- Paper + Geyser: NetherNet transport enabled via Geyser system properties
  (`-DgeyserTransport=nethernet`, `-DgeyserUdpPort`). `GEYSER_PORT`
  allocation needs TCP+UDP. Bedrock join still cannot wake the server
  while sleeping; Java join wakes.
- Bedrock wrapper options: `HIB_IPV6` dual-stack wake listener (default
  on, IPv4 fallback), `WAKE_ALLOWED_IPS` wake IP allowlist. Console
  `start` wake no longer depends on UDP.
- Import guide: [docs/IMPORT.md](docs/IMPORT.md) (allocations, Java
  images, variables, first start, troubleshooting). No screenshots yet.
- Download-link checker: `tools/check_download_links.py` plus a weekly
  GitHub Actions workflow (live since 2026-12-26). All 28 endpoints alive
  at release prep; Spigot BuildTools 403 is a known Cloudflare warning.
- Stronger validator: duplicate names, filename pattern, variable
  defaults vs rules, config path safety, placeholders, per-family
  required variables. Bedrock wrapper tests run in CI (since 2026-12-26).
- Version/protocol defaults updated: Java 26.4.1 = protocol 779,
  Bedrock 1.26.71 = protocol 2259.

### Tested

- Wrapper integration test vs fake NetherNet signaling server: sleeping
  GET, POST wake + forward, empty hibernate, console wake, wake
  allowlist. RakNet UDP send skipped in the test VM (UDP blocked there).
- Modpack egg local install test (Fabric pack): server files, sha1,
  overrides order, client-only and unsafe paths skipped, loader jar.
- All 27 eggs validate; generators idempotent except `exported_at`.
- 28 download endpoints checked live 2026-12-26.

### Not verified

- Join from a real current Bedrock client (no client available).
- Real modpack / Geyser Bedrock join on a live panel.
- Panel test servers were not run for this release prep: no panel login
  in the session and the VM100 SSH route reset. Live servers were left
  untouched.

## v1.1.0 - 2026-12-25

First public release: hibernation eggs for Java softwares (MSH) and
Bedrock softwares (own wrapper, RakNet wake), expanding the original
gekware hibernation egg (Paper, Fabric, Forge) to every software that can
work this way.

- Java eggs built on MSH: joining wakes the server, empty servers stop
  and free RAM, server list still answers while sleeping.
- Bedrock eggs with the wrapper in `bedrock/bedrock_hibernation.py`,
  embedded into each egg install script.
- Eggs are generated (`tools/generate_eggs.py`,
  `tools/generate_bedrock_eggs.py`), never hand-edited JSON, and checked
  by `tools/validate_eggs.py` in CI on every push.
- Java/Bedrock download URLs and APIs checked live 2026-12-25
  (Spigot/CraftBukkit BuildTools known Cloudflare-blocked from some IPs).
- Paper egg panel install + start + hibernating verified 2026-12-25
  (MSH listening, ~25MB RAM).

### Not verified at v1.1.0

- Full join + wake + hibernate cycle for every egg.
- Real Bedrock client wake (NetherNet wake came in v1.2.0 and is still
  not verified with a real client).
