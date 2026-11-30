# MultiPaper 1.21.11 — Upstream Feature Parity Checklist

Source of truth: upstream MultiPaper `main` (1.20.1, Purpur `f6fd5f6b`), patches preserved in `legacy/patches-1.20.1/`.
Each upstream patch is one feature row. Status values:

- `TODO` not ported yet
- `PORTED` code ported and compiles (NOT verified)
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
| A0001 | Add MultiPaper API | TODO | |
| A0002 | Mark permissions as dirty when modified | TODO | |
| A0003 | Revert to using a plugin jar s parent file for stori | TODO | |
| A0004 | Fix opening a player s inventory | TODO | |
| A0005 | Add getAllOnlinePlayers and getLocalOnlinePlayers | TODO | |
| A0006 | Add multipaper key value data storage | TODO | |
| A0007 | Event When Player Join Leave | TODO | |
| A0008 | add not for entity getTrackedPlayers | TODO | |
| A0009 | add fake entity api | TODO | |

## Server patches

| # | Patch | Files | New | +Lines | Status | Notes |
|---|---|---|---|---|---|---|
| 0001 | Fix decompile issues | 1 | 0 | 3 | TODO | |
| 0002 | MultiPaper build changes | 5 | 0 | 14 | TODO | |
| 0003 | MultiPaper config file | 10 | 5 | 241 | TODO | |
| 0004 | MultiPaper Metrics | 1 | 0 | 3 | TODO | |
| 0005 | Paper config changes | 1 | 0 | 1 | TODO | |
| 0006 | Store the known entity | 1 | 0 | 4 | TODO | |
| 0007 | Add MultiPaperConnection | 6 | 3 | 172 | TODO | |
| 0008 | Add sendTickTime | 2 | 0 | 5 | TODO | |
| 0009 | Add peer to peer connection | 18 | 11 | 651 | TODO | |
| 0010 | Add zstd compression | 6 | 2 | 73 | TODO | |
| 0011 | Subscribe to worlds | 6 | 1 | 51 | TODO | |
| 0012 | Add player syncing between servers | 18 | 6 | 605 | TODO | |
| 0013 | Add servers | 3 | 1 | 66 | TODO | |
| 0014 | Forward packets to the real player | 5 | 1 | 128 | TODO | |
| 0015 | Dont load or send chunk for external players | 2 | 0 | 5 | TODO | |
| 0016 | Add chunk syncing | 39 | 7 | 1329 | TODO | |
| 0017 | Add mpdebug | 3 | 1 | 89 | TODO | |
| 0018 | Sync level.dat | 2 | 0 | 38 | TODO | |
| 0019 | Sync json files | 16 | 8 | 520 | TODO | |
| 0020 | Sync player files | 8 | 0 | 104 | TODO | |
| 0021 | Sync world uuid | 2 | 0 | 40 | TODO | |
| 0022 | Sync data files | 5 | 0 | 83 | TODO | |
| 0023 | Acknowledge block changes for external players | 3 | 1 | 28 | TODO | |
| 0024 | Sync player inventories between servers | 15 | 4 | 621 | TODO | |
| 0025 | Sync enderchests | 4 | 1 | 78 | TODO | |
| 0026 | Sync time | 7 | 1 | 66 | TODO | |
| 0027 | Sync entities | 35 | 9 | 1422 | TODO | |
| 0028 | Interact with external entities | 8 | 3 | 203 | TODO | |
| 0029 | Sync ender dragon fight | 4 | 1 | 74 | TODO | |
| 0030 | Hurt external entities | 7 | 2 | 200 | TODO | |
| 0031 | Sync attack strength | 4 | 1 | 55 | TODO | |
| 0032 | Take control of external chunks to ensure a redstone | 7 | 1 | 154 | TODO | |
| 0033 | Sync hoppers | 7 | 4 | 305 | TODO | |
| 0034 | Sync mob navigation when handing over to another ser | 4 | 1 | 69 | TODO | |
| 0035 | Add MultiPaper version fetcher | 2 | 1 | 132 | TODO | |
| 0036 | Don t send the horse armour equip sound when loading | 1 | 0 | 4 | TODO | |
| 0037 | Add MultiPaper API | 12 | 4 | 397 | TODO | |
| 0038 | Sync hunger | 5 | 1 | 58 | TODO | |
| 0039 | Sync potion effects | 5 | 2 | 111 | TODO | |
| 0040 | Sync gamerules | 4 | 1 | 51 | TODO | |
| 0041 | Forward sign editing | 2 | 1 | 20 | TODO | |
| 0042 | Manually check if external entities are in water | 1 | 0 | 60 | TODO | |
| 0043 | Sync advancements in real time | 3 | 1 | 51 | TODO | |
| 0044 | Use target UUID when saving conduits | 1 | 0 | 1 | TODO | |
| 0045 | Ensure Villager getOffers is run on the main thread | 1 | 0 | 3 | TODO | |
| 0046 | Sync weather | 4 | 2 | 79 | TODO | |
| 0047 | Sync statistics | 5 | 2 | 119 | TODO | |
| 0048 | Sync experience | 5 | 1 | 82 | TODO | |
| 0049 | Revert Paper s Block Enderpearl Travel Exploit to fi | 1 | 0 | 1 | TODO | |
| 0050 | Tick takexpdelay on external players | 1 | 0 | 3 | TODO | |
| 0051 | Load chunks when entities go through an end portal | 1 | 0 | 5 | TODO | |
| 0052 | Don t suck from external minecarts and boats | 1 | 0 | 7 | TODO | |
| 0053 | Close minecart containers if they change to another  | 2 | 0 | 14 | TODO | |
| 0054 | Don t let a player login if they re on an external s | 1 | 0 | 6 | TODO | |
| 0055 | Allow external players to push minecarts | 1 | 0 | 17 | TODO | |
| 0056 | Add mpmap | 4 | 2 | 91 | TODO | |
| 0057 | Reobf error with ServerPlaceRecipe | 1 | 0 | 1 | TODO | |
| 0058 | Run tasks while reading chunk data | 3 | 0 | 13 | TODO | |
| 0059 | Add temporary debug logs for checking if a chunk can | 1 | 0 | 9 | TODO | |
| 0060 | Broadcast block change when right clicking a block t | 1 | 0 | 4 | TODO | |
| 0061 | Sync player list name | 4 | 1 | 45 | TODO | |
| 0062 | Sync permissions | 3 | 1 | 53 | TODO | |
| 0063 | Send all block updates to fix hoppers and pistons | 1 | 0 | 1 | TODO | |
| 0064 | Don t load chunks when spawning phantoms | 1 | 0 | 1 | TODO | |
| 0065 | Send server port to the master server | 3 | 0 | 15 | TODO | |
| 0066 | Allow for only ip forwarding with no uuid | 1 | 0 | 3 | TODO | |
| 0067 | Run all the queued tasks before the next tick | 1 | 0 | 6 | TODO | |
| 0068 | Add slist | 2 | 1 | 47 | TODO | |
| 0069 | Sync player cameras | 3 | 1 | 42 | TODO | |
| 0070 | Add temporary debug log for dispensers | 2 | 0 | 2 | TODO | |
| 0071 | Add shutdown packet handler | 1 | 0 | 4 | TODO | |
| 0072 | Sync respawn locations | 4 | 1 | 73 | TODO | |
| 0073 | Lock the chunk when writting it | 2 | 0 | 5 | TODO | |
| 0074 | Add temporary debug logs to check if a chunk can be  | 1 | 0 | 6 | TODO | |
| 0075 | Reset mustNotSave on chunk load | 1 | 0 | 1 | TODO | |
| 0076 | Only play beacon deactivate sound if we aren t unloa | 1 | 0 | 1 | TODO | |
| 0077 | Increase teleport sync frequency | 1 | 0 | 1 | TODO | |
| 0078 | Send crit animations as the entity being critted | 1 | 0 | 2 | TODO | |
| 0079 | Sync spawn pos | 3 | 1 | 45 | TODO | |
| 0080 | Sync beacons | 1 | 0 | 1 | TODO | |
| 0081 | Sync difficulty | 3 | 1 | 41 | TODO | |
| 0082 | Take control of external chunks when extending pisto | 1 | 0 | 24 | TODO | |
| 0083 | Add add plugin dir command line option | 2 | 0 | 19 | TODO | |
| 0084 | Sync scoreboards | 4 | 1 | 191 | TODO | |
| 0085 | Save Bukkit MapCanvas | 1 | 0 | 1 | TODO | |
| 0086 | Sync whitelist toggle | 3 | 1 | 34 | TODO | |
| 0087 | Update external player spam counters | 2 | 0 | 35 | TODO | |
| 0088 | Add generic file syncing between servers | 5 | 1 | 303 | TODO | |
| 0089 | Add null check in LegacyStructureDataHandler | 1 | 0 | 5 | TODO | |
| 0090 | Destroy blocks on external servers | 6 | 2 | 111 | TODO | |
| 0091 | Only drop leads on the local server | 1 | 0 | 2 | TODO | |
| 0092 | Use event based chunk IO | 3 | 2 | 209 | TODO | |
| 0093 | Don t double save the json lists | 1 | 0 | 2 | TODO | |
| 0094 | Allow teleporting of external entities | 3 | 1 | 68 | TODO | |
| 0095 | Add high performance multipaper executor | 1 | 1 | 108 | TODO | |
| 0096 | Only create a spawner state when we are actually spa | 1 | 0 | 15 | TODO | |
| 0097 | Only save non modified chunks | 3 | 0 | 10 | TODO | |
| 0098 | Don t wander into non ticking chunks | 2 | 0 | 4 | TODO | |
| 0099 | Only touch tridents that we are ticking | 1 | 0 | 2 | TODO | |
| 0100 | Add option to reduce tracking of inactive entities | 7 | 1 | 63 | TODO | |
| 0101 | Add ability to pardon floodgate players | 3 | 1 | 32 | TODO | |
| 0102 | Handle projectile hits on the entity s server | 3 | 1 | 80 | TODO | |
| 0103 | Open certain block menus on the player s local serve | 3 | 1 | 95 | TODO | |
| 0104 | Temporarily disable piercing to prevent crashes | 1 | 0 | 1 | TODO | |
| 0105 | Add getAllOnlinePlayers and getLocalOnlinePlayers | 4 | 0 | 41 | TODO | |
| 0106 | Reset horse inventory during load | 1 | 0 | 1 | TODO | |
| 0107 | Tick death for external players | 2 | 0 | 8 | TODO | |
| 0108 | A view distance of 1 also works | 1 | 0 | 1 | TODO | |
| 0109 | Only run PlayerArmorChangeEvent for local players | 1 | 0 | 1 | TODO | |
| 0110 | Don t compare items if they re the same item | 1 | 0 | 2 | TODO | |
| 0111 | Check if player is still connected after PlayerSpawn | 2 | 0 | 17 | TODO | |
| 0112 | Check if chunk is loaded when broadcasting changes | 1 | 0 | 1 | TODO | |
| 0113 | Add useLocalPlayerCountForServerIsFullKick | 1 | 0 | 3 | TODO | |
| 0114 | Add multipaper key value data storage | 2 | 1 | 39 | TODO | |
| 0115 | Add support for proxy protocol | 1 | 0 | 17 | TODO | |
| 0116 | Allow config files to be overriden through the comma | 5 | 0 | 39 | TODO | |
| 0117 | Only kick local afk players | 1 | 0 | 1 | TODO | |
| 0118 | Optimize CraftServer.getWorld UUID | 1 | 0 | 5 | TODO | |
| 0119 | Add option to not save lighting updates | 1 | 0 | 2 | TODO | |
| 0120 | Only send latency updates for local players | 1 | 0 | 1 | TODO | |
| 0121 | Tick sleepCounter for external players | 2 | 0 | 6 | TODO | |
| 0122 | Only wake up local players | 1 | 0 | 1 | TODO | |
| 0123 | Save lightning bolt data | 1 | 0 | 24 | TODO | |
| 0124 | Sync FireworkRocket s attachedToEntity | 1 | 0 | 10 | TODO | |
| 0125 | Sync raids | 6 | 2 | 168 | TODO | |
| 0126 | Sync pois | 6 | 1 | 108 | TODO | |
| 0127 | Sync entity ids | 5 | 1 | 133 | TODO | |
| 0128 | Sync entity velocity changes | 4 | 1 | 69 | TODO | |
| 0129 | Don t merge exp orbs on external servers | 1 | 0 | 2 | TODO | |
| 0130 | Handle pistons on the chunk s server | 5 | 2 | 216 | TODO | |
| 0131 | Process transient entity chunks on the master | 2 | 0 | 3 | TODO | |
| 0132 | Sync chat signing between servers | 5 | 2 | 179 | TODO | |
| 0133 | Event When Player Join Leave | 3 | 0 | 16 | TODO | |
| 0134 | Fix Ikea V1 dupe | 1 | 0 | 5 | TODO | |
| 0135 | load chunk at owner for pets who owner is external p | 1 | 0 | 9 | TODO | |
| 0136 | Fix cross server Ender Dragon sword hit | 6 | 0 | 98 | TODO | |
| 0137 | fix enderpearls teleport on external entities | 1 | 0 | 2 | TODO | |
| 0138 | add fake entity api | 5 | 0 | 31 | TODO | |
| 0139 | Fix ability to duplicate items enchanted in anvils | 1 | 0 | 1 | TODO | |
| 0140 | Don t create entity chunks just for external players | 2 | 0 | 15 | TODO | |
| 0141 | Persistent player entity ids | 3 | 0 | 28 | TODO | |
| 0142 | Option to reduce footstep sounds being sent | 1 | 0 | 32 | TODO | |
| 0143 | Close vehicle inventories when transferring to anoth | 1 | 0 | 22 | TODO | |
| 0144 | Add another slot sanity check | 1 | 0 | 1 | TODO | |
| 0145 | Sync entity PersistentDataContainer | 5 | 2 | 135 | TODO | |
| 0146 | Only fire PlayerItemHeldEvent for local players | 1 | 0 | 1 | TODO | |
| 0147 | Only save local players | 1 | 0 | 2 | TODO | |
| 0148 | Add entitiesmap | 3 | 1 | 29 | TODO | |
| 0149 | Add watchdog like to the shutdown process | 1 | 0 | 34 | TODO | |
| 0150 | Improve tag parser handling | 2 | 0 | 26 | TODO | |

## Upstream unfinished work (patches/todo upstream, not part of upstream release)

| Patch | Status |
|---|---|
| 0130-Sync-game-events | Not in upstream release; tracked only |
| 0150-Add-a-timeout-when-saving-chunks | Not in upstream release; tracked only |
| 0178-Handle-multi-server-chunk-generation | Not in upstream release; tracked only |
