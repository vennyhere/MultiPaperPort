import sys; sys.path.insert(0,'tools'); from sub import *
R('M:server/level/ChunkMap.java','''        public void sendToTrackingPlayersAndSelf(Packet<? super ClientGamePacketListener> packet) {
            this.sendToTrackingPlayers(packet);
            if (this.entity instanceof ServerPlayer serverPlayer) {''','''        public void sendToTrackingPlayersAndSelf(Packet<? super ClientGamePacketListener> packet) {
            this.sendToTrackingPlayers(packet);
            if (this.entity instanceof ServerPlayer serverPlayer && puregero.multipaper.MultiPaper.isRealPlayer(serverPlayer)) { // MultiPaper - only send to real player''')
R('M:server/network/ServerCommonPacketListenerImpl.java','''            if (this.cserver.getServer().isRunning()) {
                this.cserver.getPluginManager().callEvent(event);
            }''','''            // MultiPaper start - don't run kick event for external disconnects
            final Component kickReason = disconnectionDetails.reason();
            boolean shouldKick = kickReason != puregero.multipaper.externalserverprotocol.PlayerRemovePacket.EXTERNAL_DISCONNECT_COMPONENT && !(kickReason == puregero.multipaper.externalserverprotocol.PlayerRemovePacket.LOGGED_IN_FROM_ANOTHER_LOCATION && player instanceof puregero.multipaper.ExternalPlayer);
            if (this.cserver.getServer().isRunning() && shouldKick) {
            // MultiPaper end - don't run kick event for external disconnects
                this.cserver.getPluginManager().callEvent(event);
            }''')
R('M:server/players/PlayerList.java','''        this.cserver.getPluginManager().callEvent(playerQuitEvent);''','''        if (puregero.multipaper.MultiPaper.isRealPlayer(player)) this.cserver.getPluginManager().callEvent(playerQuitEvent); // MultiPaper - don't run for external players''')
R('M:server/players/PlayerList.java','''        if (this.server.isSameThread()) player.doTick(); // SPIGOT-924''','''        if (this.server.isSameThread() && puregero.multipaper.MultiPaper.isRealPlayer(player)) player.doTick(); // SPIGOT-924 // MultiPaper - don't run for external players''')
R('M:server/level/ServerPlayer.java','    private int containerUpdateDelay; // Paper','    public int containerUpdateDelay; // Paper // MultiPaper - make public')
