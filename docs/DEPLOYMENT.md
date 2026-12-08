# Deploying MultiPaper 1.21.11

You need Java 21, one `MultiPaper-Master-1.21.11.jar`, one `MultiPaper-1.21.11.jar` for every server and, usually, Velocity
(3.4 or newer). Both jars must come from the same build: the protocol between them has no version check.

## 1. Master

1. Put the jar in its own directory. The worlds, player data, `ops.json`, `whitelist.json` and ban lists are stored there.
   To use an existing world, copy its folders into this directory (`world`, `world_nether`, `world_the_end`).
2. Start it with the address the servers can reach it on: `java -jar MultiPaper-Master-1.21.11.jar 10.0.0.1:35353`
3. Set a password if the servers are not all on the same machine: put it in a file `master-password.txt` next to the jar, or in the
   environment variable `MULTIPAPER_MASTER_PASSWORD` (as a plugin: `password` in its configuration). Without a password, anyone who can connect to this port can read and
   change the worlds, and the Master warns about it when it starts.
4. Still do not expose the port to the internet. The password keeps strangers out, but the traffic is not encrypted.
   Use a private network, a VPN or a firewall that only allows your servers.
5. Let the Master restart by itself if it ever crashes, with a service or a loop in its start script. The servers wait for it.

Console commands: `exit` stops only the Master, `shutdown` stops all servers and then the Master.

Other ways to run it: as a Velocity or BungeeCord plugin (put the jar in `plugins`, set the port in its `config.toml` or
`config.yml`), or with the built-in proxy: `java -jar MultiPaper-Master-1.21.11.jar 10.0.0.1:35353 0.0.0.0:25565`.

## 2. Servers

1. Start each server once, accept the EULA in `eula.txt` and stop it.
2. `multipaper.yml`: set `master-connection.my-name` (unique, the same name as in Velocity) and `master-connection.master-address`,
   and `master-connection.password` if the Master has one. All servers must use the same Master address. Every option is explained in [MULTIPAPER_YAML.md](../MULTIPAPER_YAML.md).
3. Servers also connect to each other, on their normal Minecraft ports. If a server listens on all interfaces, or other servers
   reach it on a different address, start it with `-Dserver.address=<address the other servers use>`.
4. Behind Velocity: `online-mode=false` in `server.properties` and `proxies.velocity.enabled`, `online-mode` and `secret` in
   `config/paper-global.yml` (the secret from Velocity's `forwarding.secret`). Firewall the server ports: only Velocity and the
   other servers may connect to them.
5. Use the same plugins, datapacks, `spigot.yml`, `paper-*.yml` and `server.properties` gameplay settings on every server.
   Plugins must support running on several servers, see [DEVELOPING_A_MULTISERVER_PLUGIN.md](../DEVELOPING_A_MULTISERVER_PLUGIN.md).

Any option can also be given on the command line, for example
`-Dmultipaper.master-connection.my-name=server1 -Dproperties.server-port=25566 -Dpaper.global.proxies.velocity.enabled=true`.

## 3. Velocity

`velocity.toml`: `online-mode = true`, `player-info-forwarding-mode = "modern"`, the servers under `[servers]` with the same
names as in `multipaper.yml`.

## Servers in different regions (NA/EU)

- Tested with up to 200 ms one way (400 ms round trip) and jitter on every link: Master, server to server and player to proxy.
  Put the Master where most players are, or halfway.
- Set `peer-connection.compression-threshold: 1024` and `consolidation-delay: 2` for links over the internet.
- Give each region its own proxy that prefers its own servers. Players of both regions then meet in the same world, and what they
  see of each other is delayed by the latency between the servers. Fights between regions feel like playing with that ping.
- Traffic between servers and to the Master is not encrypted. Use a VPN such as WireGuard between the regions.

## Simple Voice Chat and resource packs

- **Simple Voice Chat** works across servers. Install the same version of its Bukkit plugin on every server and its Velocity plugin on the proxy,
  with the same `voicechat-server.properties` on all servers (distances, groups and codec have to match). Tested with 2.6.27. MultiPaper doesn't
  need a setting for it.
  - Players hear each other by distance, in groups and when they whisper, no matter which server they are on. The server of the speaker decides who hears it.
  - A player stays in their group when they change the server. An empty group is kept for 30 seconds.
  - Groups that a plugin has made persistent aren't persistent on the other servers.
  - For sound from another server, `SoundPacketEvent` has the source "plugin" and no sender on the server of the listener.
  - Sound that is more than half a second late is dropped.
- **Resource packs**: a pack that the player already has isn't loaded again when they change the server. The pack has to have the same id and hash on both servers.

## Updating and backups

- Stop everything (`shutdown` on the Master's console), replace both jars, start the Master, then the servers.
- Back up the Master's directory. The servers' own world folders contain no chunk or player data.

## What happens when something fails

| Failure | Result |
|---|---|
| A server crashes | The other servers take over its chunks within about a second. Its players can join another server. Like on a normal server, what changed since the last autosave of its own players and chunks is lost, except for chunks that another server had loaded. |
| The Master stops or crashes | All servers pause until it is back, then continue with the players still online. Tested with 80 seconds. Nothing is lost, and the watchdog does not stop the servers in the meantime. |
| The link to the Master drops | The server pauses, reconnects and keeps its chunks. |
| The link between two servers drops | Both keep running. Updates are kept and sent after reconnecting, as long as the Master sees both servers running and fewer than a million updates are waiting. After that, or if the Master is unreachable as well for more than 60 seconds, they continue separately and connect again as soon as they can. Every chunk then continues with the blocks, containers and mobs of the server that owns it. |

## Good to know

- Windows 11 on processors with performance and efficiency cores: Windows can move servers without a visible window to the slow
  cores, new terrain then loads two to three times slower. `testing/Run-Component.ps1` shows how to turn that off for a process.
- A redstone machine that spans chunks of two servers is moved to one server when it runs. This costs a round trip to the Master the
  first time. It is how MultiPaper keeps the machine exact.
- The Master is the one part that cannot be doubled: while it is away, all servers pause. Put it on the most reliable machine.
- A mob that walks into the chunks of another server during an interruption that is too long to be caught up with (see the
  last line of the table) can be lost. Players and their items are not affected by this.
