# Security notes

These eggs download and run server software at install time, and let a
join attempt start a stopped server. That is the feature; this page is
about keeping control of it. Variable details: [VARIABLES.md](VARIABLES.md).

## Admin-only download variables: `DL_PATH` and `MSH_D_URL`

- `DL_PATH` (Java eggs) is a direct jar URL that overrides the normal
  software download. `MSH_D_URL` is the base URL the MSH binary is
  downloaded from. Both are admin-only and not shown to normal users in
  the egg (`user_viewable`/`user_editable` false). Keep them that way.
- Whoever controls those URLs controls code that runs on the server at
  reinstall. Only point them at hosts you trust, prefer versioned URLs
  over moving "latest" links, and treat a change to either variable like
  a code change: review it, then reinstall deliberately.
- Custom Jar egg requires `DL_PATH`. That makes the admin who sets it
  responsible for the jar's licence and safety. There is no checksum
  check on `DL_PATH` downloads in the eggs today - another reason to use
  a host and URL you control or fully trust.
- Do not put secrets in these URLs (tokens in query strings end up in
  install logs and panel variable storage). Use a public or
  unguessable-but-not-secret URL, or host the jar yourself.

## Who can wake a server

- Java: by default anyone who can reach the allocation port and attempt
  a join can wake the server. `WL_IMPORT=1` makes MSH import
  `whitelist.json` so only whitelisted players can wake it. The
  Minecraft whitelist still applies to actually joining either way.
- Bedrock: `WAKE_ALLOWED_IPS` (comma-separated) limits wake to those
  IPs; empty = anyone. A player-name allowlist cannot be checked before
  join - the wrapper only sees an IP (RakNet) or an SDP offer
  (NetherNet). The real server still enforces its own allowlist after
  wake. IPs are not identity: NAT, VPNs and dynamic home IPs all weaken
  this. Use it to stop random wake-ups, not as authentication.
- Wake abuse is a resource issue, not a data issue: repeated wake +
  hibernate cycles burn CPU/disk. If a public server gets woken
  constantly, use `WL_IMPORT` / `WAKE_ALLOWED_IPS`, a longer `TBSES`
  will not help (it delays sleep, not wake), and panel-level limits are
  the host's job.

## What install downloads

- Eggs download from the software's official sources at install time
  (Mojang, PaperMC, Fabric, Forge/NeoForge, Modrinth, PocketMine, etc.)
  plus MSH from `MSH_D_URL` and small static tools (jq, busybox) when the
  install image lacks them. `tools/check_download_links.py` lists every
  endpoint; if an upstream is compromised, reinstalling pulls the bad
  build. Pin versions/builds where the egg allows it if that matters to
  you.
- Modpack egg: pack files are sha1-checked against
  `modrinth.index.json`, client-only files are skipped, and unsafe paths
  (`../`, absolute) are skipped. Overrides are copied as-is: a pack can
  ship configs and datapacks, so only install packs you trust. See
  [MODPACK.md](MODPACK.md).
- No secrets belong in eggs, variables, or this repo. Egg JSON contains
  no tokens/passwords; keep it that way in forks and reports. Remove
  passwords/tokens from console logs before posting them in issues.

## Network exposure

- Java: only the allocation port needs to be reachable. `INTERNAL_PORT`
  is container-internal; do not allocate or port-forward it. Query is
  enabled on the internal port so MSH can count players - it is not
  exposed outside the container by the egg.
- Bedrock: TCP+UDP on the allocation port. The TCP side is NetherNet
  HTTP signaling (`GET/POST /v1/join`); while sleeping the wrapper
  answers the probe and only treats a POST join as a wake trigger.
- Geyser: `GEYSER_PORT` TCP+UDP is a second public port. Floodgate auth
  decides who Bedrock players are; review it before opening the server
  publicly. See [GEYSER.md](GEYSER.md).
- Old Minecraft versions (Legacy Fabric, old Forge, etc.) carry old
  security bugs. Whitelist them and do not expose them wider than needed.

## Reporting a security issue

- For a bug in these eggs/wrapper that could let someone run code, bypass
  wake limits, or read files outside the server folder: open a GitHub
  issue with the egg name and a minimal description, but do not post
  working exploit details, tokens, or server IPs in public. Say "security"
  in the title and keep details minimal until the maintainer replies.
- For bugs in upstream software (Paper, Fabric, BDS, MSH itself), report
  to that project; these eggs only download and start them.
- Honest status: no security audit has been done on these eggs or the
  Bedrock wrapper. The wrapper is stdlib-only Python, embedded in the
  Bedrock eggs; read `bedrock/bedrock_hibernation.py` before trusting it
  on a public node.
