package puregero.multipaper;

import ca.spottedleaf.moonrise.patches.starlight.light.SWMRNibbleArray;
import ca.spottedleaf.moonrise.patches.starlight.chunk.StarlightChunk;
import ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder;
import io.papermc.paper.util.MCUtil;
import ca.spottedleaf.moonrise.patches.chunk_system.level.entity.ChunkEntitySlices;
import net.minecraft.core.BlockPos;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.network.protocol.game.ClientboundBlockUpdatePacket;
import net.minecraft.network.protocol.game.ClientboundLightUpdatePacket;
import net.minecraft.network.protocol.game.ClientboundSectionBlocksUpdatePacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.ImposterProtoChunk;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.lighting.LevelLightEngine;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.bukkit.Bukkit;
import org.bukkit.craftbukkit.CraftWorld;
import puregero.multipaper.externalserverprotocol.SendUpdatePacket;
import puregero.multipaper.mastermessagingprotocol.messages.masterbound.SubscribeChunkMessage;
import puregero.multipaper.mastermessagingprotocol.messages.masterbound.UnsubscribeChunkMessage;
import puregero.multipaper.mastermessagingprotocol.messages.serverbound.BooleanMessageReply;

import javax.annotation.Nullable;
import java.util.BitSet;
import java.util.HashSet;
import java.util.Iterator;
import java.util.UUID;

public class MultiPaperChunkHandler {

    private static final Logger LOGGER = LogManager.getLogger(MultiPaperChunkHandler.class.getSimpleName());

    public static boolean shouldTick(Level level, BlockPos pos) {
        LevelChunk chunk = level.getChunkIfLoaded(pos);
        return MultiPaper.isChunkLocal(chunk);
    }

    public static void onChunkLoad(LevelChunk chunk) {

    }

    public static void onChunkUnload(NewChunkHolder newChunkHolder, @Nullable ChunkAccess chunk, @Nullable ChunkEntitySlices chunkEntitySlices) {
        newChunkHolder.multiPaperReadChunk = false;
        if (newChunkHolder.hasExternalLockRequest) {
            MultiPaper.unlockChunk(newChunkHolder, chunk, chunkEntitySlices);
        }
        MultiPaper.getConnection().sendAndAwaitReply(new UnsubscribeChunkMessage(newChunkHolder.world.getWorld().getName(), newChunkHolder.chunkX, newChunkHolder.chunkZ), BooleanMessageReply.class).thenRun(() ->
            onChunkUnsubscribed(newChunkHolder.world.getWorld().getName(), newChunkHolder.chunkX, newChunkHolder.chunkZ)
        );
    }

    /**
     * Reading chunk or entity data from the master subscribes us to it. The unload hooks only run for data that was
     * fully loaded, so a holder removed after its load was cancelled would stay subscribed forever and the master would
     * keep sending other servers to us for data we don't have.
     */
    public static void onChunkHolderRemoved(NewChunkHolder holder) {
        if (holder.multiPaperReadEntities) {
            MultiPaperEntitiesHandler.onEntitiesUnload(holder);
        }
        if (holder.multiPaperReadChunk) {
            onChunkUnload(holder, null, null);
        }
    }

    public static void onChunkUnsubscribed(String world, int cx, int cz) {
        NewChunkHolder holder = MultiPaper.getChunkHolder(world, cx, cz);

        if (holder != null && holder.getCurrentChunk() != null) {
            LOGGER.warn("Chunk " + world + "," + cx + "," + cz + " was unsubscribed from but has a chunk loaded! Resubscribing...");
            MultiPaper.getConnection().send(new SubscribeChunkMessage(world, cx, cz));
        }
    }

    private static final HashSet<BlockEntity> blockEntitiesToBroadcast = new HashSet<>();
    public static void broadcastBlockEntityChange(BlockEntity entity) {
        if (blockUpdateChunk != null) return; // Don't broadcast the update to other servers if we're handling an update
        blockEntitiesToBroadcast.add(entity);
        // Wait a bit as the block entity may get changed multiple times in 1 tick
        MultiPaper.runSync(() -> {
            for (BlockEntity blockEntity : blockEntitiesToBroadcast) {
                if (blockEntity != null && blockEntity.getLevel() != null) {
                    onBlockUpdate(MultiPaper.getChunkHolder(blockEntity.getLevel().getWorld().getName(), blockEntity.getBlockPos()), ClientboundBlockEntityDataPacket.create(blockEntity, BlockEntity::saveWithFullMetadata, false));
                }
            }
            blockEntitiesToBroadcast.clear();
        });
    }

    public static void onBlockUpdate(NewChunkHolder newChunkHolder, Packet<?> packet) {
        if (newChunkHolder == null) {
            // Chunk is still loading
            return;
        }

        ChunkAccess chunk = newChunkHolder.getCurrentChunk();

        if (chunk instanceof ImposterProtoChunk imposterProtoChunk) {
            chunk = imposterProtoChunk.getWrapped();
        }

        if (chunk == null) {
            LOGGER.warn("A " + packet.getClass().getSimpleName() + " occurred on an unloaded chunk " + newChunkHolder);
            return;
        }
        if (blockUpdateChunk == null) { // Don't broadcast the update to other servers if we're handling an update
            MultiPaper.broadcastPacketToExternalServers(newChunkHolder.externalSubscribers, () -> new SendUpdatePacket(newChunkHolder.world.uuid, packet));
        }
    }

    public static ChunkAccess blockUpdateChunk = null;
    public static void handleBlockUpdate(UUID world, Packet<?> packet, int depth) {
        final NewChunkHolder holder;
        ChunkAccess chunk = null;
        CraftWorld bukkitWorld = ((CraftWorld) Bukkit.getWorld(world));
        ServerLevel level = bukkitWorld != null ? bukkitWorld.getHandle() : null;
        if (level == null) {
            return;
        } else if (packet instanceof ClientboundBlockUpdatePacket update) {
            holder = MultiPaper.getChunkHolder(world, update.getPos());
        } else if (packet instanceof ClientboundSectionBlocksUpdatePacket update) {
            NewChunkHolder[] found = new NewChunkHolder[1];
            update.runUpdates((pos, state) -> {
                if (found[0] == null) found[0] = MultiPaper.getChunkHolder(world, pos);
            });
            holder = found[0];
        } else if (packet instanceof ClientboundBlockEntityDataPacket update) {
            holder = MultiPaper.getChunkHolder(world, update.getPos());
        } else if (packet instanceof ClientboundLightUpdatePacket update) {
            holder = MultiPaper.getChunkHolder(world, update.getX(), update.getZ());
        } else {
            return;
        }

        if (holder != null && holder.hasGenerationTask()) {
            holder.onCurrentChunkLoaded().thenRun(() -> {
                if (!Bukkit.isPrimaryThread()) {
                    new Exception("Loaded chunk " + holder.chunkX + "," + holder.chunkZ + ", outside of the main thread! (currentThread=" + Thread.currentThread() + ")").printStackTrace();
                }
                handleBlockUpdate(world, packet, depth);
            });
            return;
        }

        if (holder == null) {
            return;
        }

        chunk = holder.getCurrentChunk();

        if (chunk instanceof ImposterProtoChunk imposterProtoChunk) {
            chunk = imposterProtoChunk.getWrapped();
        }

        if (chunk == null) {
            return;
        }

        // These updates can make the server run other tasks, including other block updates
        final ChunkAccess previousBlockUpdateChunk = blockUpdateChunk;

        // The owner sends our changes back to us. If we've changed the block again since then, the owner has to get that
        // change before this older one replaces it here, otherwise it'd be lost
        if (chunk instanceof LevelChunk levelChunk && !MultiPaper.isChunkLocal(holder) && hasUnsentChange(holder, packet)) {
            blockUpdateChunk = null;
            holder.vanillaChunkHolder.broadcastChangesToOtherServers(levelChunk);
            blockUpdateChunk = previousBlockUpdateChunk;
        }

        final boolean previousAddChangesToPlayersOnly = holder.vanillaChunkHolder.addChangesToPlayersOnly;

        // Only send changes we make below to players, not other servers
        holder.vanillaChunkHolder.addChangesToPlayersOnly = true;
        blockUpdateChunk = chunk;

        try {
            handleBlockUpdate(world, level, holder, chunk, packet, depth);
        } finally {
            holder.vanillaChunkHolder.addChangesToPlayersOnly = previousAddChangesToPlayersOnly;
            blockUpdateChunk = previousBlockUpdateChunk;
        }
    }

    private static boolean hasUnsentChange(NewChunkHolder holder, Packet<?> packet) {
        boolean[] found = new boolean[1];
        if (packet instanceof ClientboundBlockUpdatePacket update) {
            found[0] = holder.vanillaChunkHolder.hasUnsentChange(update.getPos());
        } else if (packet instanceof ClientboundSectionBlocksUpdatePacket update) {
            update.runUpdates((pos, state) -> found[0] |= holder.vanillaChunkHolder.hasUnsentChange(pos));
        }
        return found[0];
    }

    private static void handleBlockUpdate(UUID world, ServerLevel level, NewChunkHolder holder, ChunkAccess chunk, Packet<?> packet, int depth) {
        if (chunk instanceof LevelChunk levelChunk && level.getChunkIfLoaded(holder.chunkX, holder.chunkZ) != null) {
            // Chunk is loaded
            if (packet instanceof ClientboundBlockUpdatePacket update) {
                setBlock(levelChunk, update.getPos(), update.getBlockState());
            } else if (packet instanceof ClientboundSectionBlocksUpdatePacket update) {
                update.runUpdates((pos, state) -> {
                    setBlock(levelChunk, pos, state);
                });
            } else if (packet instanceof ClientboundBlockEntityDataPacket update) {
                BlockEntity existingBlockEntity = chunk.getBlockEntity(update.getPos());
                if (existingBlockEntity != null && existingBlockEntity.minecraftKey != null && existingBlockEntity.minecraftKey.toString().equals(update.getTag().getStringOr("id", ""))) {
                    try (net.minecraft.util.ProblemReporter.ScopedCollector reporter = new net.minecraft.util.ProblemReporter.ScopedCollector(existingBlockEntity.problemPath(), com.mojang.logging.LogUtils.getLogger())) {
                        existingBlockEntity.loadWithComponents(net.minecraft.world.level.storage.TagValueInput.create(reporter, level.registryAccess(), update.getTag()));
                    }
                    existingBlockEntity.multiPaperChanged = false;
                    level.getChunkSource().blockChanged(update.getPos()); // also queues the chunk for broadcasting
                } else if (!chunk.getBlockState(update.getPos()).hasBlockEntity() && depth < 1) {
                    puregero.multipaper.MultiPaperScheduler.runLater(1, () -> handleBlockUpdate(world, packet, depth + 1));
                } else {
                    chunk.removeBlockEntity(update.getPos());
                    chunk.setBlockEntityNbt(update.getTag());
                    chunk.getBlockEntity(update.getPos());
                    level.getChunkSource().blockChanged(update.getPos()); // also queues the chunk for broadcasting
                }
            }
        } else {
            // Chunk is not loaded
            if (packet instanceof ClientboundBlockUpdatePacket update) {
                setBlockInUnloadedChunk(chunk, update.getPos(), update.getBlockState());
            } else if (packet instanceof ClientboundSectionBlocksUpdatePacket update) {
                update.runUpdates((pos, state) -> {
                    setBlockInUnloadedChunk(chunk, pos, state);
                });
            } else if (packet instanceof ClientboundBlockEntityDataPacket update) {
                chunk.removeBlockEntity(update.getPos());
                if (chunk instanceof LevelChunk unloadedChunk && unloadedChunk.blockEntitiesToLoad != null) {
                    unloadedChunk.blockEntitiesToLoad.add(update.getTag());
                } else {
                    chunk.setBlockEntityNbt(update.getTag());
                    chunk.getBlockEntity(update.getPos());
                }
            } else if (packet instanceof ClientboundLightUpdatePacket update) {
                handleLightUpdatePacket(level, chunk, update);
            }
        }
    }

    /**
     * The old setBlockState(pos, state, isMoving=false, doPlace=false). The owning server already ran the block's
     * placement and removal side effects (eg dropping container contents), so skip them here.
     */
    private static final int EXTERNAL_UPDATE_FLAGS = net.minecraft.world.level.block.Block.UPDATE_SKIP_ON_PLACE | net.minecraft.world.level.block.Block.UPDATE_SKIP_BLOCK_ENTITY_SIDEEFFECTS;

    private static void setBlockInUnloadedChunk(ChunkAccess chunk, BlockPos pos, BlockState blockState) {
        if (chunk instanceof LevelChunk levelChunk) {
            levelChunk.setBlockState(pos, blockState, EXTERNAL_UPDATE_FLAGS);
        } else {
            chunk.setBlockState(pos, blockState, 0);
        }
    }

    private static void setBlock(LevelChunk chunk, BlockPos pos, BlockState blockState) {
        if (puregero.multipaper.externalserverprotocol.PistonMoveBlockStartPacket.shouldKeepHead((ServerLevel) chunk.getLevel(), pos, blockState)) {
            return;
        }

        BlockState oldState = chunk.setBlockState(pos, blockState, EXTERNAL_UPDATE_FLAGS);
        chunk.level.getChunkSource().blockChanged(pos); // also queues the chunk for broadcasting

        if (oldState != null && blockState != oldState && (blockState.getLightBlock() != oldState.getLightBlock() || blockState.getLightEmission() != oldState.getLightEmission() || blockState.useShapeForLightOcclusion() || oldState.useShapeForLightOcclusion())) {
            net.minecraft.util.profiling.Profiler.get().push("queueCheckLightExternalUpdate");
            chunk.level.getChunkSource().getLightEngine().checkBlock(pos);
            net.minecraft.util.profiling.Profiler.get().pop();
        }
    }

    // From the client
    private static void handleLightUpdatePacket(ServerLevel level, ChunkAccess chunk, ClientboundLightUpdatePacket packet) {
        int i = packet.getX();
        int j = packet.getZ();
        LevelLightEngine levellightengine = level.getChunkSource().getLightEngine();
        BitSet bitset = packet.getLightData().getSkyYMask();
        BitSet bitset1 = packet.getLightData().getEmptySkyYMask();
        Iterator<byte[]> iterator = packet.getLightData().getSkyUpdates().iterator();
        readSectionList(chunk, i, j, levellightengine, LightLayer.SKY, bitset, bitset1, iterator);
        BitSet bitset2 = packet.getLightData().getBlockYMask();
        BitSet bitset3 = packet.getLightData().getEmptyBlockYMask();
        Iterator<byte[]> iterator1 = packet.getLightData().getBlockUpdates().iterator();
        readSectionList(chunk, i, j, levellightengine, LightLayer.BLOCK, bitset2, bitset3, iterator1);
    }

    // From the client
    private static void readSectionList(ChunkAccess chunk, int i, int j, LevelLightEngine levelLightEngine, LightLayer lightLayer, BitSet bitset2, BitSet bitset3, Iterator<byte[]> iterator1) {
        for(int k = 0; k < levelLightEngine.getLightSectionCount(); ++k) {
            int l = levelLightEngine.getMinLightSection() + k;
            boolean flag = bitset2.get(k);
            boolean flag1 = bitset3.get(k);
            if (flag || flag1) {
                if (lightLayer == LightLayer.BLOCK) {
                    ((StarlightChunk) chunk).starlight$getBlockNibbles()[k] = flag ? new SWMRNibbleArray(iterator1.next().clone()) : new SWMRNibbleArray();
                } else if (lightLayer == LightLayer.SKY) {
                    ((StarlightChunk) chunk).starlight$getSkyNibbles()[k] = flag ? new SWMRNibbleArray(iterator1.next().clone()) : new SWMRNibbleArray();
                }
            }
        }
    }
}
