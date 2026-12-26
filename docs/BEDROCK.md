# Bedrock hibernation guide

MSH only speaks the Java (TCP) protocol, so the 5 Bedrock eggs
(Vanilla Bedrock, PocketMine-MP, Nukkit, PowerNukkitX, Endstone) use our
own wrapper: [`bedrock/bedrock_hibernation.py`](../bedrock/bedrock_hibernation.py),
embedded into each egg install script so eggs are self-contained.
Per-egg pages: [eggs/](eggs/README.md). Variables: [VARIABLES.md](VARIABLES.md).

> Honest status: NetherNet wake is implemented and unit/integration
> tested with a fake signaling server (sleeping `GET /v1/join`, POST wake
> + forward, empty hibernate, console wake, wake IP allowlist). A join
> from a real current Bedrock client is **not verified yet** - no Bedrock
> client was available for testing. Typing `start` in the panel console
> always wakes manually.

## The one allocation rule

**TCP and UDP on the same allocation port number.**

- UDP = RakNet: server-list pings and gameplay for older clients.
- TCP = NetherNet HTTP signaling (`GET/POST /v1/join`) for current
  clients (Bedrock 26.60+).

If the allocation is UDP-only, RakNet clients can still wake the server,
but current NetherNet clients cannot - the wrapper never sees their join.
If TCP bind fails while sleeping, the wrapper logs that NetherNet wake is
unavailable and keeps RakNet wake active; it does not crash.

Vanilla Bedrock and Endstone eggs set `transport=nethernet` in
`server.properties`, and `server-port`/`server-portv6` to the allocation
port. PocketMine/Nukkit/PowerNukkitX eggs set `server-port` to the
allocation port.

## While sleeping

The wrapper owns the allocation port and answers just enough to look like
a hibernating server, without starting the real server:

- RakNet unconnected ping (UDP) -> pong showing
  "Hibernating - join to wake", 0 players. Before the first wake it uses
  `HIB_MOTD`, `BEDROCK_PROTOCOL`, `BEDROCK_VERSION_NAME`, `MAX_PLAYERS`;
  after a wake it remembers the real server's pong
  (`.hibernation-pong.txt`) and replays it with 0 players + hibernating
  note.
- NetherNet `GET /v1/join` (TCP) -> server-list JSON, same idea
  (remembered real reply in `.hibernation-nethernet.json` after first
  wake). A GET is only a probe: it never wakes the server.
- Console input other than `start`/`wake` gets a "type 'start' to wake"
  reply. Panel stop stops the wrapper.

`HIB_IPV6=1` (default) binds the sleeping listeners dual-stack
IPv6+IPv4, falling back to IPv4 if IPv6 is unavailable. `HIB_IPV6=0` is
IPv4 only.

## Wake: RakNet (older clients)

A RakNet Open Connection Request is a real join attempt. If the source IP
passes `WAKE_ALLOWED_IPS`, the wrapper stops listening, starts the real
server on the same port, and does not answer the request itself: the
client keeps retrying and its retry lands on the real server. Slow boots
may still need one manual rejoin.

## Wake: NetherNet (current clients)

`POST /v1/join/<networkId>` carries the WebRTC SDP offer - that is the
real join. If the IP passes `WAKE_ALLOWED_IPS` (otherwise HTTP 503
"wake not allowed" and it stays asleep), the wrapper:

1. Holds the POST connection open.
2. Starts the real server on the same port.
3. Polls the server's `GET /v1/join` until signaling answers 200
   (up to 120 seconds, and not past server exit).
4. Forwards the held POST to the real signaling endpoint and relays the
   SDP answer back to the client.

So the join can finish without a manual rejoin if the client waits long
enough. If boot is too slow or signaling never comes up, the client gets
HTTP 503 "server starting, please rejoin" and one rejoin lands on the
now-awake server.

## While awake, and hibernating again

- Console commands typed in the panel are forwarded to the server.
- Player count is polled from the server's own NetherNet status
  (`GET /v1/join`), with RakNet pong as fallback.
- After `TBSES` seconds at 0 players, the wrapper sends `stop`, waits up
  to `KILL_TIME` seconds, kills only if the server hangs, then goes back
  to sleeping on the same port.
- If the server exits on its own (crash or in-game stop), the wrapper
  returns to hibernation instead of exiting, so the next join wakes it
  again. A server that never answers pings within the boot window is
  stopped as a boot timeout - check its log for the real crash.

## Wake limits

`WAKE_ALLOWED_IPS` is a comma-separated IP allowlist for waking (empty =
anyone). It applies to both transports. It is not a player allowlist:
names cannot be checked before join. The server's own allowlist still
applies after wake. See [SECURITY.md](SECURITY.md).

## Troubleshooting

Short list: [TROUBLESHOOTING.md](TROUBLESHOOTING.md#bedrock-server-never-wakes).
First checks: TCP+UDP same port, `WAKE_ALLOWED_IPS` empty or containing
your current IP, console `start` wake to separate wake problems from
server problems.
