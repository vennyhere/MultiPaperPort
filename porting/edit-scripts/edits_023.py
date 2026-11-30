import sys; sys.path.insert(0,'tools'); from sub import *
F='M:server/network/ServerGamePacketListenerImpl.java'
P='puregero.multipaper.'
def ins_after_ensure(method_sig, line, ensure='        PacketUtils.ensureRunningOnSameThread(packet, this, this.player.level());\n'):
    R(F, method_sig + '\n' + ensure, method_sig + '\n' + ensure + line + '\n')
R(F,'    private int ackBlockChangesUpTo = -1;','    public int ackBlockChangesUpTo = -1; // MultiPaper - make public')
R(F,'    private final MessageSignatureCache messageSignatureCache = MessageSignatureCache.createDefault();','    public final MessageSignatureCache messageSignatureCache = MessageSignatureCache.createDefault(); // MultiPaper - make public')
R(F,'''            this.ackBlockChangesUpTo = Math.max(sequence, this.ackBlockChangesUpTo);''','''            this.ackBlockChangesUpTo = Math.max(sequence, this.ackBlockChangesUpTo);
            puregero.multipaper.MultiPaperAckBlockChangesHandler.onAckNeeded(this.player); // MultiPaper''')
# spam counters
R(F,'''        if (this.server.isPaused() || !this.tickPlayer()) {
            this.keepConnectionAlive();
            this.chatSpamThrottler.tick();
            this.dropSpamThrottler.tick();
            this.tabSpamThrottler.tick(); // Paper - configurable tab spam limits
            this.recipeSpamPackets.tick(); // Paper - auto recipe limit
            if (this.player.getLastActionTime() > 0L''','''        if (this.server.isPaused() || !this.tickPlayer()) {
            this.keepConnectionAlive();
            this.reduceSpamCounters(); // MultiPaper - moved to reduceSpamCounters()
            if (puregero.multipaper.MultiPaper.isRealPlayer(this.player) && this.player.getLastActionTime() > 0L // MultiPaper - Only kick local afk players''')
R(F,'''    private boolean tickPlayer() {''','''    // MultiPaper start - external players' spam counters are reduced by MultiPaper
    public void reduceSpamCounters() {
        this.chatSpamThrottler.tick();
        this.dropSpamThrottler.tick();
        this.tabSpamThrottler.tick(); // Paper - configurable tab spam limits
        this.recipeSpamPackets.tick(); // Paper - auto recipe limit
    }
    // MultiPaper end

    private boolean tickPlayer() {''')
ins_after_ensure('    public void handleAcceptTeleportPacket(ServerboundAcceptTeleportationPacket packet) {', '        puregero.multipaper.MultiPaperInventoryHandler.handleAcceptTeleport(this.player, packet); // MultiPaper')
ins_after_ensure('    public void handleRecipeBookChangeSettingsPacket(ServerboundRecipeBookChangeSettingsPacket packet) {', '        puregero.multipaper.MultiPaperInventoryHandler.handleContainerEvent(this.player, packet); // MultiPaper')
for sig in ['    public void handleRenameItem(ServerboundRenameItemPacket packet) {','    public void handleSetBeaconPacket(ServerboundSetBeaconPacket packet) {','    public void handleSelectTrade(ServerboundSelectTradePacket packet) {','    public void handleContainerClick(ServerboundContainerClickPacket packet) {','    public void handleContainerButtonClick(ServerboundContainerButtonClickPacket packet) {']:
    ins_after_ensure(sig, '        if (puregero.multipaper.MultiPaperInventoryHandler.handleContainerEvent(this.player, packet)) return; // MultiPaper')
R(F,'''    public void handleContainerClose(ServerboundContainerClosePacket packet, org.bukkit.event.inventory.InventoryCloseEvent.Reason reason) {
        // Paper end - Inventory close reason
        PacketUtils.ensureRunningOnSameThread(packet, this, this.player.level());
''','''    public void handleContainerClose(ServerboundContainerClosePacket packet, org.bukkit.event.inventory.InventoryCloseEvent.Reason reason) {
        // Paper end - Inventory close reason
        PacketUtils.ensureRunningOnSameThread(packet, this, this.player.level());
        if (puregero.multipaper.MultiPaperInventoryHandler.handleContainerEvent(this.player, packet)) return; // MultiPaper
''')
R(F,'''        // Paper end - auto recipe limit
        PacketUtils.ensureRunningOnSameThread(packet, this, this.player.level());
        this.player.resetLastActionTime();
        if (!this.player.isSpectator() && this.player.containerMenu.containerId == packet.containerId()) {''','''        // Paper end - auto recipe limit
        PacketUtils.ensureRunningOnSameThread(packet, this, this.player.level());
        if (puregero.multipaper.MultiPaperInventoryHandler.handleContainerEvent(this.player, packet)) return; // MultiPaper
        this.player.resetLastActionTime();
        if (!this.player.isSpectator() && this.player.containerMenu.containerId == packet.containerId()) {''')
R(F,'''    public void handleUseItemOn(ServerboundUseItemOnPacket packet) {
        PacketUtils.ensureRunningOnSameThread(packet, this, this.player.level());''','''    public void handleUseItemOn(ServerboundUseItemOnPacket packet) {
        if (puregero.multipaper.MultiPaperInventoryHandler.handleInteractEvent(this.player, packet)) return; // MultiPaper - send to external server if necessary
        PacketUtils.ensureRunningOnSameThread(packet, this, this.player.level());''')
R(F,'''    public void handleUseItem(ServerboundUseItemPacket packet) {
        PacketUtils.ensureRunningOnSameThread(packet, this, this.player.level());
        if (this.player.isImmobile()) return; // CraftBukkit
        if (!this.checkLimit(packet.timestamp)) return; // Spigot - check limit''','''    public void handleUseItem(ServerboundUseItemPacket packet) {
        PacketUtils.ensureRunningOnSameThread(packet, this, this.player.level());
        if (this.player.isImmobile()) return; // CraftBukkit
        if (!this.checkLimit(packet.timestamp)) return; // Spigot - check limit
        if (puregero.multipaper.MultiPaperInventoryHandler.handleUseItemEvent(this.player, packet)) return; // MultiPaper''')
R(F,'''                        this.send(new ClientboundBlockUpdatePacket(serverLevel, blockPos));
                        this.send(new ClientboundBlockUpdatePacket(serverLevel, blockPos.relative(direction)));''','''                        this.send(new ClientboundBlockUpdatePacket(serverLevel, blockPos));
                        this.send(new ClientboundBlockUpdatePacket(serverLevel, blockPos.relative(direction)));
                        // MultiPaper start - broadcast block change to other servers as they may be out of sync
                        serverLevel.getChunkSource().blockChanged(blockPos);
                        serverLevel.getChunkSource().blockChanged(blockPos.relative(direction));
                        // MultiPaper end''')
R(F,'''                    this.player.gameMode.handleBlockBreakAction(pos, action, packet.getDirection(), this.player.level().getMaxY(), packet.getSequence());
                    this.ackBlockChangesUpTo(packet.getSequence());''','''                    this.player.gameMode.handleBlockBreakAction(pos, action, packet.getDirection(), this.player.level().getMaxY(), packet.getSequence());
                    if (this.player.destroyAndAckHandledByExternalServer) this.player.destroyAndAckHandledByExternalServer = false; else // MultiPaper
                    this.ackBlockChangesUpTo(packet.getSequence());''')
R(F,'''            PlayerItemHeldEvent event = new PlayerItemHeldEvent(this.getCraftPlayer(), this.player.getInventory().getSelectedSlot(), packet.getSlot());
            this.cserver.getPluginManager().callEvent(event);''','''            PlayerItemHeldEvent event = new PlayerItemHeldEvent(this.getCraftPlayer(), this.player.getInventory().getSelectedSlot(), packet.getSlot());
            if (puregero.multipaper.MultiPaper.isRealPlayer(this.player)) this.cserver.getPluginManager().callEvent(event); // MultiPaper - only fire PlayerItemHeldEvent for local players''')
R(F,'''            this.player.getInventory().setSelectedSlot(packet.getSlot());
            this.player.resetLastActionTime();
            if (io.papermc.paper.configuration.GlobalConfiguration.get().unsupportedSettings.updateEquipmentOnPlayerActions) this.player.detectEquipmentUpdates(); // Paper - Force update attributes.''','''            this.player.getInventory().setSelectedSlot(packet.getSlot());
            this.player.resetLastActionTime();
            if (io.papermc.paper.configuration.GlobalConfiguration.get().unsupportedSettings.updateEquipmentOnPlayerActions) this.player.detectEquipmentUpdates(); // Paper - Force update attributes.
            if (puregero.multipaper.MultiPaper.isRealPlayer(this.player)) puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(this.player, new puregero.multipaper.externalserverprotocol.PlayerActionPacket(this.player, packet)); // MultiPaper
            else this.player.detectEquipmentUpdates(); // MultiPaper''')
R(F,'''    public void handleChatAck(ServerboundChatAckPacket packet) {
''','''    public void handleChatAck(ServerboundChatAckPacket packet) {
        if (puregero.multipaper.MultiPaper.isRealPlayer(this.player)) puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(this.player, new puregero.multipaper.externalserverprotocol.PlayerActionPacket(this.player, packet)); // MultiPaper
''')
R(F,'''            this.player.setShiftKeyDown(packet.isUsingSecondaryAction());
            if (target != null) {''','''            this.player.setShiftKeyDown(packet.isUsingSecondaryAction());
            if (target != null) {
                if (puregero.multipaper.MultiPaperEntityInteractHandler.handleEntityInteract(this.player, target, packet)) return; // MultiPaper
''')
R(F,'''    public void handleSignUpdate(ServerboundSignUpdatePacket packet) {
''','''    public void handleSignUpdate(ServerboundSignUpdatePacket packet) {
        if (puregero.multipaper.MultiPaperSignHandler.handleSignUpdate(this.player, packet)) return; // MultiPaper
''')
ins_after_ensure('    public void handlePlayerAbilities(ServerboundPlayerAbilitiesPacket packet) {', '        puregero.multipaper.MultiPaperPlayerHandler.handlePlayerAbilities(this.player, packet); // MultiPaper')
R(F,'''        boolean isModelPartShown = this.player.isModelPartShown(PlayerModelPart.HAT);
        this.player.updateOptions(packet.information());''','''        boolean isModelPartShown = this.player.isModelPartShown(PlayerModelPart.HAT);
        puregero.multipaper.MultiPaperPlayerHandler.handleClientInformation(this.player, packet); // MultiPaper
        this.player.updateOptions(packet.information());''')
R(F,'''                            new ClientboundPlayerInfoUpdatePacket(EnumSet.of(ClientboundPlayerInfoUpdatePacket.Action.INITIALIZE_CHAT), List.of(this.player)), this.player // Paper - Use single player info update packet on join
                        );''','''                            new ClientboundPlayerInfoUpdatePacket(EnumSet.of(ClientboundPlayerInfoUpdatePacket.Action.INITIALIZE_CHAT), List.of(this.player)), this.player // Paper - Use single player info update packet on join
                        );
                    puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(new puregero.multipaper.externalserverprotocol.SetPlayerChatStatePacket(this.player.getUUID(), chatSession)); // MultiPaper''')
R(F,'''        if ((quitMessage != null) && !quitMessage.equals(net.kyori.adventure.text.Component.empty())) {
            this.server.getPlayerList().broadcastSystemMessage(PaperAdventure.asVanilla(quitMessage), false);''','''        if ((quitMessage != null) && !quitMessage.equals(net.kyori.adventure.text.Component.empty()) && puregero.multipaper.MultiPaper.isRealPlayer(this.player)) { // MultiPaper - Only run for real players
            this.server.getPlayerList().broadcastSystemMessage(PaperAdventure.asVanilla(quitMessage), false);''')
# pending messages
R(F,'''        MessageSignature messageSignature = chatMessage.signature();
        if (messageSignature != null) {
            this.messageSignatureCache.push(chatMessage.signedBody(), chatMessage.signature());
            int i;
            synchronized (this.lastSeenMessages) {
                this.lastSeenMessages.addPending(messageSignature);
                i = this.lastSeenMessages.trackedMessagesCount();
            }

            if (i > 4096) {
                this.disconnectAsync(Component.translatable("multiplayer.disconnect.too_many_pending_chats"), org.bukkit.event.player.PlayerKickEvent.Cause.TOO_MANY_PENDING_CHATS); // Paper - kick event cause & add proper async disconnect
            }
        }
        }''','''        this.addPendingMessage(chatMessage, false); // MultiPaper - moved to addPendingMessage
        }''')
R(F,'''    public void sendPlayerChatMessage(PlayerChatMessage chatMessage, ChatType.Bound boundChatType) {''','''    // MultiPaper start - split out so external servers can mirror pending messages
    public void addPendingMessage(PlayerChatMessage chatMessage, boolean dontBroadcast) {
        MessageSignature messageSignature = chatMessage.signature();
        if (messageSignature != null) {
            synchronized (this.messageSignatureCache) {
            this.messageSignatureCache.push(chatMessage.signedBody(), chatMessage.signature());
            }
            int i;
            synchronized (this.lastSeenMessages) {
                this.lastSeenMessages.addPending(messageSignature);
                i = this.lastSeenMessages.trackedMessagesCount();
            }

            if (i > 4096) {
                this.disconnectAsync(Component.translatable("multiplayer.disconnect.too_many_pending_chats"), org.bukkit.event.player.PlayerKickEvent.Cause.TOO_MANY_PENDING_CHATS); // Paper - kick event cause & add proper async disconnect
            }

            if (!dontBroadcast) puregero.multipaper.externalserverprotocol.AddPendingMessagePacket.broadcastAddMessage(chatMessage, this.player.getUUID());
        }
    }
    // MultiPaper end

    public void sendPlayerChatMessage(PlayerChatMessage chatMessage, ChatType.Bound boundChatType) {''')
