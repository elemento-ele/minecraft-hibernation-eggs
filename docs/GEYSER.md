# Paper + Geyser crossplay guide

Egg: [`eggs/egg-paper-geyser-hibernation.json`](../eggs/egg-paper-geyser-hibernation.json),
per-egg page: [eggs/paper-geyser.md](eggs/paper-geyser.md).

Paper server with Geyser + Floodgate plugins, so Java and Bedrock players
play on one world. Hibernation is MSH on the Java side.

> Honest status: Geyser/Floodgate download endpoints checked live
> 2026-12-26. A real Bedrock join through Geyser on a live panel is not
> verified yet.

## Ports: two allocations

| Port | Who uses it | Protocol |
|---|---|---|
| Main allocation | Java players, MSH wake | TCP |
| `GEYSER_PORT` (default 19132) | Bedrock players via Geyser | **TCP + UDP, same port number** (TCP = NetherNet signaling, UDP = gameplay) |
| `INTERNAL_PORT` (default 25575) | Minecraft itself, container-internal | do not allocate |

`GEYSER_PORT` must be a real second allocation on the server and must
match the variable exactly. It must differ from the main port and from
`INTERNAL_PORT`.

## Wake rule (read this first)

**A Bedrock join alone cannot wake the sleeping server.** MSH listens on
the Java allocation port; while sleeping, nothing is listening on
`GEYSER_PORT` (Geyser is a plugin inside the stopped Paper server).

- Java join on the main port -> wakes. Then Bedrock players join on
  `GEYSER_PORT`.
- Console `start` in the panel -> wakes. Same result.
- Bedrock join while sleeping -> nothing answers. This is a known limit
  of this egg, not a misconfiguration.

If you need Bedrock-join wake, use a Bedrock egg ([BEDROCK.md](BEDROCK.md))
- but that is a Bedrock server, not Java+Bedrock crossplay. There is no
egg here that does both crossplay and Bedrock wake; do not promise users
otherwise.

## What install/config does

- Install downloads Paper (PaperMC Fill API, `MC_VERSION` +
  `BUILD_NUMBER`) and the Geyser-Spigot + Floodgate jars into `plugins/`.
  Reinstall re-downloads all three (latest Geyser/Floodgate builds).
- Egg config writes `plugins/Geyser-Spigot/config.yml`:
  bedrock address `0.0.0.0`, bedrock port `GEYSER_PORT`, remote address
  `127.0.0.1`, remote port `INTERNAL_PORT`, remote auth-type `floodgate`.
- NetherNet transport is enabled through MSH start parameters
  (`-DgeyserTransport=nethernet`, `-DgeyserUdpPort=<GEYSER_PORT>`) in
  `msh-config.json`. If you edit `Commands.StartServerParam` by hand,
  keep those two properties or Bedrock signaling breaks.
- Floodgate auth means Bedrock players join without a Java account and
  get Floodgate identities. Review Floodgate config before opening the
  server publicly; see [SECURITY.md](SECURITY.md).

## First join notes

- First Bedrock join may show a trust-on-first-use prompt for HTTP
  signaling. That is normal for NetherNet.
- Java players use the main port and normal Java version rules. Match
  the Java docker image to `MC_VERSION` (see [IMPORT.md](IMPORT.md)).
- After `TBSES` empty seconds MSH stops Paper (and Geyser with it) and
  frees RAM. Player counting is by Java query on `INTERNAL_PORT`;
  Bedrock players connected through Geyser count as players on Paper, so
  an awake server with only Bedrock players should not hibernate early.
  If it does, see
  [TROUBLESHOOTING.md](TROUBLESHOOTING.md#wake-works-but-the-server-stops-while-playing).

## Troubleshooting

- Bedrock cannot connect at all: check second allocation exists,
  TCP+UDP same number, `GEYSER_PORT` matches it, server is awake.
- Bedrock connects only after Java join: that is the wake rule above,
  working as designed.
- Geyser config reset after reinstall: the egg rewrites the bedrock/remote
  keys above. Keep custom Geyser settings in keys the egg does not manage,
  or re-apply them after reinstall.
