import sys; sys.path.insert(0,'tools'); from sub import *
M='M:server/Main.java'
R(M,'''            io.papermc.paper.plugin.PluginInitializerManager.load(optionSet); // Paper
            Bootstrap.bootStrap();''','''            // MultiPaper start
            puregero.multipaper.config.MultiPaperConfigurationLoader.init((File) optionSet.valueOf("multipaper-settings"));
            System.setProperty("multipaper.master-connection.my-name", puregero.multipaper.config.MultiPaperConfiguration.get().masterConnection.myName); // remember this property even after config reloads
            puregero.multipaper.MultiPaper.getConnection(); // start connection
            puregero.multipaper.MultiPaperFileSyncer.init();
            puregero.multipaper.config.MultiPaperConfigurationLoader.init((File) optionSet.valueOf("multipaper-settings")); // reload the config in case it was changed during the sync
            // MultiPaper end
            io.papermc.paper.plugin.PluginInitializerManager.load(optionSet); // Paper
            Bootstrap.bootStrap();''')
R('C:Main.java','''                // Purpur start - Purpur config files
                this.acceptsAll(asList("purpur", "purpur-settings"), "File for purpur settings")''','''                // MultiPaper start
                this.acceptsAll(asList("multipaper", "multipaper-settings"), "File for multipaper settings")
                    .withRequiredArg()
                    .ofType(File.class)
                    .defaultsTo(new File("multipaper.yml"))
                    .describedAs("Yml file");
                // MultiPaper end

                // Purpur start - Purpur config files
                this.acceptsAll(asList("purpur", "purpur-settings"), "File for purpur settings")''')
D='M:server/dedicated/DedicatedServer.java'
R(D,'''        bindAddress = new java.net.InetSocketAddress(inetAddress, this.getPort());''','''        bindAddress = new java.net.InetSocketAddress(inetAddress, this.getPort());
        puregero.multipaper.MultiPaper.setPort(this.getPort()); // MultiPaper''')
R(D,'''        this.server.loadPlugins();''','''        puregero.multipaper.MultiPaper.onStart(bindAddress); // MultiPaper
        this.server.loadPlugins();''')
R('M:server/dedicated/Settings.java','''    private String getOverride(String name, String value) {
''','''    private String getOverride(String name, String value) {
        // MultiPaper start - Allow properties to be set from the command line
        if (System.getProperty("properties." + name) != null) {
            return System.getProperty("properties." + name);
        }
        // MultiPaper end
''')
fp=path('M:server/commands/TimeCommand.java'); s=open(fp,encoding='utf-8',newline='').read()
old='''                serverLevel.setDayTime(serverLevel.getDayTime() + event.getSkipAmount());'''
assert s.count(old)==2
s=s.replace(old, old+'''
                puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(new puregero.multipaper.externalserverprotocol.TimeUpdatePacket(serverLevel, true)); // MultiPaper''')
open(fp,'w',encoding='utf-8',newline='').write(s)
R('M:server/ServerScoreboard.java','''    private void broadcastAll(Packet<?> packet) {
        for (ServerPlayer serverPlayer : this.server.getPlayerList().players) {
            if (serverPlayer.getBukkitEntity().getScoreboard().getHandle() == this) {
                serverPlayer.connection.send(packet);
            }
        }
    }''','''    private void broadcastAll(Packet<?> packet) {
        if (org.bukkit.Bukkit.getScoreboardManager() == null) return; // MultiPaper - Server hasn't started yet
        final boolean mainScoreboard = this == ((org.bukkit.craftbukkit.scoreboard.CraftScoreboard) org.bukkit.Bukkit.getScoreboardManager().getMainScoreboard()).getHandle(); // MultiPaper
        for (ServerPlayer serverPlayer : this.server.getPlayerList().players) {
            if (serverPlayer.getBukkitEntity().getScoreboard().getHandle() == this && !(mainScoreboard && puregero.multipaper.MultiPaper.isExternalPlayer(serverPlayer))) { // MultiPaper - external players get the scoreboard from their own server
                serverPlayer.connection.send(packet);
            }
        }

        // MultiPaper start - Only sync the main scoreboard for now
        if (mainScoreboard && puregero.multipaper.config.MultiPaperConfiguration.get().syncSettings.syncScoreboards && !puregero.multipaper.externalserverprotocol.ScoreboardUpdatePacket.updating) {
            if (packet instanceof net.minecraft.network.protocol.game.ClientboundSetObjectivePacket setObjectivePacket) {
                net.minecraft.world.scores.Objective objective = this.getObjective(setObjectivePacket.getObjectiveName());
                puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(new puregero.multipaper.externalserverprotocol.ScoreboardUpdatePacket(null, objective != null ? objective.getCriteria() : null, packet));
            } else {
                puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(new puregero.multipaper.externalserverprotocol.ScoreboardUpdatePacket(null, packet));
            }
        }
        // MultiPaper end
    }''')
G='M:server/level/ServerPlayerGameMode.java'
R(G,'''    public void destroyAndAck(BlockPos pos, int sequence, String message) {
''','''    public void destroyAndAck(BlockPos pos, int sequence, String message) {
        // MultiPaper start - destroy blocks on the chunk's server
        ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder newChunkHolder = puregero.multipaper.MultiPaper.getChunkHolder(this.level, pos);
        if (puregero.multipaper.MultiPaper.isChunkExternal(newChunkHolder)) {
            newChunkHolder.externalOwner.getConnection().send(new puregero.multipaper.externalserverprotocol.DestroyAndAckPacket(this.player, pos, sequence, message));
            this.player.destroyAndAckHandledByExternalServer = true;
            return;
        }
        // MultiPaper end
''')
R(G,'''    public boolean destroyBlock(BlockPos pos) {
''','''    public boolean destroyBlock(BlockPos pos) {
        // MultiPaper start - destroy blocks on the chunk's server
        ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder newChunkHolder = puregero.multipaper.MultiPaper.getChunkHolder(this.level, pos);
        if (puregero.multipaper.MultiPaper.isChunkExternal(newChunkHolder)) {
            newChunkHolder.externalOwner.getConnection().send(new puregero.multipaper.externalserverprotocol.DestroyBlockPacket(this.player, pos));
            return false;
        }
        // MultiPaper end
''')
H='M:server/network/ServerHandshakePacketListenerImpl.java'
R(H,'''    public void handleIntention(ClientIntentionPacket packet) {
''','''    public void handleIntention(ClientIntentionPacket packet) {
        // MultiPaper start - Check if this is a MultiPaper peer connection
        for (String part : packet.hostName().split("\\00")) {
            if (part.equals(puregero.multipaper.MultiPaper.getConnection().secret)) {
                this.server.getConnection().pending.remove(this.connection);
                this.server.getConnection().getConnections().remove(this.connection);
                new puregero.multipaper.ExternalServerConnection(this.connection.channel);
                return;
            }
        }
        // MultiPaper end
''')
R(H,'''                if ((split.length == 3 || split.length == 4) && (ServerHandshakePacketListenerImpl.BYPASS_HOSTCHECK || ServerHandshakePacketListenerImpl.HOST_PATTERN.matcher(split[1]).matches())) { // Paper - Add bypass host check''','''                if ((split.length == 2 || split.length == 3 || split.length == 4) && (ServerHandshakePacketListenerImpl.BYPASS_HOSTCHECK || ServerHandshakePacketListenerImpl.HOST_PATTERN.matcher(split[1]).matches())) { // Paper - Add bypass host check // MultiPaper - Allow for only ip-forwarding''')
R(H,'''                    this.connection.spoofedUUID = com.mojang.util.UndashedUuid.fromStringLenient( split[2] );''','''                    if (split.length > 2) // MultiPaper - Allow for only ip-forwarding
                    this.connection.spoofedUUID = com.mojang.util.UndashedUuid.fromStringLenient( split[2] );''')
R(H,'''            } else if ((split.length == 3 || split.length == 4) && (ServerHandshakePacketListenerImpl.HOST_PATTERN.matcher(split[1]).matches())) {''','''            } else if ((split.length == 2 || split.length == 3 || split.length == 4) && (ServerHandshakePacketListenerImpl.HOST_PATTERN.matcher(split[1]).matches())) { // MultiPaper - Allow for only ip-forwarding''')
