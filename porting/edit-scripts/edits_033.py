import sys; sys.path.insert(0,'tools'); from sub import *
H='M:world/level/block/entity/HopperBlockEntity.java'
R(H,'''                    hopper.setItem(i, origItemStack);
                    destination.setChanged();
                    return true;''','''                    hopper.setItem(i, origItemStack);
                    hopper.setChanged(); // destination.setChanged(); // MultiPaper - redundant to have destination, handled in addItem, changed to hopper
                    return true;''')
R(H,'''        final ItemStack remainingItem = addItem(container, hopper, movedItem, null);
        final int remainingItemCount = remainingItem.getCount();''','''        // MultiPaper start - logic for pulling from double chests that span multiple servers
        if (container instanceof net.minecraft.world.CompoundContainer compoundContainer) {
            BlockEntity primaryChest = puregero.multipaper.MultiPaperContainerHandler.getPrimaryChest(compoundContainer);
            ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder newChunkHolder = puregero.multipaper.MultiPaper.getChunkHolder((net.minecraft.server.level.ServerLevel) primaryChest.getLevel(), primaryChest.getBlockPos());
            if (puregero.multipaper.MultiPaper.isChunkExternal(newChunkHolder)) {
                newChunkHolder.externalOwner.getConnection().send(new puregero.multipaper.externalserverprotocol.PullItemFromContainerPacket(primaryChest, i, origItemStack, hopper));
                if (level.paperConfig().hopper.cooldownWhenFull) {
                    cooldownHopper(hopper);
                }
                return true;
            }
        }
        // MultiPaper end

        final ItemStack remainingItem = addItem(container, hopper, movedItem, null);
        final int remainingItemCount = remainingItem.getCount();''')
R(H,'''    private static ItemStack tryMoveInItem(@Nullable Container source, Container destination, ItemStack stack, int slot, @Nullable Direction direction) {
        ItemStack item = destination.getItem(slot);''','''    private static ItemStack tryMoveInItem(@Nullable Container source, Container destination, ItemStack stack, int slot, @Nullable Direction direction) {
        ItemStack item = destination.getItem(slot);
        final int startingStackSize = item.getCount(); // MultiPaper''')
R(H,'''                    hopperBlockEntity.setCooldown(hopperBlockEntity.level.spigotConfig.hopperTransfer - min); // Spigot
                }

                destination.setChanged();''','''                    hopperBlockEntity.setCooldown(hopperBlockEntity.level.spigotConfig.hopperTransfer - min); // Spigot
                }

                if (!puregero.multipaper.MultiPaperContainerHandler.increaseItemExternal(destination, slot, destination.getItem(slot), destination.getItem(slot).getCount() - startingStackSize)) // MultiPaper - don't change external containers
                destination.setChanged();''')
R(H,'''        Container sourceContainer = getSourceContainer(level, hopper, blockPos, blockState);
        if (sourceContainer != null) {''','''        Container sourceContainer = getSourceContainer(level, hopper, blockPos, blockState);
        // MultiPaper start - don't suck from external minecarts, boats and containers
        if (sourceContainer != null
                && !(sourceContainer instanceof net.minecraft.world.entity.Entity entity && puregero.multipaper.MultiPaperEntityInteractHandler.getOwner(entity) != null)
                && !(sourceContainer instanceof net.minecraft.world.CompoundContainer compoundContainer && !puregero.multipaper.MultiPaper.isChunkLocal(level.getChunkIfLoaded(puregero.multipaper.MultiPaperContainerHandler.getPrimaryChest(compoundContainer).getBlockPos())))
                && !(sourceContainer instanceof BlockEntity blockEntity && !puregero.multipaper.MultiPaper.isChunkLocal(level.getChunkIfLoaded(blockEntity.getBlockPos())))) {
        // MultiPaper end''')
B='M:world/level/block/entity/BeaconBlockEntity.java'
R(B,'''                case 2:
                    BeaconBlockEntity.this.secondaryPower = BeaconBlockEntity.filterEffect(BeaconMenu.decodeEffect(value));
            }''','''                case 2:
                    BeaconBlockEntity.this.secondaryPower = BeaconBlockEntity.filterEffect(BeaconMenu.decodeEffect(value));
            }
            BeaconBlockEntity.this.setChanged(); // MultiPaper - send this block entity to other servers''')
R(B,'''        if (this.levels > 0 && !this.beamSections.isEmpty()) {
        playSound(this.level, this.worldPosition, SoundEvents.BEACON_DEACTIVATE);''','''        if (this.levels > 0 && !this.beamSections.isEmpty()) {
        if (this.level.getChunkIfLoaded(this.getBlockPos()) != null && this.level.getChunkIfLoaded(this.getBlockPos()).loaded) // MultiPaper - Only play beacon deactivate sound if we aren't unloading the chunk
        playSound(this.level, this.worldPosition, SoundEvents.BEACON_DEACTIVATE);''')
S='M:world/level/block/state/BlockBehaviour.java'
R(S,'''        public InteractionResult useItemOn(ItemStack stack, Level level, Player player, InteractionHand hand, BlockHitResult hitResult) {
            return this.getBlock().useItemOn(stack, this.asState(), level, hitResult.getBlockPos(), player, hand, hitResult);
        }

        public InteractionResult useWithoutItem(Level level, Player player, BlockHitResult hitResult) {
            return this.getBlock().useWithoutItem(this.asState(), level, hitResult.getBlockPos(), player, hitResult);
        }''','''        public InteractionResult useItemOn(ItemStack stack, Level level, Player player, InteractionHand hand, BlockHitResult hitResult) {
            final InteractionResult multiPaperResult = this.multiPaperRedirectUse(level, player, hitResult); if (multiPaperResult != null) return multiPaperResult; // MultiPaper
            return this.getBlock().useItemOn(stack, this.asState(), level, hitResult.getBlockPos(), player, hand, hitResult);
        }

        public InteractionResult useWithoutItem(Level level, Player player, BlockHitResult hitResult) {
            final InteractionResult multiPaperResult = this.multiPaperRedirectUse(level, player, hitResult); if (multiPaperResult != null) return multiPaperResult; // MultiPaper
            return this.getBlock().useWithoutItem(this.asState(), level, hitResult.getBlockPos(), player, hitResult);
        }

        // MultiPaper start
        private @org.jspecify.annotations.Nullable InteractionResult multiPaperRedirectUse(Level level, Player player, BlockHitResult hit) {
            if (!(level instanceof net.minecraft.server.level.ServerLevel serverLevel)) return null;
            final Block block = this.getBlock();
            // Open these menus on the player's server
            if (player instanceof puregero.multipaper.ExternalPlayer externalPlayer && (
                    block instanceof net.minecraft.world.level.block.CraftingTableBlock ||
                    block instanceof net.minecraft.world.level.block.EnchantingTableBlock ||
                    block instanceof net.minecraft.world.level.block.EnderChestBlock ||
                    block instanceof net.minecraft.world.level.block.AnvilBlock ||
                    block instanceof net.minecraft.world.level.block.LoomBlock ||
                    block instanceof net.minecraft.world.level.block.FletchingTableBlock ||
                    block instanceof net.minecraft.world.level.block.CartographyTableBlock ||
                    block instanceof net.minecraft.world.level.block.GrindstoneBlock ||
                    block instanceof net.minecraft.world.level.block.SmithingTableBlock ||
                    block instanceof net.minecraft.world.level.block.StonecutterBlock ||
                    block instanceof net.minecraft.world.level.block.CrafterBlock && false ||
                    (block instanceof net.minecraft.world.level.block.BedBlock && !this.asState().getValue(net.minecraft.world.level.block.BedBlock.OCCUPIED)) // If it's occupied, we kick the villager out of the bed on the block's server
            )) {
                externalPlayer.externalServerConnection.send(new puregero.multipaper.externalserverprotocol.PlayerUseBlockPacket(player, hit.getBlockPos()));
                return InteractionResult.CONSUME;
            }
            // Open double chests on the double chest's primary server
            if (block instanceof net.minecraft.world.level.block.ChestBlock chestBlock) {
                net.minecraft.world.Container chestContainer = net.minecraft.world.level.block.ChestBlock.getContainer(chestBlock, this.asState(), level, hit.getBlockPos(), true);
                if (chestContainer instanceof net.minecraft.world.CompoundContainer compoundContainer) {
                    net.minecraft.world.level.block.entity.BlockEntity primaryChestEntity = puregero.multipaper.MultiPaperContainerHandler.getPrimaryChest(compoundContainer);
                    ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder newChunkHolder = puregero.multipaper.MultiPaper.getChunkHolder(serverLevel, primaryChestEntity.getBlockPos());
                    if (puregero.multipaper.MultiPaper.isChunkExternal(newChunkHolder)) {
                        newChunkHolder.externalOwner.getConnection().send(new puregero.multipaper.externalserverprotocol.PlayerUseBlockPacket(player, hit.getBlockPos()));
                        return InteractionResult.CONSUME;
                    }
                }
            }
            return null;
        }
        // MultiPaper end''')
R('M:world/level/ServerExplosion.java','''                        entity.push(vec32);
                        if (entity.getType().is(EntityTypeTags.REDIRECTABLE_PROJECTILE)''','''                        entity.push(vec32);
                        puregero.multipaper.externalserverprotocol.AddDeltaMovementPacket.broadcast(entity, vec32); // MultiPaper - sync explosion knockback
                        if (entity.getType().is(EntityTypeTags.REDIRECTABLE_PROJECTILE)''')
