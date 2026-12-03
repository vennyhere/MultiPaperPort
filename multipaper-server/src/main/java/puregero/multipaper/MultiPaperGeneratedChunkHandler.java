package puregero.multipaper;

import ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import net.minecraft.network.protocol.game.ClientboundBlockUpdatePacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.LevelChunkSection;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.chunk.storage.SerializableChunkData;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.jspecify.annotations.Nullable;

import java.io.IOException;
import java.util.List;
import java.util.UUID;

/**
 * Two servers may generate the same chunk at the same time. Their versions aren't exactly the same, as features can depend
 * on the order in which the neighbouring chunks are generated, and both have spawned their own animals. One of the two
 * servers then changes its chunk into the version of the other.
 */
public class MultiPaperGeneratedChunkHandler {
    private static final Logger LOGGER = LogManager.getLogger(MultiPaperGeneratedChunkHandler.class.getSimpleName());

    /**
     * This server has finished generating a chunk (it wasn't loaded from disk or from another server)
     */
    public static void onGenerated(NewChunkHolder holder, List<UUID> entities) {
        holder.multiPaperGeneratedEntities = entities;
        MultiPaper.chunkChangedStatus(holder.world, holder.vanillaChunkHolder.getPos(), ChunkStatus.FULL);

        if (holder.multiPaperAlsoGeneratedBy != null) {
            resolve(holder, holder.multiPaperAlsoGeneratedBy);
        }
    }

    /**
     * Another server has finished generating a chunk
     */
    public static void onGeneratedByExternalServer(NewChunkHolder holder, ExternalServer server) {
        holder.multiPaperAlsoGeneratedBy = server;

        if (holder.multiPaperGeneratedEntities != null) {
            resolve(holder, server);
        }
    }

    private static void resolve(NewChunkHolder holder, ExternalServer server) {
        List<UUID> entities = holder.multiPaperGeneratedEntities;
        holder.multiPaperGeneratedEntities = null;
        holder.multiPaperAlsoGeneratedBy = null;

        // Both servers have to come to the same conclusion
        if (MultiPaper.getConnection().getMe().getName().compareTo(server.getName()) < 0 || server.getConnection() == null) {
            return;
        }

        for (UUID uuid : entities) {
            Entity entity = holder.world.getEntity(uuid);
            if (entity != null) {
                entity.discard(null);
            }
        }

        copyFrom(holder, server);
    }

    /**
     * Change our chunk into the version of the other server
     */
    public static void copyFrom(NewChunkHolder holder, ExternalServer server) {
        String world = holder.world.getWorld().getName();
        server.getConnection().requestChunk(world, holder.chunkX, holder.chunkZ, in -> {
            puregero.multipaper.externalserverprotocol.RequestChunkPacket.blocker = null; // It doesn't block any chunk loading here
            if (in == null) {
                return;
            }

            try {
                CompoundTag tag = NbtIo.read(in);
                SerializableChunkData data = SerializableChunkData.parse(holder.world, holder.world.palettedContainerFactory(), tag);
                if (data != null && data.chunkStatus() == ChunkStatus.FULL) {
                    MultiPaper.runSync(() -> apply(holder, data));
                }
            } catch (IOException e) {
                LOGGER.error("Could not read the chunk " + world + "," + holder.chunkX + "," + holder.chunkZ + " of " + server.getName(), e);
            }
        });
    }

    private static void apply(NewChunkHolder holder, SerializableChunkData data) {
        if (!(holder.getCurrentChunk() instanceof LevelChunk chunk)) {
            return;
        }

        ServerLevel level = holder.world;
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();

        for (SerializableChunkData.SectionData sectionData : data.sectionData()) {
            LevelChunkSection section = sectionData.chunkSection();
            int index = level.getSectionIndexFromSectionY(sectionData.y());
            if (section == null || index < 0 || index >= chunk.getSectionsCount() || (section.hasOnlyAir() && chunk.getSection(index).hasOnlyAir())) {
                continue;
            }

            for (int y = 0; y < 16; y++) {
                for (int z = 0; z < 16; z++) {
                    for (int x = 0; x < 16; x++) {
                        BlockState state = section.getBlockState(x, y, z);
                        if (state != chunk.getSection(index).getBlockState(x, y, z)) {
                            pos.set(chunk.getPos().getMinBlockX() + x, (sectionData.y() << 4) + y, chunk.getPos().getMinBlockZ() + z);
                            MultiPaperChunkHandler.handleBlockUpdate(level.uuid, new ClientboundBlockUpdatePacket(pos.immutable(), state), 0);
                        }
                    }
                }
            }
        }

        for (CompoundTag tag : data.blockEntities()) {
            BlockPos blockEntityPos = BlockEntity.getPosFromTag(chunk.getPos(), tag);
            if (chunk.getBlockState(blockEntityPos).hasBlockEntity()) {
                chunk.removeBlockEntity(blockEntityPos);
                chunk.setBlockEntityNbt(tag);
                @Nullable BlockEntity blockEntity = chunk.getBlockEntity(blockEntityPos);
                if (blockEntity != null) {
                    level.getChunkSource().blockChanged(blockEntityPos);
                }
            }
        }
    }
}
