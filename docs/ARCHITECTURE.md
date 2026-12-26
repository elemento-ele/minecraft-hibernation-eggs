# Architecture: how hibernation works here

Two different mechanisms, because Java and Bedrock speak different
protocols. Java uses MSH; Bedrock uses our own wrapper. Geyser crossplay
is MSH + plugins and inherits the Java limits.

## Java flow (MSH)

```text
player --TCP--> allocation port [MSH, always running, tiny RAM]
                      |  join attempt
                      v
                starts Minecraft on INTERNAL_PORT (container-internal)
player --TCP--> allocation port [MSH forwards] --> Minecraft INTERNAL_PORT
                      |  query shows 0 players for TBSES seconds
                      v
                MSH sends "stop", kill after KILL_TIME if hung
                Minecraft exits, RAM freed, MSH answers list as hibernating
```

- MSH (`msh_server.bin`, from gekware, downloaded at install from
  `MSH_D_URL`) listens on the panel allocation port. That is the only
  public port.
- Minecraft runs on `INTERNAL_PORT` (default 25575) inside the container.
  Egg config writes `server-port` and `query.port` to `INTERNAL_PORT`
  and enables query, so MSH can count players.
- Server list while sleeping: MSH answers with the hibernation text
  (`InfoHibernation` in `msh-config.json`); while booting,
  `InfoStarting`. A join attempt starts Minecraft; the first joiner
  waits/reconnects.
- Empty detection: query player count. `TBSES` empty seconds -> clean
  `stop` command, force-kill after `KILL_TIME` seconds if it hangs.
- Suspend vs stop: default `SUSPEND_ALLOW=0` = full stop, RAM freed
  (the point of hibernation). `SUSPEND_ALLOW=1` freezes the process
  (faster wake, RAM stays used), refreshed every `SUSPEND_REFRESH`
  seconds so it does not watchdog-crash.
- Wake limit: `WL_IMPORT=1` imports `whitelist.json` so only
  whitelisted players can wake. See [SECURITY.md](SECURITY.md).
- Start command lives in `msh-config.json` (`Commands.StartServer`):
  jar start for most softwares, `java @unix_args.txt` for
  Forge/NeoForge-style installs. Install scripts detect and write the
  right one; reinstall refreshes it and keeps hibernation texts.

## Bedrock flow (wrapper)

```text
sleeping:  player --UDP RakNet ping--> [wrapper] pong "Hibernating"
           client --TCP GET /v1/join--> [wrapper] list JSON, no wake
wake:      RakNet Open Connection Request (UDP)
             or NetherNet POST /v1/join/<id> (TCP, SDP offer)
             -> wrapper starts real server on same allocation port
             -> held POST forwarded to server signaling, SDP relayed
awake:     player <--> real server (wrapper only polls + forwards console)
empty:     NetherNet status / RakNet pong = 0 for TBSES seconds
             -> wrapper sends "stop", kill after KILL_TIME if hung
             -> wrapper owns the port again, sleeping
```

- Wrapper: `bedrock/bedrock_hibernation.py`, stdlib-only Python,
  embedded into each Bedrock egg install script. Panel image is
  Python 3.12; the server software brings its own runtime where needed
  (BDS binary, PocketMine PHP, Nukkit/PowerNukkitX Java 21 in `jre/`,
  Endstone packages).
- One allocation, TCP+UDP same number, owned in turns: wrapper while
  sleeping, real server while awake. No internal port split like Java.
- Player counting while awake: NetherNet `GET /v1/join` status first,
  RakNet pong fallback. Remembered replies
  (`.hibernation-nethernet.json`, `.hibernation-pong.txt`) make the
  sleeping list look like the real server.
- Console: forwarded while awake; `start`/`wake` while sleeping wakes
  manually. Panel stop stops server + wrapper.
- Wake limit: `WAKE_ALLOWED_IPS` by source IP, both transports.
- Detail and honest test status: [BEDROCK.md](BEDROCK.md).

## Geyser crossplay flow

```text
Java player --TCP--> allocation [MSH] --> Paper INTERNAL_PORT
Bedrock player --TCP+UDP--> GEYSER_PORT [Geyser plugin inside Paper]
```

Geyser only exists while Paper is awake, so Bedrock cannot wake this
egg. Java join or console start wakes; then Bedrock joins. See
[GEYSER.md](GEYSER.md).

## Eggs and generation

```text
tools/generate_eggs.py          -> 22 Java egg JSON (MSH)
tools/generate_bedrock_eggs.py  -> 5 Bedrock egg JSON (wrapper embedded)
bedrock/bedrock_hibernation.py  -> embedded verbatim into Bedrock eggs
tools/validate_eggs.py          -> CI check on every push
tools/check_download_links.py   -> weekly upstream endpoint check
tools/test_bedrock_wrapper.py   -> wrapper unit + integration tests in CI
```

Egg JSON is generated, never hand-edited. Each egg is self-contained:
install script downloads software (+ MSH or wrapper) at install time
from official upstream sources. Nothing in an egg phones home to this
repo at runtime.
