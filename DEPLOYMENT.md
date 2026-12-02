# Deploying MultiPaper 1.21.11

You need Java 21, one `MultiPaper-Master-1.21.11.jar`, one `MultiPaper-1.21.11.jar` for every server and, usually, Velocity
(3.4 or newer). Both jars must come from the same build: the protocol between them has no version check.

## 1. Master

1. Put the jar in its own directory. The worlds, player data, `ops.json`, `whitelist.json` and ban lists are stored there.
   To use an existing world, copy its folders into this directory (`world`, `world_nether`, `world_the_end`).
2. Start it with the address the servers can reach it on: `java -jar MultiPaper-Master-1.21.11.jar 10.0.0.1:35353`
3. Do not expose this port to the internet. The Master has no password: anyone who can connect to it can read and change the worlds.
   Use a private network, a VPN or a firewall that only allows your servers.

Console commands: `exit` stops only the Master, `shutdown` stops all servers and then the Master.

Other ways to run it: as a Velocity or BungeeCord plugin (put the jar in `plugins`, set the port in its `config.toml` or
`config.yml`), or with the built-in proxy: `java -jar MultiPaper-Master-1.21.11.jar 10.0.0.1:35353 0.0.0.0:25565`.

## 2. Servers

1. Start each server once, accept the EULA in `eula.txt` and stop it.
2. `multipaper.yml`: set `master-connection.my-name` (unique, the same name as in Velocity) and `master-connection.master-address`.
   All servers must use the same Master address. Every option is explained in `MULTIPAPER_YAML.md`.
3. Servers also connect to each other, on their normal Minecraft ports. If a server listens on all interfaces, or other servers
   reach it on a different address, start it with `-Dserver.address=<address the other servers use>`.
4. Behind Velocity: `online-mode=false` in `server.properties` and `proxies.velocity.enabled`, `online-mode` and `secret` in
   `config/paper-global.yml` (the secret from Velocity's `forwarding.secret`). Firewall the server ports: only Velocity and the
   other servers may connect to them.
5. Use the same plugins, datapacks, `spigot.yml`, `paper-*.yml` and `server.properties` gameplay settings on every server.
   Plugins must support running on several servers, see `DEVELOPING_A_MULTISERVER_PLUGIN.md`.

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

## Updating and backups

- Stop everything (`shutdown` on the Master's console), replace both jars, start the Master, then the servers.
- Back up the Master's directory. The servers' own world folders contain no chunk or player data.

## What happens when something fails

| Failure | Result |
|---|---|
| A server crashes | The other servers take over its chunks within about a second. Its players can join another server. Like on a normal server, what changed since the last autosave of its own players and chunks is lost, except for chunks that another server had loaded. |
| The Master stops or crashes | All servers pause until it is back, then continue with the players still online. The spigot watchdog (`timeout-time`, 60 seconds) still applies: raise it if the Master may take longer to start. |
| The link to the Master drops | The server pauses, reconnects and keeps its chunks. |
| The link between two servers drops | Both keep running. Updates are kept and sent after reconnecting, for at most 60 seconds. After that the servers no longer see each other's players, until one of them restarts. |

## Known limitations

These are the same as in upstream MultiPaper 1.20.1, unless noted otherwise.

- `/tick` (freeze, rate, step) only affects the server it is run on. It did not exist in 1.20.1.
- Arrow piercing is disabled, upstream does this to prevent crashes.
- Revoking an advancement, or setting a statistic to a fixed value with a plugin, is not sent to other servers. Granting an
  advancement is, and statistics are added up every 10 seconds.
- A plugin's `setVelocity` on a mob that another server owns has no effect. Teleporting, damaging and killing it works.
- While two servers have no connection for more than 60 seconds, both keep changing the world. Chunks that both have loaded can then differ
  until they are unloaded.
- A redstone machine that spans chunks of two servers is moved to one server when it runs. This costs a round trip to the Master the first time.
- The Master is a single point of failure and has no authentication.
