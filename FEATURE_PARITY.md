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
| 0001 | Fix decompile issues | 1 | 0 | 3 | OBSOLETE | |
| 0002 | MultiPaper build changes | 5 | 0 | 14 | HOOKS PORTED (uncompiled) | |
| 0003 | MultiPaper config file | 10 | 5 | 241 | HOOKS PORTED (uncompiled) | |
| 0004 | MultiPaper Metrics | 1 | 0 | 3 | HOOKS PORTED (uncompiled) | |
| 0005 | Paper config changes | 1 | 0 | 1 | OBSOLETE | |
| 0006 | Store the known entity | 1 | 0 | 4 | HOOKS PORTED (uncompiled) | |
| 0007 | Add MultiPaperConnection | 6 | 3 | 172 | HOOKS PORTED (uncompiled) | |
| 0008 | Add sendTickTime | 2 | 0 | 5 | HOOKS PORTED (uncompiled) | |
| 0009 | Add peer to peer connection | 18 | 11 | 651 | HOOKS PORTED (uncompiled) | |
| 0010 | Add zstd compression | 6 | 2 | 73 | HOOKS PORTED (uncompiled) | |
| 0011 | Subscribe to worlds | 6 | 1 | 51 | HOOKS PORTED (uncompiled) | |
| 0012 | Add player syncing between servers | 18 | 6 | 605 | HOOKS PORTED (uncompiled) | |
| 0013 | Add servers | 3 | 1 | 66 | HOOKS PORTED (uncompiled) | |
| 0014 | Forward packets to the real player | 5 | 1 | 128 | HOOKS PORTED (uncompiled) | |
| 0015 | Dont load or send chunk for external players | 2 | 0 | 5 | HOOKS PORTED (uncompiled) | |
| 0016 | Add chunk syncing | 39 | 7 | 1329 | HOOKS PORTED (uncompiled) | |
| 0017 | Add mpdebug | 3 | 1 | 89 | HOOKS PORTED (uncompiled) | |
| 0018 | Sync level.dat | 2 | 0 | 38 | HOOKS PORTED (uncompiled) | |
| 0019 | Sync json files | 16 | 8 | 520 | HOOKS PORTED (uncompiled) | |
| 0020 | Sync player files | 8 | 0 | 104 | HOOKS PORTED (uncompiled) | |
| 0021 | Sync world uuid | 2 | 0 | 40 | HOOKS PORTED (uncompiled) | |
| 0022 | Sync data files | 5 | 0 | 83 | HOOKS PORTED (uncompiled) | |
| 0023 | Acknowledge block changes for external players | 3 | 1 | 28 | HOOKS PORTED (uncompiled) | |
| 0024 | Sync player inventories between servers | 15 | 4 | 621 | HOOKS PORTED (uncompiled) | |
| 0025 | Sync enderchests | 4 | 1 | 78 | HOOKS PORTED (uncompiled) | |
| 0026 | Sync time | 7 | 1 | 66 | HOOKS PORTED (uncompiled) | |
| 0027 | Sync entities | 35 | 9 | 1422 | HOOKS PORTED (uncompiled) | |
| 0028 | Interact with external entities | 8 | 3 | 203 | HOOKS PORTED (uncompiled) | |
| 0029 | Sync ender dragon fight | 4 | 1 | 74 | HOOKS PORTED (uncompiled) | |
| 0030 | Hurt external entities | 7 | 2 | 200 | HOOKS PORTED (uncompiled) | |
| 0031 | Sync attack strength | 4 | 1 | 55 | HOOKS PORTED (uncompiled) | |
| 0032 | Take control of external chunks to ensure a redstone | 7 | 1 | 154 | HOOKS PORTED (uncompiled) | |
| 0033 | Sync hoppers | 7 | 4 | 305 | HOOKS PORTED (uncompiled) | |
| 0034 | Sync mob navigation when handing over to another ser | 4 | 1 | 69 | HOOKS PORTED (uncompiled) | |
| 0035 | Add MultiPaper version fetcher | 2 | 1 | 132 | HOOKS PORTED (uncompiled) | |
| 0036 | Don t send the horse armour equip sound when loading | 1 | 0 | 4 | OBSOLETE | |
| 0037 | Add MultiPaper API | 12 | 4 | 397 | HOOKS PORTED (uncompiled) | |
| 0038 | Sync hunger | 5 | 1 | 58 | HOOKS PORTED (uncompiled) | |
| 0039 | Sync potion effects | 5 | 2 | 111 | HOOKS PORTED (uncompiled) | |
| 0040 | Sync gamerules | 4 | 1 | 51 | HOOKS PORTED (uncompiled) | |
| 0041 | Forward sign editing | 2 | 1 | 20 | HOOKS PORTED (uncompiled) | |
| 0042 | Manually check if external entities are in water | 1 | 0 | 60 | HOOKS PORTED (uncompiled) | |
| 0043 | Sync advancements in real time | 3 | 1 | 51 | HOOKS PORTED (uncompiled) | |
| 0044 | Use target UUID when saving conduits | 1 | 0 | 1 | OBSOLETE | |
| 0045 | Ensure Villager getOffers is run on the main thread | 1 | 0 | 3 | HOOKS PORTED (uncompiled) | |
| 0046 | Sync weather | 4 | 2 | 79 | HOOKS PORTED (uncompiled) | |
| 0047 | Sync statistics | 5 | 2 | 119 | HOOKS PORTED (uncompiled) | |
| 0048 | Sync experience | 5 | 1 | 82 | HOOKS PORTED (uncompiled) | |
| 0049 | Revert Paper s Block Enderpearl Travel Exploit to fi | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0050 | Tick takexpdelay on external players | 1 | 0 | 3 | HOOKS PORTED (uncompiled) | |
| 0051 | Load chunks when entities go through an end portal | 1 | 0 | 5 | HOOKS PORTED (uncompiled) | |
| 0052 | Don t suck from external minecarts and boats | 1 | 0 | 7 | HOOKS PORTED (uncompiled) | |
| 0053 | Close minecart containers if they change to another  | 2 | 0 | 14 | HOOKS PORTED (uncompiled) | |
| 0054 | Don t let a player login if they re on an external s | 1 | 0 | 6 | HOOKS PORTED (uncompiled) | |
| 0055 | Allow external players to push minecarts | 1 | 0 | 17 | HOOKS PORTED (uncompiled) | |
| 0056 | Add mpmap | 4 | 2 | 91 | HOOKS PORTED (uncompiled) | |
| 0057 | Reobf error with ServerPlaceRecipe | 1 | 0 | 1 | OBSOLETE | |
| 0058 | Run tasks while reading chunk data | 3 | 0 | 13 | HOOKS PORTED (uncompiled) | |
| 0059 | Add temporary debug logs for checking if a chunk can | 1 | 0 | 9 | HOOKS PORTED (uncompiled) | |
| 0060 | Broadcast block change when right clicking a block t | 1 | 0 | 4 | HOOKS PORTED (uncompiled) | |
| 0061 | Sync player list name | 4 | 1 | 45 | HOOKS PORTED (uncompiled) | |
| 0062 | Sync permissions | 3 | 1 | 53 | HOOKS PORTED (uncompiled) | |
| 0063 | Send all block updates to fix hoppers and pistons | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0064 | Don t load chunks when spawning phantoms | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0065 | Send server port to the master server | 3 | 0 | 15 | HOOKS PORTED (uncompiled) | |
| 0066 | Allow for only ip forwarding with no uuid | 1 | 0 | 3 | HOOKS PORTED (uncompiled) | |
| 0067 | Run all the queued tasks before the next tick | 1 | 0 | 6 | HOOKS PORTED (uncompiled) | |
| 0068 | Add slist | 2 | 1 | 47 | HOOKS PORTED (uncompiled) | |
| 0069 | Sync player cameras | 3 | 1 | 42 | HOOKS PORTED (uncompiled) | |
| 0070 | Add temporary debug log for dispensers | 2 | 0 | 2 | OBSOLETE | |
| 0071 | Add shutdown packet handler | 1 | 0 | 4 | HOOKS PORTED (uncompiled) | |
| 0072 | Sync respawn locations | 4 | 1 | 73 | HOOKS PORTED (uncompiled) | |
| 0073 | Lock the chunk when writting it | 2 | 0 | 5 | HOOKS PORTED (uncompiled) | |
| 0074 | Add temporary debug logs to check if a chunk can be  | 1 | 0 | 6 | HOOKS PORTED (uncompiled) | |
| 0075 | Reset mustNotSave on chunk load | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0076 | Only play beacon deactivate sound if we aren t unloa | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0077 | Increase teleport sync frequency | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0078 | Send crit animations as the entity being critted | 1 | 0 | 2 | HOOKS PORTED (uncompiled) | |
| 0079 | Sync spawn pos | 3 | 1 | 45 | HOOKS PORTED (uncompiled) | |
| 0080 | Sync beacons | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0081 | Sync difficulty | 3 | 1 | 41 | HOOKS PORTED (uncompiled) | |
| 0082 | Take control of external chunks when extending pisto | 1 | 0 | 24 | HOOKS PORTED (uncompiled) | |
| 0083 | Add add plugin dir command line option | 2 | 0 | 19 | OBSOLETE | |
| 0084 | Sync scoreboards | 4 | 1 | 191 | HOOKS PORTED (uncompiled) | |
| 0085 | Save Bukkit MapCanvas | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0086 | Sync whitelist toggle | 3 | 1 | 34 | HOOKS PORTED (uncompiled) | |
| 0087 | Update external player spam counters | 2 | 0 | 35 | HOOKS PORTED (uncompiled) | |
| 0088 | Add generic file syncing between servers | 5 | 1 | 303 | HOOKS PORTED (uncompiled) | |
| 0089 | Add null check in LegacyStructureDataHandler | 1 | 0 | 5 | OBSOLETE | |
| 0090 | Destroy blocks on external servers | 6 | 2 | 111 | HOOKS PORTED (uncompiled) | |
| 0091 | Only drop leads on the local server | 1 | 0 | 2 | HOOKS PORTED (uncompiled) | |
| 0092 | Use event based chunk IO | 3 | 2 | 209 | HOOKS PORTED (uncompiled) | |
| 0093 | Don t double save the json lists | 1 | 0 | 2 | HOOKS PORTED (uncompiled) | |
| 0094 | Allow teleporting of external entities | 3 | 1 | 68 | HOOKS PORTED (uncompiled) | |
| 0095 | Add high performance multipaper executor | 1 | 1 | 108 | HOOKS PORTED (uncompiled) | |
| 0096 | Only create a spawner state when we are actually spa | 1 | 0 | 15 | OBSOLETE | |
| 0097 | Only save non modified chunks | 3 | 0 | 10 | HOOKS PORTED (uncompiled) | |
| 0098 | Don t wander into non ticking chunks | 2 | 0 | 4 | HOOKS PORTED (uncompiled) | |
| 0099 | Only touch tridents that we are ticking | 1 | 0 | 2 | HOOKS PORTED (uncompiled) | |
| 0100 | Add option to reduce tracking of inactive entities | 7 | 1 | 63 | HOOKS PORTED (uncompiled) | |
| 0101 | Add ability to pardon floodgate players | 3 | 1 | 32 | HOOKS PORTED (uncompiled) | |
| 0102 | Handle projectile hits on the entity s server | 3 | 1 | 80 | HOOKS PORTED (uncompiled) | |
| 0103 | Open certain block menus on the player s local serve | 3 | 1 | 95 | HOOKS PORTED (uncompiled) | |
| 0104 | Temporarily disable piercing to prevent crashes | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0105 | Add getAllOnlinePlayers and getLocalOnlinePlayers | 4 | 0 | 41 | HOOKS PORTED (uncompiled) | |
| 0106 | Reset horse inventory during load | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0107 | Tick death for external players | 2 | 0 | 8 | HOOKS PORTED (uncompiled) | |
| 0108 | A view distance of 1 also works | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0109 | Only run PlayerArmorChangeEvent for local players | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0110 | Don t compare items if they re the same item | 1 | 0 | 2 | HOOKS PORTED (uncompiled) | |
| 0111 | Check if player is still connected after PlayerSpawn | 2 | 0 | 17 | HOOKS PORTED (uncompiled) | |
| 0112 | Check if chunk is loaded when broadcasting changes | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0113 | Add useLocalPlayerCountForServerIsFullKick | 1 | 0 | 3 | HOOKS PORTED (uncompiled) | |
| 0114 | Add multipaper key value data storage | 2 | 1 | 39 | HOOKS PORTED (uncompiled) | |
| 0115 | Add support for proxy protocol | 1 | 0 | 17 | HOOKS PORTED (uncompiled) | |
| 0116 | Allow config files to be overriden through the comma | 5 | 0 | 39 | HOOKS PORTED (uncompiled) | |
| 0117 | Only kick local afk players | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0118 | Optimize CraftServer.getWorld UUID | 1 | 0 | 5 | HOOKS PORTED (uncompiled) | |
| 0119 | Add option to not save lighting updates | 1 | 0 | 2 | HOOKS PORTED (uncompiled) | |
| 0120 | Only send latency updates for local players | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0121 | Tick sleepCounter for external players | 2 | 0 | 6 | HOOKS PORTED (uncompiled) | |
| 0122 | Only wake up local players | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0123 | Save lightning bolt data | 1 | 0 | 24 | HOOKS PORTED (uncompiled) | |
| 0124 | Sync FireworkRocket s attachedToEntity | 1 | 0 | 10 | HOOKS PORTED (uncompiled) | |
| 0125 | Sync raids | 6 | 2 | 168 | HOOKS PORTED (uncompiled) | |
| 0126 | Sync pois | 6 | 1 | 108 | HOOKS PORTED (uncompiled) | |
| 0127 | Sync entity ids | 5 | 1 | 133 | HOOKS PORTED (uncompiled) | |
| 0128 | Sync entity velocity changes | 4 | 1 | 69 | HOOKS PORTED (uncompiled) | |
| 0129 | Don t merge exp orbs on external servers | 1 | 0 | 2 | HOOKS PORTED (uncompiled) | |
| 0130 | Handle pistons on the chunk s server | 5 | 2 | 216 | HOOKS PORTED (uncompiled) | |
| 0131 | Process transient entity chunks on the master | 2 | 0 | 3 | HOOKS PORTED (uncompiled) | |
| 0132 | Sync chat signing between servers | 5 | 2 | 179 | HOOKS PORTED (uncompiled) | |
| 0133 | Event When Player Join Leave | 3 | 0 | 16 | HOOKS PORTED (uncompiled) | |
| 0134 | Fix Ikea V1 dupe | 1 | 0 | 5 | HOOKS PORTED (uncompiled) | |
| 0135 | load chunk at owner for pets who owner is external p | 1 | 0 | 9 | HOOKS PORTED (uncompiled) | |
| 0136 | Fix cross server Ender Dragon sword hit | 6 | 0 | 98 | HOOKS PORTED (uncompiled) | |
| 0137 | fix enderpearls teleport on external entities | 1 | 0 | 2 | HOOKS PORTED (uncompiled) | |
| 0138 | add fake entity api | 5 | 0 | 31 | HOOKS PORTED (uncompiled) | |
| 0139 | Fix ability to duplicate items enchanted in anvils | 1 | 0 | 1 | OBSOLETE | |
| 0140 | Don t create entity chunks just for external players | 2 | 0 | 15 | HOOKS PORTED (uncompiled) | |
| 0141 | Persistent player entity ids | 3 | 0 | 28 | HOOKS PORTED (uncompiled) | |
| 0142 | Option to reduce footstep sounds being sent | 1 | 0 | 32 | HOOKS PORTED (uncompiled) | |
| 0143 | Close vehicle inventories when transferring to anoth | 1 | 0 | 22 | HOOKS PORTED (uncompiled) | |
| 0144 | Add another slot sanity check | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0145 | Sync entity PersistentDataContainer | 5 | 2 | 135 | HOOKS PORTED (uncompiled) | |
| 0146 | Only fire PlayerItemHeldEvent for local players | 1 | 0 | 1 | HOOKS PORTED (uncompiled) | |
| 0147 | Only save local players | 1 | 0 | 2 | HOOKS PORTED (uncompiled) | |
| 0148 | Add entitiesmap | 3 | 1 | 29 | HOOKS PORTED (uncompiled) | |
| 0149 | Add watchdog like to the shutdown process | 1 | 0 | 34 | HOOKS PORTED (uncompiled) | |
| 0150 | Improve tag parser handling | 2 | 0 | 26 | OBSOLETE | |

## Upstream unfinished work (patches/todo upstream, not part of upstream release)

| Patch | Status |
|---|---|
| 0130-Sync-game-events | Not in upstream release; tracked only |
| 0150-Add-a-timeout-when-saving-chunks | Not in upstream release; tracked only |
| 0178-Handle-multi-server-chunk-generation | Not in upstream release; tracked only |
