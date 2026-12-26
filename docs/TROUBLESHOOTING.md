# Troubleshooting

Start with the console log. Most "hibernation is broken" reports are one
of: wrong allocation, wrong Java image, a download blocked at install, or
the server still booting. Short version is in the README; this is the
long version. Import basics: [IMPORT.md](IMPORT.md).

## Server list shows hibernating, join does nothing (Java)

- First boot is slow: software download already happened at install, but
  world creation + plugin/mod loading can take 30-60s or more. Wait, then
  rejoin. MSH tells the first joiner the server is starting; that first
  join does not always land in the world.
- Check the console: you should see MSH start Minecraft and the normal
  Minecraft startup log. If Minecraft crashes during boot (bad plugin,
  wrong Java, mod mismatch), MSH goes back to hibernating and every join
  repeats the crash. Fix the crash first; hibernation is only reporting it.
- Check you are joining the allocation port, not `INTERNAL_PORT`
  (default 25575). `INTERNAL_PORT` is container-internal and is not
  reachable from outside.
- If `WL_IMPORT=1`, only whitelisted players can wake the server. A
  non-whitelisted join will not start it. Turn `WL_IMPORT` off or add the
  player to `whitelist.json`.

## Wake works, but the server stops while playing

- Player count is read by query (Java) / NetherNet status or RakNet pong
  (Bedrock). Anything that makes the server report 0 players while people
  are online will hibernate it after `TBSES` seconds.
- Java: a plugin hiding players (vanish-style) or a broken query setup can
  do this. The egg enables query on `INTERNAL_PORT` in
  `server.properties`; if you edited `server.properties` and turned query
  off or changed `query.port`, MSH cannot count players. Restore
  `enable-query=true` and `query.port` = `INTERNAL_PORT`.
- Test by raising `TBSES` (e.g. 600). If the problem moves later by the
  same amount, it is player counting, not a crash.
- Also check the console for a real crash/shutdown reason before blaming
  hibernation: watchdog kills and out-of-memory kills look similar from
  the player side.

## Port already in use / server will not start

- `INTERNAL_PORT` must differ from the allocation port. If they are equal,
  MSH and Minecraft fight for the same port.
- Plugin ports (Geyser `GEYSER_PORT`, Dynmap, voice chat) must differ from
  both the allocation port and `INTERNAL_PORT`, and each needs its own
  panel allocation.
- Bedrock: the wrapper and the real server use the same allocation port
  in turns (wrapper while sleeping, server while awake). If another
  process on the server files binds that port, wake will fail. Check for
  leftover server processes/configs from a previous egg.

## Wrong Java version error

- `UnsupportedClassVersionError` or "class file version" errors mean the
  docker image Java is too old for `MC_VERSION`. Match them:
  26.x = Java 25, 1.20.5-1.21.x = Java 21, 1.18-1.20.4 = Java 17,
  1.17 = Java 16/17, 1.16 and below = Java 8/11.
- Change the image in the panel, then restart. If install itself failed
  with a Java error, reinstall after changing the image.
- Modpack egg: the pack decides the Minecraft version. Pick the image for
  the pack's version before installing.
- Pufferfish defaults to Java 21 (its line goes up to 1.21) and Legacy
  Fabric to Java 8. Do not "fix" those to the newest Java.

## Bedrock server never wakes

- Allocation must include **TCP and UDP on the same port number**.
  UDP = RakNet/gameplay (older clients), TCP = NetherNet signaling
  (`GET/POST /v1/join`, current 26.60+ clients). UDP-only means current
  clients cannot wake it. See [BEDROCK.md](BEDROCK.md).
- Check `WAKE_ALLOWED_IPS`: empty = anyone. If set, only those IPs can
  wake. Home IPs change; a stale entry looks exactly like "never wakes".
  The wrapper logs ignored join attempts.
- Type `start` in the panel console. If that wakes it and players can
  join while awake, the server is fine and only the wake path (ports or
  allowlist) is broken. If console wake also fails, read the server log.
- Server list answers but join hangs: boot may be slow. The held
  NetherNet join is forwarded when signaling is up; if boot takes too
  long the client gets an error and must rejoin once. That rejoin is
  expected behaviour on slow boots, not a bug.
- Vanilla Bedrock / Endstone need `transport=nethernet` in
  `server.properties` (the egg sets it). If you replaced
  `server.properties`, check that line and that `server-port` /
  `server-portv6` equal the allocation port.

## Geyser Bedrock players cannot join

- `GEYSER_PORT` must be a real second allocation with TCP+UDP on the same
  port, and must match the variable exactly. See [GEYSER.md](GEYSER.md).
- The server must be awake: a Bedrock join alone cannot wake the Geyser
  egg. Java join or console `start` first.
- First join may show a trust-on-first-use prompt (HTTP signaling). That
  is normal.
- If Java players join fine but Bedrock does not, check the Geyser config
  the egg wrote (`plugins/Geyser-Spigot/config.yml`): bedrock port =
  `GEYSER_PORT`, remote = `127.0.0.1:INTERNAL_PORT`, auth-type floodgate.

## Install fails downloading

- Read the failing URL in the install console. Upstreams go down, move,
  or block node/datacenter IPs. Retry once; then check whether that
  software/version/build actually exists (wrong `MC_VERSION` /
  `BUILD_NUMBER` / loader version is common).
- Spigot/CraftBukkit: BuildTools is compiled at install and Spigot's
  Jenkins is known to Cloudflare-block some IPs (403). Build the jar
  elsewhere, host it, set admin `DL_PATH` to the jar URL, reinstall.
- `DL_PATH` (admin only, Java eggs) overrides the normal jar download on
  every Java egg. It must be a direct jar URL. A web page URL, a redirect
  to HTML, or an expired signed link will install garbage and fail at
  start. See [SECURITY.md](SECURITY.md) before using it.
- Modpack egg: check `MODPACK_URL` really serves a `.mrpack`, or that
  `MODRINTH_SLUG` + `MODPACK_VERSION` exist. A sha1 mismatch means the
  file changed or the download was corrupted; reinstall, and if it
  repeats, the pack file itself is the problem. See [MODPACK.md](MODPACK.md).
- No network at install: eggs download software + MSH (Java) at install
  time. A node without outbound internet cannot install these eggs.

## Server hibernates but RAM does not free

- `SUSPEND_ALLOW=1` freezes the process instead of stopping it: faster
  wake, RAM stays used. Set `SUSPEND_ALLOW=0` (default) for a full stop.
- The panel may still show the container's memory limit, not usage.
  Check actual usage; a sleeping MSH/wrapper uses very little
  (Paper panel test: ~25MB while hibernating).

## Hibernation text / MOTD looks wrong

- Java: edit `InfoHibernation` / `InfoStarting` in `msh-config.json`.
  Reinstall refreshes the start command in that file but keeps your
  texts. See [UPDATING.md](UPDATING.md).
- Bedrock: `HIB_MOTD`, `BEDROCK_PROTOCOL`, `BEDROCK_VERSION_NAME` and
  `MAX_PLAYERS` are only the before-first-wake list values. After the
  first wake the wrapper remembers the real server reply and shows that
  (with 0 players + hibernating note) while sleeping.

## Still stuck

Open a bug report with: egg name, panel + Wings version, allocation
setup (TCP/UDP, ports - not your server IP if you do not want to share
it), variable values that differ from defaults, and the install/startup
console log with passwords/tokens removed.
