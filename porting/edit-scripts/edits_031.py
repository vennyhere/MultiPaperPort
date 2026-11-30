import sys; sys.path.insert(0,'tools'); from sub import *
R('M:server/level/ServerBossEvent.java','''    public ServerBossEvent(Component name, BossEvent.BossBarColor color, BossEvent.BossBarOverlay overlay) {''','''    // MultiPaper start - allow for a specified uuid
    public ServerBossEvent(java.util.UUID uuid, Component name, BossEvent.BossBarColor color, BossEvent.BossBarOverlay overlay) {
        super(uuid, name, color, overlay);
    }
    // MultiPaper end - allow for a specified uuid

    public ServerBossEvent(Component name, BossEvent.BossBarColor color, BossEvent.BossBarOverlay overlay) {''')
F='M:world/level/dimension/end/EndDragonFight.java'
R(F,'''    public final ServerBossEvent dragonEvent = (ServerBossEvent)new ServerBossEvent(
            DEFAULT_BOSS_EVENT_NAME,''','''    public final ServerBossEvent dragonEvent = (ServerBossEvent)new ServerBossEvent(
            UUID.fromString("479e9726-3019-4c90-8bef-0da73cb1ee85"), DEFAULT_BOSS_EVENT_NAME, // MultiPaper - add specific uuid so it matches on every server''')
R(F,'''    public EndDragonFight(ServerLevel level, long seed, EndDragonFight.Data data, BlockPos origin) {
        this.level = level;
        this.origin = origin;
        this.validPlayer = EntitySelector.ENTITY_STILL_ALIVE.and(EntitySelector.withinDistance(origin.getX(), 128 + origin.getY(), origin.getZ(), 192.0));
        this.needsStateScanning = data.needsStateScanning;''','''    private final long gatewaysSeed; // MultiPaper - add ender dragon fight syncing

    public EndDragonFight(ServerLevel level, long seed, EndDragonFight.Data data, BlockPos origin) {
        this.level = level;
        this.origin = origin;
        this.validPlayer = EntitySelector.ENTITY_STILL_ALIVE.and(EntitySelector.withinDistance(origin.getX(), 128 + origin.getY(), origin.getZ(), 192.0));
        this.gatewaysSeed = seed; // MultiPaper
        this.exitPortalPattern = BlockPatternBuilder.start()
            .aisle("       ", "       ", "       ", "   #   ", "       ", "       ", "       ")
            .aisle("       ", "       ", "       ", "   #   ", "       ", "       ", "       ")
            .aisle("       ", "       ", "       ", "   #   ", "       ", "       ", "       ")
            .aisle("  ###  ", " #   # ", "#     #", "#  #  #", "#     #", " #   # ", "  ###  ")
            .aisle("       ", "  ###  ", " ##### ", " ##### ", " ##### ", "  ###  ", "       ")
            .where('#', BlockInWorld.hasState(BlockPredicate.forBlock(Blocks.BEDROCK)))
            .build(); // MultiPaper - moved up
        this.load(data);
    }

    // MultiPaper start - add ender dragon fight syncing
    public void sendDataSync() {
        puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(new puregero.multipaper.externalserverprotocol.SetEndDragonFightDataPacket(this.level, this.saveData()));
    }

    public void load(EndDragonFight.Data data) {
        final long seed = this.gatewaysSeed;
        final ServerLevel level = this.level;
        // MultiPaper end - add ender dragon fight syncing
        this.needsStateScanning = data.needsStateScanning;''')
R(F,'''        this.portalLocation = data.exitPortalLocation.orElse(null);
        this.gateways.addAll(data.gateways.orElseGet(() -> {''','''        this.portalLocation = data.exitPortalLocation.orElse(null);
        this.gateways.clear(); // MultiPaper
        this.gateways.addAll(data.gateways.orElseGet(() -> {''')
R(F,'''            Util.shuffle(list, RandomSource.create(seed));
            return list;
        }));
        this.exitPortalPattern = BlockPatternBuilder.start()
            .aisle("       ", "       ", "       ", "   #   ", "       ", "       ", "       ")
            .aisle("       ", "       ", "       ", "   #   ", "       ", "       ", "       ")
            .aisle("       ", "       ", "       ", "   #   ", "       ", "       ", "       ")
            .aisle("  ###  ", " #   # ", "#     #", "#  #  #", "#     #", " #   # ", "  ###  ")
            .aisle("       ", "  ###  ", " ##### ", " ##### ", " ##### ", "  ###  ", "       ")
            .where('#', BlockInWorld.hasState(BlockPredicate.forBlock(Blocks.BEDROCK)))
            .build();
    }''','''            Util.shuffle(list, RandomSource.create(seed));
            return list;
        }));
    }''')
R(F,'''        if (!this.dragonEvent.getPlayers().isEmpty()) {
            this.level.getChunkSource().addTicketWithRadius(TicketType.DRAGON, new ChunkPos(0, 0), 9);''','''        if (!this.dragonEvent.getPlayers().isEmpty()) {
            if (this.dragonEvent.getPlayers().stream().anyMatch(puregero.multipaper.MultiPaper::isRealPlayer)) this.level.getChunkSource().addTicketWithRadius(TicketType.DRAGON, new ChunkPos(0, 0), 9); // MultiPaper - only request chunk ownership if we have a player there
            if (!puregero.multipaper.MultiPaper.isChunkLocal(this.level, BlockPos.ZERO)) return; // MultiPaper - only tick the dragon if we own the end island''')
R(F,'''        if (!this.previouslyKilled && this.dragonKilled) {
            this.dragonKilled = false;
        }
    }''','''        if (!this.previouslyKilled && this.dragonKilled) {
            this.dragonKilled = false;
        }

        this.sendDataSync(); // MultiPaper
    }''')
R(F,'''            LOGGER.debug("Haven't seen our dragon, but found another one to use.");
            this.dragonUUID = dragons.get(0).getUUID();''','''            LOGGER.debug("Haven't seen our dragon, but found another one to use.");
            this.dragonUUID = dragons.get(0).getUUID();
            this.sendDataSync(); // MultiPaper''')
R(F,'''            } else {
                this.respawnStage = state;
            }
        }
    }''','''            } else {
                this.respawnStage = state;
            }
            this.sendDataSync(); // MultiPaper
        }
    }''')
R(F,'''            this.previouslyKilled = true;
            this.dragonKilled = true;
        }
    }''','''            this.previouslyKilled = true;
            this.dragonKilled = true;
            this.sendDataSync(); // MultiPaper
        }
    }''')
R(F,'''            this.spawnNewGateway(new BlockPos(floor, 75, floor1));
        }''','''            this.spawnNewGateway(new BlockPos(floor, 75, floor1));
            this.sendDataSync(); // MultiPaper
        }''')
R(F,'''            this.dragonUUID = enderDragon.getUUID();
            this.resetSpikeCrystals(); // Paper - Reset ender crystals on dragon spawn''','''            this.dragonUUID = enderDragon.getUUID();
            this.resetSpikeCrystals(); // Paper - Reset ender crystals on dragon spawn
            this.sendDataSync(); // MultiPaper''')
R(F,'''            this.respawnTime = 0;
            this.resetSpikeCrystals();
            this.spawnExitPortal(true);
        } else {''','''            this.respawnTime = 0;
            this.resetSpikeCrystals();
            this.spawnExitPortal(true);
            this.sendDataSync(); // MultiPaper
        } else {''')
R(F,'''            this.spawnExitPortal(false);
            this.respawnCrystals = crystals;''','''            this.spawnExitPortal(false);
            this.respawnCrystals = crystals;
            this.sendDataSync(); // MultiPaper''')
