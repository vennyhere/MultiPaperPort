import sys; sys.path.insert(0,'tools'); from sub import *
R_='M:world/entity/raid/Raid.java'
R(R_,'''        this.started = started;
        this.active = active;
        this.ticksActive = ticksActive;''','''        this.started = started;
        this.active = false; // MultiPaper - default to false, the server ticking the raid's center chunk activates it
        this.ticksActive = ticksActive;''')
R(R_,'''    public void stop() {
        this.active = false;
        this.raidEvent.removeAllPlayers();
        this.status = Raid.RaidStatus.STOPPED;
    }''','''    public void stop() {
        this.active = false;
        this.raidEvent.removeAllPlayers();
        this.status = Raid.RaidStatus.STOPPED;
        puregero.multipaper.externalserverprotocol.RaidUpdatePacket.broadcastUpdate(this); // MultiPaper
    }

    // MultiPaper start - update this raid with the state from another server
    public void multiPaperCopyFrom(Raid other) {
        this.started = other.started;
        this.ticksActive = other.ticksActive;
        this.raidOmenLevel = other.raidOmenLevel;
        this.groupsSpawned = other.groupsSpawned;
        this.raidCooldownTicks = other.raidCooldownTicks;
        this.postRaidTicks = other.postRaidTicks;
        this.totalHealth = other.totalHealth;
        this.numGroups = other.numGroups;
        this.status = other.status;
        this.center = other.center;
        this.heroesOfTheVillage.clear();
        this.heroesOfTheVillage.addAll(other.heroesOfTheVillage);
        this.updateBossbar();
    }
    // MultiPaper end''')
R(R_,'''                this.active = level.hasChunkAt(this.center);''','''                this.active = puregero.multipaper.MultiPaper.isChunkLocal(level.getChunkIfLoaded(this.center)); // MultiPaper - only tick local raids''')
R(R_,'''        org.bukkit.craftbukkit.event.CraftEventFactory.callRaidSpawnWaveEvent(level, this, java.util.Objects.requireNonNull(this.getLeader(wave)), this.groupRaiderMap.get(wave)); // CraftBukkit
    }''','''        org.bukkit.craftbukkit.event.CraftEventFactory.callRaidSpawnWaveEvent(level, this, java.util.Objects.requireNonNull(this.getLeader(wave)), this.groupRaiderMap.get(wave)); // CraftBukkit
        puregero.multipaper.externalserverprotocol.RaidUpdatePacket.broadcastUpdate(this); // MultiPaper - sync raid on new wave
    }''')
R(R_,'''                raider.setCurrentRaid(null);
                this.updateBossbar();
                this.setDirty(level);
            }
        }
    }''','''                raider.setCurrentRaid(null);
                this.updateBossbar();
                this.setDirty(level);
            }
        }

        // MultiPaper start - remove raider from all waves
        for (Set<Raider> set2 : this.groupRaiderMap.values()) {
            if (set2.remove(raider)) {
                raider.setCurrentRaid(null);
            }
        }
        // MultiPaper end
    }''')
R(R_,'''        set.add(raider);
        if (isRecruited) {
            this.totalHealth = this.totalHealth + raider.getHealth();
        }

        this.updateBossbar();
        this.setDirty(level);
        return true;''','''        set.add(raider);
        if (isRecruited && raider1 == null) { // MultiPaper - don't count health if the raider is already added
            this.totalHealth = this.totalHealth + raider.getHealth();
        }

        this.updateBossbar();
        this.setDirty(level);
        puregero.multipaper.externalserverprotocol.RaidJoinPacket.broadcastJoin(raider, this); // MultiPaper
        return true;''')
RS='M:world/entity/raid/Raids.java'
R(RS,'''    public @Nullable Raid get(int id) {
        return this.raidMap.get(id);
    }''','''    public @Nullable Raid get(int id) {
        return this.raidMap.get(id);
    }

    // MultiPaper start - Don't overlap multiple raids on the same chunk
    public java.util.Optional<Raid> getActiveRaid(ChunkPos chunkPos) {
        for (Raid raid : this.raidMap.values()) {
            if (!raid.isStopped() && ChunkPos.asLong(raid.getCenter()) == chunkPos.toLong()) {
                return java.util.Optional.of(raid);
            }
        }
        return java.util.Optional.empty();
    }

    public int multiPaperGetId(Raid raid) {
        for (Entry<Raid> entry : this.raidMap.int2ObjectEntrySet()) {
            if (entry.getValue() == raid) return entry.getIntKey();
        }
        return raid.idOrNegativeOne;
    }
    // MultiPaper end''')
R(RS,'''                    if (!raid.isStarted() && !this.raidMap.containsValue(raid)) {
                        this.raidMap.put(this.getUniqueId(), raid);
                        raid.idOrNegativeOne = this.nextId; // Paper - expose id of raids while method is kept around as deprecated for removal
                    }''','''                    if (!raid.isStarted() && !this.raidMap.containsValue(raid)) {
                        final int multiPaperId = this.getUniqueId(); // MultiPaper
                        this.raidMap.put(multiPaperId, raid);
                        raid.idOrNegativeOne = multiPaperId; // Paper - expose id of raids while method is kept around as deprecated for removal // MultiPaper - random ids
                        puregero.multipaper.externalserverprotocol.RaidUpdatePacket.broadcastUpdate(raid); // MultiPaper
                    }''')
R(RS,'''    private Raid getOrCreateRaid(ServerLevel level, BlockPos pos) {
        Raid raidAt = level.getRaidAt(pos);''','''    private Raid getOrCreateRaid(ServerLevel level, BlockPos pos) {
        // MultiPaper start - Don't overlap multiple raids on the same chunk
        java.util.Optional<Raid> optionalRaid = this.getActiveRaid(new ChunkPos(pos));
        if (optionalRaid.isPresent()) {
            return optionalRaid.get();
        }
        // MultiPaper end
        Raid raidAt = level.getRaidAt(pos);''')
R(RS,'''    private int getUniqueId() {
        return ++this.nextId;''','''    private int getUniqueId() {
        if (true) { int id; do { id = java.util.concurrent.ThreadLocalRandom.current().nextInt(); } while (id == 0 || id == -1 || this.raidMap.containsKey(id)); return id; } // MultiPaper - random ids so they don't need syncing across servers
        return ++this.nextId;''')
R(RS,'''            if (raid1.isActive() && d1 < d) {''','''            if (!raid1.isStopped() && d1 < d) { // MultiPaper - use !isStopped() instead of isActive()''')
