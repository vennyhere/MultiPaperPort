# MultiPaper 1.21.11 — Upstream Feature Parity Checklist

**2026-12-01:** 159 upstream patches (150 server, 9 API). 11 server patches are obsolete, leaving 148.
148/148 are ported and compile; 14/148 are VERIFIED by an executed test, and only for their basic path.
No automated audit yet checks every upstream hunk against the new tree.

Source of truth: upstream MultiPaper `main` (1.20.1, Purpur `f6fd5f6b`), patches preserved in `legacy/patches-1.20.1/`.
Each upstream patch is one feature row. Status values:

- `TODO` not ported yet
- `PORTED` code ported, compiles and is in the built jar (NOT verified by a test)
- `VERIFIED` ported and verified by an executed test (see TEST_RESULTS.md)
- `OBSOLETE` no longer needed on 1.21.11 (reason given)

## Standalone components

| Component | Status | Notes |
|---|---|---|
| MultiPaper-MasterMessagingProtocol | PORTED | Netty 4.2.7, Java 21 |
| MultiPaper-Master (master server) | PORTED | Netty 4.2.7, SnakeYAML 2.5, Velocity API 3.4.0 |
| Master: Velocity/Bungee plugin mode | PORTED | compiles, untested |

## API patches (paper-api / purpur-api)

| # | Patch | Status | Notes |
|---|---|---|---|
| A0001 | Add MultiPaper API | PORTED | Bukkit/Server/World/Chunk/Block/Location/Entity/Player MultiPaper methods |
| A0002 | Mark permissions as dirty when modified | PORTED | PermissibleBase.dirty |
| A0003 | Revert to using a plugin jar s parent file for stori | PORTED | JavaPluginLoader uses the jar's parent file |
| A0004 | Fix opening a player s inventory | PORTED | now in CraftAbstractInventoryView.convertSlot (InventoryView became an interface) |
| A0005 | Add getAllOnlinePlayers and getLocalOnlinePlayers | PORTED | Title, PaperServerListPingEvent, Command, PlayerChatEvent, PlayerCommandPreprocessEvent |
| A0006 | Add multipaper key value data storage | PORTED | multipaper-api MultiPaperDataStorage |
| A0007 | Event When Player Join Leave | PORTED | multipaper-api events |
| A0008 | add not for entity getTrackedPlayers | PORTED | javadoc on getTrackedPlayers/getTrackedBy |
| A0009 | add fake entity api | PORTED | Entity setFake/isFake |

## Server patches

| # | Patch | Files | New | +Lines | Status | Notes |
|---|---|---|---|---|---|---|
| 0001 | Fix decompile issues | 1 | 0 | 3 | OBSOLETE | |
| 0002 | MultiPaper build changes | 5 | 0 | 14 | PORTED | |
| 0003 | MultiPaper config file | 10 | 5 | 241 | PORTED | |
| 0004 | MultiPaper Metrics | 1 | 0 | 3 | PORTED | |
| 0005 | Paper config changes | 1 | 0 | 1 | OBSOLETE | |
| 0006 | Store the known entity | 1 | 0 | 4 | PORTED | |
| 0007 | Add MultiPaperConnection | 6 | 3 | 172 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0008 | Add sendTickTime | 2 | 0 | 5 | PORTED | |
| 0009 | Add peer to peer connection | 18 | 11 | 651 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0010 | Add zstd compression | 6 | 2 | 73 | PORTED | |
| 0011 | Subscribe to worlds | 6 | 1 | 51 | PORTED | |
| 0012 | Add player syncing between servers | 18 | 6 | 605 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0013 | Add servers | 3 | 1 | 66 | PORTED | |
| 0014 | Forward packets to the real player | 5 | 1 | 128 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0015 | Dont load or send chunk for external players | 2 | 0 | 5 | PORTED | |
| 0016 | Add chunk syncing | 39 | 7 | 1329 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0017 | Add mpdebug | 3 | 1 | 89 | PORTED | |
| 0018 | Sync level.dat | 2 | 0 | 38 | PORTED | |
| 0019 | Sync json files | 16 | 8 | 520 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0020 | Sync player files | 8 | 0 | 104 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0021 | Sync world uuid | 2 | 0 | 40 | PORTED | |
| 0022 | Sync data files | 5 | 0 | 83 | PORTED | |
| 0023 | Acknowledge block changes for external players | 3 | 1 | 28 | PORTED | |
| 0024 | Sync player inventories between servers | 15 | 4 | 621 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0025 | Sync enderchests | 4 | 1 | 78 | PORTED | |
| 0026 | Sync time | 7 | 1 | 66 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0027 | Sync entities | 35 | 9 | 1422 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0028 | Interact with external entities | 8 | 3 | 203 | PORTED | |
| 0029 | Sync ender dragon fight | 4 | 1 | 74 | PORTED | |
| 0030 | Hurt external entities | 7 | 2 | 200 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0031 | Sync attack strength | 4 | 1 | 55 | PORTED | |
| 0032 | Take control of external chunks to ensure a redstone | 7 | 1 | 154 | PORTED | |
| 0033 | Sync hoppers | 7 | 4 | 305 | PORTED | |
| 0034 | Sync mob navigation when handing over to another ser | 4 | 1 | 69 | PORTED | |
| 0035 | Add MultiPaper version fetcher | 2 | 1 | 132 | PORTED | |
| 0036 | Don t send the horse armour equip sound when loading | 1 | 0 | 4 | OBSOLETE | |
| 0037 | Add MultiPaper API | 12 | 4 | 397 | PORTED | |
| 0038 | Sync hunger | 5 | 1 | 58 | PORTED | |
| 0039 | Sync potion effects | 5 | 2 | 111 | PORTED | |
| 0040 | Sync gamerules | 4 | 1 | 51 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0041 | Forward sign editing | 2 | 1 | 20 | PORTED | |
| 0042 | Manually check if external entities are in water | 1 | 0 | 60 | PORTED | |
| 0043 | Sync advancements in real time | 3 | 1 | 51 | PORTED | |
| 0044 | Use target UUID when saving conduits | 1 | 0 | 1 | OBSOLETE | |
| 0045 | Ensure Villager getOffers is run on the main thread | 1 | 0 | 3 | PORTED | |
| 0046 | Sync weather | 4 | 2 | 79 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0047 | Sync statistics | 5 | 2 | 119 | PORTED | |
| 0048 | Sync experience | 5 | 1 | 82 | PORTED | |
| 0049 | Revert Paper s Block Enderpearl Travel Exploit to fi | 1 | 0 | 1 | PORTED | |
| 0050 | Tick takexpdelay on external players | 1 | 0 | 3 | PORTED | |
| 0051 | Load chunks when entities go through an end portal | 1 | 0 | 5 | PORTED | |
| 0052 | Don t suck from external minecarts and boats | 1 | 0 | 7 | PORTED | |
| 0053 | Close minecart containers if they change to another  | 2 | 0 | 14 | PORTED | |
| 0054 | Don t let a player login if they re on an external s | 1 | 0 | 6 | PORTED | |
| 0055 | Allow external players to push minecarts | 1 | 0 | 17 | PORTED | |
| 0056 | Add mpmap | 4 | 2 | 91 | PORTED | |
| 0057 | Reobf error with ServerPlaceRecipe | 1 | 0 | 1 | OBSOLETE | |
| 0058 | Run tasks while reading chunk data | 3 | 0 | 13 | PORTED | |
| 0059 | Add temporary debug logs for checking if a chunk can | 1 | 0 | 9 | PORTED | |
| 0060 | Broadcast block change when right clicking a block t | 1 | 0 | 4 | PORTED | |
| 0061 | Sync player list name | 4 | 1 | 45 | PORTED | |
| 0062 | Sync permissions | 3 | 1 | 53 | PORTED | |
| 0063 | Send all block updates to fix hoppers and pistons | 1 | 0 | 1 | PORTED | |
| 0064 | Don t load chunks when spawning phantoms | 1 | 0 | 1 | PORTED | |
| 0065 | Send server port to the master server | 3 | 0 | 15 | PORTED | |
| 0066 | Allow for only ip forwarding with no uuid | 1 | 0 | 3 | PORTED | |
| 0067 | Run all the queued tasks before the next tick | 1 | 0 | 6 | PORTED | |
| 0068 | Add slist | 2 | 1 | 47 | PORTED | |
| 0069 | Sync player cameras | 3 | 1 | 42 | PORTED | |
| 0070 | Add temporary debug log for dispensers | 2 | 0 | 2 | OBSOLETE | |
| 0071 | Add shutdown packet handler | 1 | 0 | 4 | PORTED | |
| 0072 | Sync respawn locations | 4 | 1 | 73 | PORTED | |
| 0073 | Lock the chunk when writting it | 2 | 0 | 5 | PORTED | |
| 0074 | Add temporary debug logs to check if a chunk can be  | 1 | 0 | 6 | PORTED | |
| 0075 | Reset mustNotSave on chunk load | 1 | 0 | 1 | PORTED | |
| 0076 | Only play beacon deactivate sound if we aren t unloa | 1 | 0 | 1 | PORTED | |
| 0077 | Increase teleport sync frequency | 1 | 0 | 1 | PORTED | |
| 0078 | Send crit animations as the entity being critted | 1 | 0 | 2 | PORTED | |
| 0079 | Sync spawn pos | 3 | 1 | 45 | PORTED | |
| 0080 | Sync beacons | 1 | 0 | 1 | PORTED | |
| 0081 | Sync difficulty | 3 | 1 | 41 | PORTED | |
| 0082 | Take control of external chunks when extending pisto | 1 | 0 | 24 | PORTED | |
| 0083 | Add add plugin dir command line option | 2 | 0 | 19 | OBSOLETE | |
| 0084 | Sync scoreboards | 4 | 1 | 191 | VERIFIED | basic path only, see TEST_RESULTS.md |
| 0085 | Save Bukkit MapCanvas | 1 | 0 | 1 | PORTED | |
| 0086 | Sync whitelist toggle | 3 | 1 | 34 | PORTED | |
| 0087 | Update external player spam counters | 2 | 0 | 35 | PORTED | |
| 0088 | Add generic file syncing between servers | 5 | 1 | 303 | PORTED | |
| 0089 | Add null check in LegacyStructureDataHandler | 1 | 0 | 5 | OBSOLETE | |
| 0090 | Destroy blocks on external servers | 6 | 2 | 111 | PORTED | |
| 0091 | Only drop leads on the local server | 1 | 0 | 2 | PORTED | |
| 0092 | Use event based chunk IO | 3 | 2 | 209 | PORTED | |
| 0093 | Don t double save the json lists | 1 | 0 | 2 | PORTED | |
| 0094 | Allow teleporting of external entities | 3 | 1 | 68 | PORTED | |
| 0095 | Add high performance multipaper executor | 1 | 1 | 108 | PORTED | |
| 0096 | Only create a spawner state when we are actually spa | 1 | 0 | 15 | OBSOLETE | |
| 0097 | Only save non modified chunks | 3 | 0 | 10 | PORTED | |
| 0098 | Don t wander into non ticking chunks | 2 | 0 | 4 | PORTED | |
| 0099 | Only touch tridents that we are ticking | 1 | 0 | 2 | PORTED | |
| 0100 | Add option to reduce tracking of inactive entities | 7 | 1 | 63 | PORTED | |
| 0101 | Add ability to pardon floodgate players | 3 | 1 | 32 | PORTED | |
| 0102 | Handle projectile hits on the entity s server | 3 | 1 | 80 | PORTED | |
| 0103 | Open certain block menus on the player s local serve | 3 | 1 | 95 | PORTED | |
| 0104 | Temporarily disable piercing to prevent crashes | 1 | 0 | 1 | PORTED | |
| 0105 | Add getAllOnlinePlayers and getLocalOnlinePlayers | 4 | 0 | 41 | PORTED | |
| 0106 | Reset horse inventory during load | 1 | 0 | 1 | PORTED | |
| 0107 | Tick death for external players | 2 | 0 | 8 | PORTED | |
| 0108 | A view distance of 1 also works | 1 | 0 | 1 | PORTED | |
| 0109 | Only run PlayerArmorChangeEvent for local players | 1 | 0 | 1 | PORTED | |
| 0110 | Don t compare items if they re the same item | 1 | 0 | 2 | PORTED | |
| 0111 | Check if player is still connected after PlayerSpawn | 2 | 0 | 17 | PORTED | |
| 0112 | Check if chunk is loaded when broadcasting changes | 1 | 0 | 1 | PORTED | |
| 0113 | Add useLocalPlayerCountForServerIsFullKick | 1 | 0 | 3 | PORTED | |
| 0114 | Add multipaper key value data storage | 2 | 1 | 39 | PORTED | |
| 0115 | Add support for proxy protocol | 1 | 0 | 17 | PORTED | |
| 0116 | Allow config files to be overriden through the comma | 5 | 0 | 39 | PORTED | |
| 0117 | Only kick local afk players | 1 | 0 | 1 | PORTED | |
| 0118 | Optimize CraftServer.getWorld UUID | 1 | 0 | 5 | PORTED | |
| 0119 | Add option to not save lighting updates | 1 | 0 | 2 | PORTED | |
| 0120 | Only send latency updates for local players | 1 | 0 | 1 | PORTED | |
| 0121 | Tick sleepCounter for external players | 2 | 0 | 6 | PORTED | |
| 0122 | Only wake up local players | 1 | 0 | 1 | PORTED | |
| 0123 | Save lightning bolt data | 1 | 0 | 24 | PORTED | |
| 0124 | Sync FireworkRocket s attachedToEntity | 1 | 0 | 10 | PORTED | |
| 0125 | Sync raids | 6 | 2 | 168 | PORTED | |
| 0126 | Sync pois | 6 | 1 | 108 | PORTED | |
| 0127 | Sync entity ids | 5 | 1 | 133 | PORTED | |
| 0128 | Sync entity velocity changes | 4 | 1 | 69 | PORTED | |
| 0129 | Don t merge exp orbs on external servers | 1 | 0 | 2 | PORTED | |
| 0130 | Handle pistons on the chunk s server | 5 | 2 | 216 | PORTED | |
| 0131 | Process transient entity chunks on the master | 2 | 0 | 3 | PORTED | |
| 0132 | Sync chat signing between servers | 5 | 2 | 179 | PORTED | |
| 0133 | Event When Player Join Leave | 3 | 0 | 16 | PORTED | |
| 0134 | Fix Ikea V1 dupe | 1 | 0 | 5 | PORTED | |
| 0135 | load chunk at owner for pets who owner is external p | 1 | 0 | 9 | PORTED | |
| 0136 | Fix cross server Ender Dragon sword hit | 6 | 0 | 98 | PORTED | |
| 0137 | fix enderpearls teleport on external entities | 1 | 0 | 2 | PORTED | |
| 0138 | add fake entity api | 5 | 0 | 31 | PORTED | |
| 0139 | Fix ability to duplicate items enchanted in anvils | 1 | 0 | 1 | OBSOLETE | |
| 0140 | Don t create entity chunks just for external players | 2 | 0 | 15 | PORTED | |
| 0141 | Persistent player entity ids | 3 | 0 | 28 | PORTED | |
| 0142 | Option to reduce footstep sounds being sent | 1 | 0 | 32 | PORTED | |
| 0143 | Close vehicle inventories when transferring to anoth | 1 | 0 | 22 | PORTED | |
| 0144 | Add another slot sanity check | 1 | 0 | 1 | PORTED | |
| 0145 | Sync entity PersistentDataContainer | 5 | 2 | 135 | PORTED | |
| 0146 | Only fire PlayerItemHeldEvent for local players | 1 | 0 | 1 | PORTED | |
| 0147 | Only save local players | 1 | 0 | 2 | PORTED | |
| 0148 | Add entitiesmap | 3 | 1 | 29 | PORTED | |
| 0149 | Add watchdog like to the shutdown process | 1 | 0 | 34 | PORTED | |
| 0150 | Improve tag parser handling | 2 | 0 | 26 | OBSOLETE | |

## Upstream unfinished work (patches/todo upstream, not part of upstream release)

| Patch | Status |
|---|---|
| 0130-Sync-game-events | Not in upstream release; tracked only |
| 0150-Add-a-timeout-when-saving-chunks | Not in upstream release; tracked only |
| 0178-Handle-multi-server-chunk-generation | Not in upstream release; tracked only |
