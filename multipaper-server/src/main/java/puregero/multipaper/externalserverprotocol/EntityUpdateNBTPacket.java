package puregero.multipaper.externalserverprotocol;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.entity.Visibility;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.bukkit.Bukkit;
import org.bukkit.World;
import org.bukkit.craftbukkit.CraftWorld;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

import java.io.IOException;
import java.util.UUID;

public class EntityUpdateNBTPacket extends ExternalServerPacket {

    private static final Logger LOGGER = LogManager.getLogger(EntityUpdateNBTPacket.class.getSimpleName());

    private final String world;
    private final UUID uuid;
    private final byte[] data;

    public EntityUpdateNBTPacket(Entity entity) {
        this.world = ((ServerLevel) entity.level()).getWorld().getName();
        this.uuid = entity.getUUID();

        CompoundTag tag;

        entity.isSyncing = true;
        try {
            tag = puregero.multipaper.util.EntityNbt.save(entity);
        } finally {
            entity.isSyncing = false;
        }

        if (tag.isEmpty()) {
            new Exception("Sending an empty entity " + entity).printStackTrace();
        }

        try {
            this.data = MultiPaper.nbtToBytes(tag);
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }

    public EntityUpdateNBTPacket(FriendlyByteBuf in) {
        this.world = in.readUtf();
        this.uuid = in.readUUID();
        this.data = in.readByteArray();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUtf(world);
        out.writeUUID(uuid);
        out.writeByteArray(data);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> {
            try {
                World bukkitWorld = Bukkit.getWorld(world);

                if (bukkitWorld instanceof CraftWorld craftWorld) {
                    ServerLevel level = craftWorld.getHandle();
                    CompoundTag tag = MultiPaper.nbtFromBytes(data);
                    loadEntity(level, tag, uuid);
                }
            } catch (IOException e) {
                e.printStackTrace();
            }
        });
    }

    public static Entity loadEntity(ServerLevel level, CompoundTag tag, UUID uuid) {
        Entity.RemovalReason removalReason = EntityRemovePacket.removedEntities.get(uuid);
        if (removalReason != null && removalReason.shouldDestroy()) {
            // We've already removed this entity. This is likely a race condition, so don't recreate the entity.
            return null;
        }

        Entity entity = level.moonrise$getEntityLookup().getEntityIgnoringAccessible(uuid);

        if (entity == null) {
            entity = EntityType.loadEntityRecursive(tag, level, net.minecraft.world.entity.EntitySpawnReason.LOAD, entity2 -> {
                if (level.moonrise$getEntityLookup().isChunkLoaded(entity2.chunkPosition())) {
                    level.moonrise$getEntityLookup().addNewEntity(entity2);
                    puregero.multipaper.util.EntityNbt.restoreLeash(entity2);
                    return entity2;
                } else {
                    EntityRemovePacket.setEntityRemoved(uuid, Entity.RemovalReason.UNLOADED_TO_CHUNK, 20);
                    LOGGER.warn("Tried to create an entity from nbt, but the entities for that chunk aren't loaded: " + entity2); // Warnings are there for a reason
                    return null;
                }
            });
        } else if (entity instanceof ServerPlayer player) {
            new Exception("Tried to update the nbt of player " + player.getScoreboardName() + " to " + tag).printStackTrace();
        } else if ((entity instanceof net.minecraft.world.entity.item.ItemEntity || entity instanceof net.minecraft.world.entity.ExperienceOrb)
                && MultiPaper.isChunkLocal(level, entity.blockPosition())) {
            // We own this entity, so our copy is the latest one. This update was on its way while other items may have
            // already been merged into it, loading it would undo that and lose them.
            return entity;
        } else {
            puregero.multipaper.util.EntityNbt.load(entity, tag);
            if (entity.moonrise$getTrackedEntity() != null) {
                entity.moonrise$getTrackedEntity().serverEntity.teleportDelay = 10000;
                entity.needsSync = true;
            }
        }

        if (entity != null && tag.contains("Passengers")) {
            ListTag nbttaglist = tag.getListOrEmpty("Passengers");

            for (int i = 0; i < nbttaglist.size(); ++i) {
                CompoundTag passengerTag = nbttaglist.getCompoundOrEmpty(i);
                UUID passengerUuid = passengerTag.read("UUID", net.minecraft.core.UUIDUtil.CODEC).orElse(null);
                if (passengerUuid == null) continue;
                Entity passenger = loadEntity(level, passengerTag, passengerUuid);

                if (passenger != null && passenger.getVehicle() != entity) {
                    passenger.startRiding(entity, true, false);
                }
            }
        }

        puregero.multipaper.util.EntityNbt.restoreLeash(entity);

        return entity;
    }
}
