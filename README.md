
# MultiPaper 1.21.11

![Minecraft](https://img.shields.io/badge/Minecraft-1.21.11-brightgreen)
![Java](https://img.shields.io/badge/Java-21-orange)
![License](https://img.shields.io/badge/License-GPLv3-blue)
![Status](https://img.shields.io/badge/Status-Experimental-yellow)

**MultiPaper has been updated to target Minecraft 1.21.11.**

This repository is a modernized fork of the original [MultiPaper](https://github.com/MultiPaper/MultiPaper) project, aiming to bring its distributed server architecture to Minecraft 1.21.11 while maintaining upstream feature compatibility.

**This port is currently experimental.** Some features may require additional testing before being suitable for production environments.

MultiPaper is a [Purpur](https://github.com/PurpurMC/Purpur) fork that enables server administrators to scale a single Minecraft world across multiple servers.

Multiple MultiPaper servers run the same world and use a MultiPaper-Master to coordinate with each other and store server data.

While the MultiPaper-Master is usually run as a standalone server, it can also run as a BungeeCord or Velocity plugin, allowing players to be distributed across the least busy servers.

## MultiPaper 2.0

- Works like a CDN
  - Each server caches chunks needed by the players it is serving.
  - Servers keep each other's caches synchronized.
  - Servers work together to ensure every chunk gets ticked.
  - Does not require BungeeCord or Velocity, only a load-balancing method to distribute players across servers.

- MultiPaper-Master
  - Stores world files and data.
  - Coordinates all connected servers.
  - Determines which server is responsible for ticking each chunk.
  - Runs as a standalone process.
  - Can also run as a BungeeCord or Velocity plugin.

![MultiPaper diagram](assets/multipaper-diagram.jpg)

## How Chunk Synchronization Works

- When a server reads a chunk, it asks the Master to load the chunk from the region file. If another server owns the chunk, the Master directs the requesting server to retrieve the most up-to-date copy from that server.

- When a server wants to tick an unowned chunk, it sends a request to the Master to take ownership. If ownership is granted, the chunk is ticked on the next tick. If another server already owns it, the requesting server keeps the chunk synchronized with its owner.

- A chunk may be loaded on a server without an owner if it is outside the simulation distance.

- When a server loads a chunk into memory, it subscribes to changes made within that chunk. Block changes are synchronized across all subscribed servers.

## The Use Case

MultiPaper is designed for Minecraft servers that want to scale their player count while maintaining vanilla gameplay mechanics.

Traditional Minecraft servers often have to sacrifice features such as render distance, mob spawning, and redstone performance to support larger player counts.

With MultiPaper, workloads can be distributed across multiple servers instead.

Rather than having one server handle 100 players, you could have 10 servers handling approximately 10 players each while sharing the same world.

This architecture aims to preserve expensive vanilla mechanics such as:

- Large render distances
- Mob farms
- Redstone contraptions
- Entity simulation
- Chunk generation
- Shared world interactions

### Horizontal Scaling

MultiPaper is designed to scale horizontally by distributing workloads across multiple Minecraft server instances.

Additional servers can be introduced as player counts increase.

Actual scalability depends on hardware, network latency, player distribution, and workload.

## Commands

MultiPaper includes several commands primarily intended for debugging and monitoring.

### `/servers`

Lists all servers running in the MultiPaper cluster, including performance indicators such as TPS, tick duration, and player count.

### `/slist`

Lists all online players and the servers they are connected to.

### `/mpdebug`

Toggles a debug visualization showing which chunks are being ticked by your server or another server.

- Aqua: Chunks ticked by your server.
- Red: Chunks ticked by another server.

### `/mpmap`

Displays a map of nearby chunks and their ownership.

- Aqua: Owned by your server.
- Red: Owned by another server.
- White: Loaded but outside simulation range.
- Grey: Not loaded on your server.

## Setting Up MultiPaper

### Requirements

- Minecraft 1.21.11
- Java 21 or newer, subject to build compatibility
- MultiPaper server
- MultiPaper-Master
- A reliable network connection between server instances

### Installation

1. Download the MultiPaper and MultiPaper-Master JAR files from the [releases](https://github.com/vennyhere/MultiPaperPort/releases), or build them from this repository.

2. Place your Minecraft worlds inside the directory used by MultiPaper-Master.

3. Start MultiPaper-Master using one of the following methods:

   **Standalone:**

   ```bash
   java -jar multipaper-master.jar <port> [optionalProxyPort]
   ```

   **BungeeCord:**

   Configure the port in:

   ```
   plugins/MultiPaperProxy/config.yml
   ```

   **Velocity:**

   Configure the port in:

   ```
   plugins/multipaper-velocity/config.toml
   ```

4. Start each MultiPaper server once to generate its `multipaper.yml` configuration file.

5. Set `bungeecordName` to the server's unique identifier.

   Example:

   ```yaml
   bungeecordName: survival1
   ```

6. Set `multipaperMasterAddress` to the address and port of MultiPaper-Master.

   Example:

   ```yaml
   multipaperMasterAddress: localhost:35353
   ```

7. Restart all MultiPaper servers.

## Command-Line Options

MultiPaper provides command-line options that allow configuration values to be overridden for easier deployment and scalability.

Example:

```bash
java \
  -DbungeecordName=server1 \
  -DmultipaperMasterAddress=127.0.0.1:35353 \
  -Dproperties.view-distance=16 \
  -Dpaper.global.proxies.proxy-protocol=true \
  -Dspigot.world-settings.default.entity-tracking-range.players=128 \
  -Dmultipaper.sync-settings.files.files-to-sync-on-startup="myconfigfile.yml;plugins/MyPlugin.jar" \
  -jar multipaper.jar
```

## Built-in Proxy

MultiPaper provides a lightweight built-in proxy that allows multiple MultiPaper servers to operate behind a single address.

The proxy automatically selects a server based on its load and forwards connecting players to it.

When using the built-in proxy, set `bungeecord` to `true` in each MultiPaper server's `spigot.yml`.

The built-in proxy is available when running MultiPaper-Master as a standalone process.

```bash
java -jar multipaper-master.jar <port> [proxy port]
```

For example:

```bash
java -jar multipaper-master.jar 35353 25565
```

This runs MultiPaper-Master on port `35353` and the built-in proxy on port `25565`.

## Plugin Compatibility

Plugins should support distributed server environments to function correctly with MultiPaper.

Plugins using shared databases such as MySQL or MariaDB may be better suited for MultiPaper, although compatibility is not guaranteed.

### Developing Plugins for MultiPaper

When developing plugins for MultiPaper, consider storing shared data in an external database rather than relying exclusively on local server storage.

Important considerations:

- Local caches may contain outdated information.
- `PlayerJoinEvent` and `PlayerQuitEvent` are only called on one server, while other player events may be called on other servers.
- `Bukkit.broadcastMessage` broadcasts messages across MultiPaper servers.
- `Bukkit.getOnlinePlayers` returns players connected to the local server.
- `Bukkit.getAllOnlinePlayers` returns players across all connected servers.

MultiPaper also provides methods for identifying locally managed objects:

- `Player.isLocalPlayer`
- `Chunk.isLocalChunk`
- `Location.isChunkLocal`
- `Entity.isInLocalChunk`
- `Block.isInLocalChunk`

### MultiPaper API

If you want your plugin to support regular Spigot and Paper servers alongside MultiPaper, consider using [MultiLib](https://github.com/MultiPaper/MultiLib).

The original MultiPaper API is available through [Clojars](https://clojars.org/com.github.puregero/multipaper-api).

For Minecraft 1.21.11 development, use the API built from this repository once available.

## Building From Source

### Requirements

- Git
- JDK 21 or newer, subject to build compatibility
- Git Bash on Windows
- A configured Git username and email

### Build Instructions

Clone the repository with Git. The build does not work from a downloaded ZIP file.

1. Apply patches:

   ```bash
   ./gradlew applyAllPatches
   ```

2. Build MultiPaper and MultiPaper-Master:

   ```bash
   ./gradlew :multipaper-master:shadowJar
   ./gradlew createMojmapPaperclipJar
   ```

3. Locate the MultiPaper JAR in:

   ```
   multipaper-server/build/libs
   ```

4. Locate the MultiPaper-Master JAR in:

   ```
   MultiPaper-Master/build/libs
   ```

To view available Gradle tasks, run:

```bash
./gradlew tasks --all
```

## Publishing to Maven Local

Publish the available artifacts to your local Maven repository:

```bash
./gradlew publishToMavenLocal
```

### macOS Compatibility

Some macOS versions include an incompatible version of `diff`.

Install GNU diffutils using Homebrew:

```bash
brew install diffutils
```

Then reopen your terminal and verify that the compatible version is being used.

## Documentation

- [Deployment guide](docs/DEPLOYMENT.md): setting up the Master, the servers and Velocity, different regions, known limitations
- [Configuration options](MULTIPAPER_YAML.md)
- [Developing a multi-server plugin](DEVELOPING_A_MULTISERVER_PLUGIN.md)
- [Progress](docs/PROGRESS.md), [feature parity](docs/FEATURE_PARITY.md) and [test results](docs/TEST_RESULTS.md)
- [Porting notes](docs/PORTING_NOTES.md): what works differently from upstream, and why
- [Test environment](testing/README.md)

## Development Goals

The Minecraft 1.21.11 port aims to maintain full upstream MultiPaper functionality, including:

- Minecraft 1.21.11 compatibility
- Distributed chunk synchronization
- Shared world data
- Player synchronization
- Inventory synchronization
- Entity synchronization and handoff
- Cross-server communication
- Distributed chunk ownership
- Velocity and BungeeCord integration
- Crash recovery
- Server reconnection
- Persistent world storage
- Full upstream feature parity

## Licensing

All code is licensed under the [GPLv3](LICENSE.txt), excluding MultiPaper-Master, which is licensed under the [MIT License](MultiPaper-Master/LICENSE.txt).

## Acknowledgements

This project is based on the original [MultiPaper](https://github.com/MultiPaper/MultiPaper) project.

All credit for the original distributed server architecture goes to the original MultiPaper developers and contributors.

MultiPaper includes optimizations from:

- [Airplane](https://github.com/TECHNOVE/Airplane)
- [Pufferfish](https://github.com/pufferfish-gg/Pufferfish)
- [Paper](https://github.com/PaperMC/Paper)
- [Purpur](https://github.com/PurpurMC/Purpur)

MultiPaper also uses PaperMC's [paperweight](https://github.com/PaperMC/paperweight) framework.

---

**MultiPaper 1.21.11 — One world. Multiple servers.**
