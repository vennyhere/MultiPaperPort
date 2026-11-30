import sys; sys.path.insert(0,'tools'); from sub import *
F='M:server/level/ServerEntity.java'
R(F,'    private final int updateInterval;','    public final int updateInterval; // MultiPaper - make public')
R(F,'    private int teleportDelay;','    public int teleportDelay; // MultiPaper - make public')
R(F,'''    private @Nullable List<SynchedEntityData.DataValue<?>> trackedDataValues;''','''    private @Nullable List<SynchedEntityData.DataValue<?>> trackedDataValues;
    public int lastChangesSent; // MultiPaper''')
R(F,'''            this.lastPassengers = passengers;
        }
''','''            this.lastPassengers = passengers;
        }

        // MultiPaper start - Entities in vehicles glitch out when crossing borders, this forces them to sync
        if (!passengers.isEmpty()) {
            for (Entity passenger : passengers) {
                if (passenger.position().distanceToSqr(this.entity.position()) > 16) {
                    passenger.setPosRaw(this.entity.getX(), this.entity.getY(), this.entity.getZ());
                }
            }
        }
        // MultiPaper end
''')
R(F,'''        if (this.forceStateResync || this.tickCount % this.updateInterval == 0 || this.entity.needsSync || this.entity.getEntityData().isDirty()) {''','''        if (this.forceStateResync || this.tickCount % this.updateInterval == 0 || this.entity.needsSync || this.entity.getEntityData().isDirty() || this.entity.sendChangesThisTick) { // MultiPaper''')
R(F,'''            if (this.entity.isPassenger()) {''','''            if (!(this.entity instanceof ServerPlayer) && this.entity.isPassenger()) { // MultiPaper - Force full position update for players''')
R(F,'''                    || this.teleportDelay > 400
''','''                    || this.teleportDelay > (this.entity instanceof ServerPlayer ? 60 : 400) // MultiPaper - Increase teleport sync frequency for players
''')
R(F,'''        this.entity.stopSeenByPlayer(player);
        player.connection.send(new ClientboundRemoveEntitiesPacket(this.entity.getId()));''','''        this.entity.stopSeenByPlayer(player);
        if (puregero.multipaper.MultiPaper.isRealPlayer(player)) // MultiPaper - Don't send to external players
        player.connection.send(new ClientboundRemoveEntitiesPacket(this.entity.getId()));''')
R(F,'''        List<Packet<? super ClientGamePacketListener>> list = new ArrayList<>();
        this.sendPairingData(player, list::add);
        player.connection.send(new ClientboundBundlePacket(list));
        this.entity.startSeenByPlayer(player);''','''        List<Packet<? super ClientGamePacketListener>> list = new ArrayList<>();
        if (puregero.multipaper.MultiPaper.isRealPlayer(player)) { // MultiPaper - Don't send to external players
        this.sendPairingData(player, list::add);
        player.connection.send(new ClientboundBundlePacket(list));
        } // MultiPaper - Don't send to external players
        this.entity.startSeenByPlayer(player);''')
