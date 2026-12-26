# v1.2.0 release notes (prepared 2026-12-26)

27 eggs: 22 Java + 5 Bedrock.

## New

- **Modrinth Modpack egg** (`egg-modrinth-modpack-hibernation.json`):
  set `MODPACK_URL` (direct `.mrpack` link) or `MODRINTH_SLUG`.
  Install reads `modrinth.index.json`, installs the matching loader
  (Fabric / Quilt / Forge / NeoForge / Vanilla), downloads server-side
  files only (`env.server: unsupported` skipped, sha1 checked, unsafe
  paths skipped), applies `overrides/` then `server-overrides/`.
- **Bedrock NetherNet wake**: wrapper answers `GET /v1/join` (TCP
  signaling probe) while sleeping without waking, wakes on
  `POST /v1/join/<id>`, holds that request during boot and forwards it
  to the real server's signaling endpoint. RakNet wake kept for older
  clients. Player count from NetherNet status, RakNet pong fallback.
  Allocation needs TCP+UDP on the same port. Vanilla Bedrock / Endstone
  set `transport=nethernet`.
- **Paper + Geyser**: NetherNet transport enabled via Geyser system
  properties (`-DgeyserTransport=nethernet`, `-DgeyserUdpPort`).
  `GEYSER_PORT` allocation needs TCP+UDP. Bedrock join still cannot
  wake the server while sleeping.
- **Bedrock wrapper options**: `HIB_IPV6` dual-stack wake listener
  (default on, IPv4 fallback), `WAKE_ALLOWED_IPS` wake IP allowlist.
  Console `start` wake no longer depends on UDP.
- **Import guide**: `docs/IMPORT.md` (allocations, Java images,
  variables, first start, troubleshooting). No screenshots yet.
- **Download-link checker**: `tools/check_download_links.py` plus a
  weekly GitHub Actions workflow file. All 28 endpoints alive at
  release prep; Spigot BuildTools 403 is a known Cloudflare warning.
  The workflow files could not be pushed by the GitHub integration
  (403 Resource not accessible), so scheduled CI is not live until
  they are committed through the GitHub website or a token with
  workflow permission.
- **Stronger validator**: duplicate names, filename pattern, variable
  defaults vs rules, config path safety, placeholders, per-family
  required variables. Wrapper tests are ready to run in CI once the
  workflow update can be pushed (same 403 blocker as above).

## Tested

- Wrapper integration test vs fake NetherNet signaling server:
  sleeping GET, POST wake + forward, empty hibernate, console wake,
  wake allowlist. RakNet UDP send skipped in the test VM (UDP blocked).
- Modpack egg local install test (Fabric pack): server files, sha1,
  overrides order, client-only and unsafe paths skipped, loader jar.
- All 27 eggs validate; generators idempotent except `exported_at`.
- 28 download endpoints checked live 2026-12-26.

## Not verified

- Join from a real current Bedrock client (no client available).
- Real modpack / Geyser Bedrock join on a live panel.
- Panel test servers were not run for this release prep: no panel
  login in the session and the VM100 SSH route reset. Live servers
  were left untouched.

## Upgrade

Import the new egg files, switch servers to them, reinstall.
Worlds and configs are kept on reinstall. Bedrock servers: make sure
the allocation has TCP+UDP on the same port before relying on
NetherNet wake.
