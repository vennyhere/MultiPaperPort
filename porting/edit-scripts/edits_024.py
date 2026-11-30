import sys; sys.path.insert(0,'tools'); from sub import *
F='M:server/players/PlayerList.java'
R(F,'''    public final List<ServerPlayer> players = new java.util.concurrent.CopyOnWriteArrayList(); // CraftBukkit - ArrayList -> CopyOnWriteArrayList: Iterator safety''','''    public final List<ServerPlayer> players = new java.util.concurrent.CopyOnWriteArrayList(); // CraftBukkit - ArrayList -> CopyOnWriteArrayList: Iterator safety
    public final List<ServerPlayer> localPlayers = new java.util.concurrent.CopyOnWriteArrayList<>(); // MultiPaper''')
R(F,'''    private int sendAllPlayerInfoIn;''','''    private int sendAllPlayerInfoIn;
    private int broadcastStartIndex = 0; // MultiPaper''')
# placeNewPlayer
R(F,'''        // player.connection.send(ClientboundPlayerInfoUpdatePacket.createPlayerInitializing(this.players)); // CraftBukkit - replaced with loop below
        this.players.add(player);''','''        // player.connection.send(ClientboundPlayerInfoUpdatePacket.createPlayerInitializing(this.players)); // CraftBukkit - replaced with loop below
        this.players.add(player);
        if (!(player instanceof puregero.multipaper.ExternalPlayer)) this.localPlayers.add(player); // MultiPaper''')
R(F,'''        // CraftBukkit start - sendAll above replaced with this loop
        ClientboundPlayerInfoUpdatePacket packet = ClientboundPlayerInfoUpdatePacket.createPlayerInitializing(List.of(player)); // Paper - Add Listing API for Player''','''        puregero.multipaper.MultiPaper.onPlayerJoin(player); // MultiPaper

        // CraftBukkit start - sendAll above replaced with this loop
        ClientboundPlayerInfoUpdatePacket packet = ClientboundPlayerInfoUpdatePacket.createPlayerInitializing(List.of(player)); // Paper - Add Listing API for Player''')
R(F,'''    protected void save(ServerPlayer player) {
        if (!player.getBukkitEntity().isPersistent()) return; // CraftBukkit''','''    protected void save(ServerPlayer player) {
        if (!player.getBukkitEntity().isPersistent()) return; // CraftBukkit
        if (puregero.multipaper.MultiPaper.isExternalPlayer(player)) return; // MultiPaper''')
R(F,'''        player.getAdvancements().stopListening();
        this.players.remove(player);''','''        player.getAdvancements().stopListening();
        this.players.remove(player);
        this.localPlayers.remove(player); // MultiPaper''')
R(F,'''        this.cserver.getScoreboardManager().removePlayer(player.getBukkitEntity());
        // CraftBukkit end
        return playerQuitEvent.quitMessage(); // Paper - Adventure''','''        this.cserver.getScoreboardManager().removePlayer(player.getBukkitEntity());
        // CraftBukkit end

        puregero.multipaper.MultiPaper.onPlayerDisconnect(player); // MultiPaper

        return playerQuitEvent.quitMessage(); // Paper - Adventure''')
R(F,'''        for (ServerPlayer serverPlayer : this.players) {
            if (serverPlayer.getUUID().equals(profileId) || (io.papermc.paper.configuration.GlobalConfiguration.get().proxies.isProxyOnlineMode() && serverPlayer.getGameProfile().name().equalsIgnoreCase(profile.name()))) { // Paper - validate usernames
                set.add(serverPlayer);''','''        for (ServerPlayer serverPlayer : this.players) {
            if (serverPlayer.getUUID().equals(profileId) || (io.papermc.paper.configuration.GlobalConfiguration.get().proxies.isProxyOnlineMode() && serverPlayer.getGameProfile().name().equalsIgnoreCase(profile.name()))) { // Paper - validate usernames
                if (puregero.multipaper.MultiPaper.isExternalPlayer(serverPlayer)) continue; // MultiPaper - external players are handled by the master's login check
                set.add(serverPlayer);''')
R(F,'''    public ServerPlayer respawn(ServerPlayer player, boolean keepInventory, Entity.RemovalReason reason, org.bukkit.event.player.PlayerRespawnEvent.RespawnReason respawnReason) {
''','''    public ServerPlayer respawn(ServerPlayer player, boolean keepInventory, Entity.RemovalReason reason, org.bukkit.event.player.PlayerRespawnEvent.RespawnReason respawnReason) {
        // MultiPaper start - external players respawn on their own server
        if (puregero.multipaper.MultiPaper.isExternalPlayer(player)) {
            ((puregero.multipaper.ExternalPlayer) player).externalServerConnection.send(new puregero.multipaper.externalserverprotocol.PlayerRespawnPacket(player, keepInventory, reason, respawnReason));
            return player;
        }
        // MultiPaper end
''')
R(F,'''        Level fromLevel = player.level();
        // Paper end - respawn event
        this.players.remove(player);''','''        Level fromLevel = player.level();
        // Paper end - respawn event
        this.players.remove(player);
        this.localPlayers.remove(player); // MultiPaper''')
R(F,'''        level.addRespawnedPlayer(serverPlayer);
        this.players.add(serverPlayer);''','''        level.addRespawnedPlayer(serverPlayer);
        this.players.add(serverPlayer);
        if (!(serverPlayer instanceof puregero.multipaper.ExternalPlayer)) this.localPlayers.add(serverPlayer); // MultiPaper''')
R(F,'''        // Paper end

        return serverPlayer;
    }

    public void sendActivePlayerEffects(ServerPlayer player) {''','''        // Paper end

        // MultiPaper start
        final ServerLevel multiPaperDestination = level;
        java.util.List<puregero.multipaper.ExternalServerConnection> serversToCreatePlayerOn = new java.util.ArrayList<>();
        puregero.multipaper.MultiPaper.forEachExternalServer(externalServer -> {
            if (externalServer.getConnection() != null && externalServer.getConnection().isOpen()) {
                boolean subscribedToSource = externalServer.getConnection().subscribedWorlds.contains(fromLevel.getWorld().getName());
                boolean subscribedToDestination = externalServer.getConnection().subscribedWorlds.contains(multiPaperDestination.getWorld().getName());

                if (subscribedToSource && subscribedToDestination) {
                    externalServer.getConnection().send(new puregero.multipaper.externalserverprotocol.PlayerChangeDimensionPacket(serverPlayer, !keepInventory));
                    externalServer.getConnection().send(new puregero.multipaper.externalserverprotocol.EntityUpdatePacket(serverPlayer, new net.minecraft.network.protocol.game.ClientboundSetEntityDataPacket(serverPlayer.getId(), serverPlayer.getEntityData().getNonDefaultValues() == null ? java.util.List.of() : serverPlayer.getEntityData().getNonDefaultValues())));
                } else if (subscribedToDestination) {
                    serversToCreatePlayerOn.add(externalServer.getConnection());
                } else if (subscribedToSource) {
                    externalServer.getConnection().send(new puregero.multipaper.externalserverprotocol.PlayerRemovePacket(serverPlayer));
                }
            }
        });
        puregero.multipaper.externalserverprotocol.PlayerCreatePacket.sendPlayer(serverPlayer, serversToCreatePlayerOn.toArray(puregero.multipaper.ExternalServerConnection[]::new));
        // MultiPaper end

        return serverPlayer;
    }

    // MultiPaper start - Add player manually
    public void addPlayer(ServerPlayer player) {
        this.players.add(player);
        this.playersByUUID.put(player.getUUID(), player);
        this.playersByName.put(player.getScoreboardName().toLowerCase(java.util.Locale.ROOT), player);
    }

    public void removePlayer(ServerPlayer player) {
        this.players.remove(player);
        this.playersByUUID.remove(player.getUUID());
        this.playersByName.remove(player.getScoreboardName().toLowerCase(java.util.Locale.ROOT));
    }
    // MultiPaper end

    public void sendActivePlayerEffects(ServerPlayer player) {''')
R(F,'''                target.connection.send(new ClientboundPlayerInfoUpdatePacket(EnumSet.of(ClientboundPlayerInfoUpdatePacket.Action.UPDATE_LATENCY), com.google.common.collect.Collections2.filter(this.players, t -> target.getBukkitEntity().canSee(t.getBukkitEntity()))));''','''                target.connection.send(new ClientboundPlayerInfoUpdatePacket(EnumSet.of(ClientboundPlayerInfoUpdatePacket.Action.UPDATE_LATENCY), com.google.common.collect.Collections2.filter(this.localPlayers, t -> target.getBukkitEntity().canSee(t.getBukkitEntity())))); // MultiPaper - only send latency updates for local players''')
R(F,'''    public void broadcast(@Nullable Player except, double x, double y, double z, double radius, ResourceKey<Level> dimension, Packet<?> packet) {
        for (int i = 0; i < this.players.size(); i++) {
            ServerPlayer serverPlayer = this.players.get(i);''','''    public void broadcast(@Nullable Player except, double x, double y, double z, double radius, ResourceKey<Level> dimension, Packet<?> packet) {
        final boolean shouldReduceBroadcast = this.shouldReduceBroadcast(packet); // MultiPaper - reduce footsteps
        this.broadcastStartIndex++; // MultiPaper - add randomness to broadcast order
        if (this.broadcastStartIndex < 0) this.broadcastStartIndex = 0; // MultiPaper - add randomness to broadcast order
        int count = 0; // MultiPaper - reduce footsteps
        final int playerCount = this.players.size(); // MultiPaper
        for (int i = 0; i < playerCount; i++) {
            ServerPlayer serverPlayer; try { serverPlayer = this.players.get((i + this.broadcastStartIndex) % playerCount); } catch (IndexOutOfBoundsException e) { break; } // MultiPaper - add randomness to broadcast order''')
R(F,'''                if (d * d + d1 * d1 + d2 * d2 < radius * radius) {
                    serverPlayer.connection.send(packet);
                }
            }
        }
    }''','''                if (d * d + d1 * d1 + d2 * d2 < radius * radius) {
                    serverPlayer.connection.send(packet);
                    if (shouldReduceBroadcast && ++count >= puregero.multipaper.config.MultiPaperConfiguration.get().optimizations.maxFootstepPacketsSentPerPlayer) break; // MultiPaper - reduce footsteps
                }
            }
        }
    }

    // MultiPaper start - reduce footsteps being sent
    private boolean shouldReduceBroadcast(Packet<?> packet) {
        return puregero.multipaper.config.MultiPaperConfiguration.get().optimizations.maxFootstepPacketsSentPerPlayer >= 0
                && packet instanceof net.minecraft.network.protocol.game.ClientboundSoundPacket soundPacket
                && this.isFootstepSound(soundPacket.getSound().value());
    }

    private final Set<net.minecraft.sounds.SoundEvent> footstepSounds = java.util.concurrent.ConcurrentHashMap.newKeySet();
    private boolean isFootstepSound(net.minecraft.sounds.SoundEvent value) {
        if (this.footstepSounds.isEmpty()) {
            for (java.util.Map.Entry<ResourceKey<net.minecraft.sounds.SoundEvent>, net.minecraft.sounds.SoundEvent> entry : net.minecraft.core.registries.BuiltInRegistries.SOUND_EVENT.entrySet()) {
                String path = entry.getKey().identifier().getPath();
                if (path.contains("swim") || path.contains("step")) {
                    this.footstepSounds.add(entry.getValue());
                }
            }
        }

        return this.footstepSounds.contains(value);
    }
    // MultiPaper end - reduce footsteps being sent''')
R(F,'''        for (int i = 0; i < this.players.size(); i++) {
            final ServerPlayer player = this.players.get(i);
            if (interval == -1 || now - player.lastSave >= interval) {''','''        for (int i = 0; i < this.localPlayers.size(); i++) { // MultiPaper - only save local players
            final ServerPlayer player = this.localPlayers.get(i); // MultiPaper - only save local players
            if (interval == -1 || now - player.lastSave >= interval) {''')
R(F,'''        final boolean shouldKick = this.players.size() >= this.getMaxPlayers() && !(''','''        final boolean shouldKick = (puregero.multipaper.config.MultiPaperConfiguration.get().syncSettings.useLocalPlayerCountForServerIsFullKick ? this.localPlayers.size() : this.players.size()) >= this.getMaxPlayers() && !( // MultiPaper - useLocalPlayerCountForServerIsFullKick''')
R('M:server/dedicated/DedicatedServer.java','''        new com.destroystokyo.paper.event.server.WhitelistToggleEvent(usingWhitelist).callEvent(); // Paper - WhitelistToggleEvent''','''        new com.destroystokyo.paper.event.server.WhitelistToggleEvent(usingWhitelist).callEvent(); // Paper - WhitelistToggleEvent
        if (!puregero.multipaper.externalserverprotocol.WhitelistTogglePacket.updatingWhitelistToggle) puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(new puregero.multipaper.externalserverprotocol.WhitelistTogglePacket(usingWhitelist)); // MultiPaper''')
# Login registration with the master
PS='M:server/network/config/PrepareSpawnTask.java'
R(PS,'''    public void start(Consumer<Packet<?>> task) {
        try (ProblemReporter.ScopedCollector scopedCollector = new ProblemReporter.ScopedCollector(LOGGER)) {''','''    public void start(Consumer<Packet<?>> task) {
        // MultiPaper start - register the player with the master before loading their data, so only one server has them
        if (!puregero.multipaper.MultiPaper.sendPlayerConnect(this.nameAndId.id()).join()) {
            this.listener.disconnect(net.minecraft.network.chat.Component.literal("You are already logged into another server."));
            return;
        }
        this.listener.connection.multiPaperRegisteredUuid = this.nameAndId.id();
        if (!this.listener.connection.isConnected()) {
            puregero.multipaper.MultiPaper.sendPlayerDisconnect(this.nameAndId.id());
            this.listener.connection.multiPaperRegisteredUuid = null;
            return;
        }
        // MultiPaper end
        try (ProblemReporter.ScopedCollector scopedCollector = new ProblemReporter.ScopedCollector(LOGGER)) {''')
R(PS,'''                serverPlayer.snapTo(this.spawnPosition, this.spawnAngle.x, this.spawnAngle.y);
                PrepareSpawnTask.this.server.getPlayerList().placeNewPlayer(connection, serverPlayer, cookie);''','''                serverPlayer.snapTo(this.spawnPosition, this.spawnAngle.x, this.spawnAngle.y);
                serverPlayer.hasRegisteredOnMaster = connection.multiPaperRegisteredUuid != null; // MultiPaper
                PrepareSpawnTask.this.server.getPlayerList().placeNewPlayer(connection, serverPlayer, cookie);''')
C='M:network/Connection.java'
R(C,'''    public void disconnect(DisconnectionDetails disconnectionDetails) {''','''    public java.util.@Nullable UUID multiPaperRegisteredUuid; // MultiPaper - player registered with the master for this connection

    public void disconnect(DisconnectionDetails disconnectionDetails) {
        // MultiPaper start - tell the master the player has left this server
        final java.util.UUID multiPaperUuid = this.multiPaperRegisteredUuid;
        if (multiPaperUuid != null) {
            this.multiPaperRegisteredUuid = null;
            puregero.multipaper.MultiPaper.sendPlayerDisconnect(multiPaperUuid);
        }
        // MultiPaper end''')
