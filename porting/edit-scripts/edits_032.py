import sys; sys.path.insert(0,'tools'); from sub import *
F='M:world/level/block/piston/PistonBaseBlock.java'
R(F,'''            for (int i1 = toPush.size() - 1; i1 >= 0; i1--) {
                // Paper start - fix a variety of piston desync dupes
                boolean allowDesync = io.papermc.paper.configuration.GlobalConfiguration.get().unsupportedSettings.allowPistonDuplication;''','''            java.util.Set<net.minecraft.world.level.ChunkPos> takeControlOfChunks = new java.util.HashSet<>(); // MultiPaper
            takeControlOfChunks.add(new net.minecraft.world.level.ChunkPos(pos)); // MultiPaper
            for (int i1 = toPush.size() - 1; i1 >= 0; i1--) {
                takeControlOfChunks.add(new net.minecraft.world.level.ChunkPos(toPush.get(i1).relative(direction))); // MultiPaper
            }
            if (extending) takeControlOfChunks.add(new net.minecraft.world.level.ChunkPos(blockPos)); // MultiPaper
            if (level instanceof ServerLevel serverLevel) takeControlOfChunks(serverLevel, takeControlOfChunks); // MultiPaper - make sure we own every chunk involved before moving blocks across them

            for (int i1 = toPush.size() - 1; i1 >= 0; i1--) {
                // Paper start - fix a variety of piston desync dupes
                boolean allowDesync = io.papermc.paper.configuration.GlobalConfiguration.get().unsupportedSettings.allowPistonDuplication;''')
R(F,'''                BlockState blockState2 = Blocks.MOVING_PISTON.defaultBlockState().setValue(FACING, facing);
                level.setBlock(blockPos2, blockState2, Block.UPDATE_NONE | Block.UPDATE_MOVE_BY_PISTON);
                // Paper start - fix a variety of piston desync dupes
                if (!allowDesync) {
                    blockState1 = level.getBlockState(oldPos);
                    map.replace(oldPos, blockState1);
                }
                level.setBlockEntity(MovingPistonBlock.newMovingBlockEntity(blockPos2, blockState2, allowDesync ? list.get(i1) : blockState1, facing, extending, false));
                if (!allowDesync) {
                    level.setBlock(oldPos, Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE | Block.UPDATE_MOVE_BY_PISTON | Block.UPDATE_SKIP_ON_PLACE); // set air to prevent later physics updates from seeing this block
                }
                // Paper end - fix a variety of piston desync dupes''','''                BlockState blockState2 = Blocks.MOVING_PISTON.defaultBlockState().setValue(FACING, facing);
                if (!(level instanceof ServerLevel)) // MultiPaper - handled by PistonMoveBlockStartPacket on servers
                level.setBlock(blockPos2, blockState2, Block.UPDATE_NONE | Block.UPDATE_MOVE_BY_PISTON);
                // Paper start - fix a variety of piston desync dupes
                if (!allowDesync) {
                    blockState1 = level.getBlockState(oldPos);
                    map.replace(oldPos, blockState1);
                }
                // MultiPaper start - Handle pistons on the chunk's server
                if (level instanceof ServerLevel serverLevel) {
                    puregero.multipaper.externalserverprotocol.PistonMoveBlockStartPacket.startBlockMove(serverLevel, oldPos, blockPos2, facing, extending);
                } else {
                // MultiPaper end
                level.setBlockEntity(MovingPistonBlock.newMovingBlockEntity(blockPos2, blockState2, allowDesync ? list.get(i1) : blockState1, facing, extending, false));
                if (!allowDesync) {
                    level.setBlock(oldPos, Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE | Block.UPDATE_MOVE_BY_PISTON | Block.UPDATE_SKIP_ON_PLACE); // set air to prevent later physics updates from seeing this block
                }
                } // MultiPaper
                // Paper end - fix a variety of piston desync dupes''')
R(F,'''                level.setBlock(blockPos, blockState1, Block.UPDATE_NONE | Block.UPDATE_MOVE_BY_PISTON);
                level.setBlockEntity(MovingPistonBlock.newMovingBlockEntity(blockPos, blockState1, blockState3, facing, true, true));
            }''','''                level.setBlock(blockPos, blockState1, Block.UPDATE_NONE | Block.UPDATE_MOVE_BY_PISTON);
                level.setBlockEntity(MovingPistonBlock.newMovingBlockEntity(blockPos, blockState1, blockState3, facing, true, true));
                if (level instanceof ServerLevel serverLevel) serverLevel.getChunkSource().blockChanged(blockPos); // MultiPaper
            }''')
R(F,'''            if (extending) {
                level.updateNeighborsAt(blockPos, Blocks.PISTON_HEAD, orientation);
            }

            return true;
        }
    }''','''            if (extending) {
                level.updateNeighborsAt(blockPos, Blocks.PISTON_HEAD, orientation);
            }

            // MultiPaper start - broadcast changes to sync other servers
            if (level instanceof ServerLevel serverLevel) {
                net.minecraft.world.level.chunk.LevelChunk chunk = serverLevel.getChunkIfLoaded(pos);
                if (chunk != null && chunk.moonrise$getChunkHolder() != null) {
                    chunk.moonrise$getChunkHolder().vanillaChunkHolder.broadcastChangesToOtherServers(chunk);
                }

                if (extending) {
                    net.minecraft.world.level.chunk.LevelChunk facingChunk = serverLevel.getChunkIfLoaded(blockPos);
                    if (facingChunk != null && facingChunk != chunk && facingChunk.moonrise$getChunkHolder() != null) {
                        facingChunk.moonrise$getChunkHolder().vanillaChunkHolder.broadcastChangesToOtherServers(facingChunk);
                    }
                }
            }
            // MultiPaper end

            return true;
        }
    }

    // MultiPaper start
    private static void takeControlOfChunks(ServerLevel level, java.util.Set<net.minecraft.world.level.ChunkPos> takeControlOfChunks) {
        if (takeControlOfChunks.stream().anyMatch(pos -> puregero.multipaper.MultiPaper.isChunkExternal(puregero.multipaper.MultiPaper.getChunkHolder(level, pos.x, pos.z)))
                && takeControlOfChunks.stream().allMatch(pos -> { var holder = puregero.multipaper.MultiPaper.getChunkHolder(level, pos.x, pos.z); return holder != null && holder.hasExternalLockRequest; })) {
            puregero.multipaper.MultiPaper.getConnection().sendAndAwaitReply(
                    new puregero.multipaper.mastermessagingprotocol.messages.masterbound.RequestChunkOwnershipMessage(
                            level.getWorld().getName(),
                            takeControlOfChunks.stream().map(pos -> new puregero.multipaper.mastermessagingprotocol.ChunkKey(level.getWorld().getName(), pos.x, pos.z)).toArray(puregero.multipaper.mastermessagingprotocol.ChunkKey[]::new)
                    ),
                    puregero.multipaper.mastermessagingprotocol.messages.serverbound.BooleanMessageReply.class
            );
        }
    }
    // MultiPaper end''')
M='M:world/level/block/piston/PistonMovingBlockEntity.java'
R(M,'    private BlockState movedState','    public BlockState movedState')
