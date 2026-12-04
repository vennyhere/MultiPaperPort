package puregero.multipaper;

import com.mojang.datafixers.util.Pair;
import ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder;
import net.minecraft.core.BlockPos;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.*;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ChunkMap;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerPlayerConnection;
import net.minecraft.world.Container;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.decoration.LeashFenceKnotEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.FireworkRocketEntity;
import net.minecraft.world.entity.projectile.FishingHook;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.phys.Vec3;
import org.apache.commons.lang3.ArrayUtils;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.bukkit.entity.HumanEntity;
import puregero.multipaper.config.MultiPaperConfiguration;
import puregero.multipaper.externalserverprotocol.*;
import puregero.multipaper.mastermessagingprotocol.messages.masterbound.UnsubscribeEntitiesMessage;
import puregero.multipaper.mastermessagingprotocol.messages.masterbound.WillSaveEntitiesLaterMessage;

import java.util.ArrayList;
import java.util.List;

public class MultiPaperEntitiesHandler {

    private static final Logger LOGGER = LogManager.getLogger(MultiPaperEntitiesHandler.class.getSimpleName());
    public static boolean removingEntity = false;
    public static boolean takingItem = false;
    public static boolean modifyingPassengers = false;

    public static Entity getControllingPassenger(Entity entity) {
        Entity controller = entity.getRootVehicle();
        Entity temp;

        while ((temp = getControllingPassengerNonRecursiveButActuallyStillRecursiveJustLessRecursive(controller)) != null && temp != controller) {
            controller = temp;
        }

        return controller;
    }

    private static Entity getControllingPassengerNonRecursiveButActuallyStillRecursiveJustLessRecursive(Entity entity) {
        if (entity instanceof ServerPlayer serverPlayer) {
            // Players control themselves
            return serverPlayer;
        } else if (entity instanceof FireworkRocketEntity fireworkRocket && fireworkRocket.attachedToEntity != null && fireworkRocket.attachedToEntity.isAlive()) {
            // Firework rockets are basically a vehicle and need to be controlled by the controller's server
            return fireworkRocket.attachedToEntity;
        } else if (entity.getControllingPassenger() != null) {
            // Vanilla minecraft's way of handling it
            return entity.getControllingPassenger();
        } else {
            // For non-vanilla vehicles, just find the first player passenger
            for (Entity passenger : entity.getPassengers()) {
                Entity controller = getControllingPassengerNonRecursiveButActuallyStillRecursiveJustLessRecursive(passenger);
                if (controller != null) {
                    return controller;
                }
            }
        }
        return null;
    }

    /**
     * @return true if this entity should be ticked, false if it will be ticked
     *         by another server.
     */
    public static boolean tickEntity(Entity entity) {
        if (entity instanceof net.minecraft.world.entity.projectile.Projectile projectile && projectile.multiPaperIsWaitingForHit()) {
            return false;
        }

        if (MultiPaper.isRealPlayer(getControllingPassenger(entity))) {
            return true;
        }

        if (MultiPaper.isExternalPlayer(getControllingPassenger(entity))) {
            return false;
        }

        LevelChunk chunk = entity.level().getChunkIfLoaded(entity.blockPosition());
        if (!MultiPaper.isChunkLocal(chunk)
                && !(entity instanceof FishingHook)) {
            if (entity instanceof ArmorStand armorStand) {
                boolean temp = armorStand.canTick;
                armorStand.canTick = false;
                armorStand.tick();
                armorStand.canTick = temp;
            }

            if (entity instanceof LivingEntity livingEntity) {
                if (MultiPaper.isChunkExternal(chunk)) {
                    livingEntity.setNoActionTime(0);
                } else {
                    livingEntity.setNoActionTime(livingEntity.getNoActionTime() + 1);
                    livingEntity.checkDespawn();
                }
            }

            return false;
        }

        return true;
    }

    public static void onEntitiesUnload(NewChunkHolder newChunkHolder) {
        newChunkHolder.multiPaperReadEntities = false;
        MultiPaper.getConnection().send(new UnsubscribeEntitiesMessage(newChunkHolder.world.getWorld().getName(), newChunkHolder.chunkX, newChunkHolder.chunkZ));

        // Clear our cache of other servers that are subscribed to this chunk
        newChunkHolder.externalEntitiesSubscribers.clear();
    }

    public static void willWriteEntities(NewChunkHolder newChunkHolder) {
        MultiPaper.getConnection().send(new WillSaveEntitiesLaterMessage(newChunkHolder.world.getWorld().getName(), newChunkHolder.chunkX, newChunkHolder.chunkZ));
    }

    public static void onChunkMove(Entity entity, BlockPos to, BlockPos from) {
        if (from.equals(BlockPos.ZERO)) return; // They just spawned
        if (MultiPaper.isRealPlayer(entity) && !((ServerLevel) entity.level()).isPositionEntityTicking(to)) {
            // Teleported to where the chunks still have to load. The tracker doesn't send anything until then, and the player
            // would stay at the old place for the other servers (visible to their players, and hearing their voice chat)
            MultiPaper.runSync(() -> MultiPaper.broadcastPacketToExternalServers(new EntityUpdatePacket(entity, puregero.multipaper.util.EntityPackets.teleport(entity))));
        }
        if (!entity.shouldBeSaved() && !(!entity.isPassenger() && entity.isVehicle() && entity.hasExactlyOnePlayerPassenger()) && !(MultiPaperConfiguration.get().optimizations.reducePlayerPositionUpdatesInUnloadedChunks && MultiPaper.isRealPlayer(entity))) return; // Entity shouldn't be synced (eg players)

        LevelChunk chunkFrom = entity.level().getChunkIfLoaded(from);
        LevelChunk chunkTo = entity.level().getChunkIfLoaded(to);

        if (chunkFrom == null || chunkTo == null) {
            return;
        }

        Entity controllingPassenger = getControllingPassenger(entity);
        if (MultiPaper.isRealPlayer(controllingPassenger) || (MultiPaper.isChunkLocal(chunkFrom) && !MultiPaper.isExternalPlayer(controllingPassenger))) {
            if (!MultiPaper.isChunkLocal(chunkTo)) {
                // Leaving our jurisdiction, do a full entity update to ensure the new external server has all the required info
                if (!(entity instanceof ServerPlayer)) { // Ignore players as they aren't ticked by the new external server
                    onEntityUnlock(entity);
                    MultiPaper.runSync(() -> {
                        if (entity.getRemovalReason() == null || entity.getRemovalReason().shouldSave()) { // An item may have been merged into another one in the meantime
                            MultiPaper.broadcastPacketToExternalServers(chunkTo.moonrise$getChunkHolder().externalEntitiesSubscribers, () -> new EntityUpdateNBTPacket(entity));
                        }
                    });
                    if (entity instanceof Mob mob) {
                        MultiPaper.runSync(() -> {
                            BlockPos goal = mob.getNavigation().getTargetPos();
                            if (goal != null) {
                                MultiPaper.broadcastPacketToExternalServers(chunkTo.moonrise$getChunkHolder().externalEntitiesSubscribers, () -> new MobSetNavigationGoalPacket(mob, goal));
                            }
                        });
                    }
                }
            }
            for (ExternalServer fromServer : chunkFrom.moonrise$getChunkHolder().externalEntitiesSubscribers) {
                if (fromServer.getConnection() != null && !chunkTo.moonrise$getChunkHolder().externalEntitiesSubscribers.contains(fromServer)) {
                    // Entity is leaving another server's area, make sure they know this
                    MultiPaper.runSync(() -> fromServer.getConnection().send(new EntityUpdatePacket(entity, puregero.multipaper.util.EntityPackets.teleport(entity))));
                }
            }
            for (ExternalServer toServer : chunkTo.moonrise$getChunkHolder().externalEntitiesSubscribers) {
                if (toServer.getConnection() != null && !chunkFrom.moonrise$getChunkHolder().externalEntitiesSubscribers.contains(toServer)) {
                    // Entity is entering another server's area, send them the full entity
                    MultiPaper.runSync(() -> {
                        if (entity instanceof ServerPlayer) {
                            // Ensure the player's position is up to date
                            MultiPaper.runSync(() -> toServer.getConnection().send(new EntityUpdatePacket(entity, puregero.multipaper.util.EntityPackets.teleport(entity))));
                        } else {
                            MultiPaper.runSync(() -> {
                                EntityUpdateWithDependenciesPacket.sendVehicleAndPassengersPacketsRecursivelyToServers(entity, List.of(toServer));
                            });
                        }
                    });
                }
            }
        }
    }

    public static void onEntityUnlock(Entity entity) {
        if (entity instanceof Container container) {
            new ArrayList<>(container.getViewers()).forEach(HumanEntity::closeInventory);
        }
        for (Entity passenger : entity.getPassengers()) {
            onEntityUnlock(passenger);
        }
    }

    private static void setRemovedRecursive(Entity entity) {
        for (Entity passenger : entity.getPassengers()) {
            if (!(passenger instanceof ServerPlayer)) {
                setRemovedRecursive(passenger);
            }
        }
        entity.setRemoved(Entity.RemovalReason.UNLOADED_TO_CHUNK);
    }

    public static void handleEntityUpdate(ExternalServerConnection connection, Entity entity, Packet<?> packet) {
        if (entity.level() instanceof ServerLevel serverLevel) {
            serverLevel.inactiveTracker.track(entity);
        }

        if (packet instanceof ClientboundMoveEntityPacket moveEntityPacket) {
            VecDeltaCodec vecDeltaCodec = new VecDeltaCodec();
            vecDeltaCodec.setBase(entity.position());
            Vec3 vector = vecDeltaCodec.decode(moveEntityPacket.getXa(), moveEntityPacket.getYa(), moveEntityPacket.getZa());
            if (!(entity instanceof ServerPlayer) && !((ServerLevel) entity.level()).moonrise$getEntityLookup().isChunkLoaded(new ChunkPos(BlockPos.containing(vector)))) {
                setRemovedRecursive(entity);
                return;
            }
            setFallDistance(entity, vector.y);
            if (moveEntityPacket.hasRotation()) {
                entity.snapTo(vector.x, vector.y, vector.z, moveEntityPacket.getYRot(), moveEntityPacket.getXRot());
            } else {
                // Include y-rot and x-rot, as without it, it teleports players
                entity.snapTo(vector.x, vector.y, vector.z, entity.getYRot(), entity.getXRot());
            }
            entity.onGround = moveEntityPacket.isOnGround();
        } else if (packet instanceof ClientboundTeleportEntityPacket teleportEntityPacket) {
            net.minecraft.world.entity.PositionMoveRotation target = net.minecraft.world.entity.PositionMoveRotation.calculateAbsolute(net.minecraft.world.entity.PositionMoveRotation.of(entity), teleportEntityPacket.change(), teleportEntityPacket.relatives());
            Vec3 pos = target.position();
            if (!(entity instanceof ServerPlayer) &&!((ServerLevel) entity.level()).moonrise$getEntityLookup().isChunkLoaded(new ChunkPos(BlockPos.containing(pos)))) {
                setRemovedRecursive(entity);
                return;
            }
            setFallDistance(entity, pos.y);
            entity.snapTo(pos.x, pos.y, pos.z, target.yRot(), target.xRot());
            entity.onGround = teleportEntityPacket.onGround();
        } else if (packet instanceof net.minecraft.network.protocol.game.ClientboundEntityPositionSyncPacket positionSyncPacket) {
            // Since 1.21.2 the tracker periodically sends the absolute position with this packet instead of a teleport
            Vec3 pos = positionSyncPacket.values().position();
            if (!(entity instanceof ServerPlayer) && !((ServerLevel) entity.level()).moonrise$getEntityLookup().isChunkLoaded(new ChunkPos(BlockPos.containing(pos)))) {
                setRemovedRecursive(entity);
                return;
            }
            setFallDistance(entity, pos.y);
            entity.snapTo(pos.x, pos.y, pos.z, positionSyncPacket.values().yRot(), positionSyncPacket.values().xRot());
            entity.setDeltaMovement(positionSyncPacket.values().deltaMovement());
            entity.onGround = positionSyncPacket.onGround();
            sendToOwnPlayersNow(entity);
        } else if (packet instanceof ClientboundSetEntityMotionPacket setEntityMotionPacket) {
            entity.setDeltaMovement(setEntityMotionPacket.getMovement());
            sendToOwnPlayersNow(entity);
        } else if (packet instanceof ClientboundProjectilePowerPacket projectilePowerPacket) {
            if (entity instanceof net.minecraft.world.entity.projectile.hurtingprojectile.AbstractHurtingProjectile projectile) {
                projectile.accelerationPower = projectilePowerPacket.getAccelerationPower();
            }
        } else if (packet instanceof ClientboundRotateHeadPacket rotateHeadPacket) {
            entity.setYHeadRot(rotateHeadPacket.getYHeadRot());
        } else if (packet instanceof ClientboundSetEntityDataPacket setEntityDataPacket) {
            if (entity instanceof ExternalPlayer) {
                ((ExternalPlayer) entity).updatingData = true;
            }

            final List<SynchedEntityData.DataValue<?>> packedItems = MultiPaper.isRealPlayer(entity) ? withoutClientState(entity, setEntityDataPacket.packedItems()) : setEntityDataPacket.packedItems();
            entity.getEntityData().assignValues(packedItems);
            if (entity instanceof LivingEntity livingEntity) {
                for (SynchedEntityData.DataValue<?> item : packedItems) {
                    if (item.id() == LivingEntity.DATA_HEALTH_ID.id()) {
                        // Dumb CraftBukkit needs us to set the health using setHealth instead of simply updating the entity data
                        livingEntity.setHealth((Float) item.value());
                    }
                }
            }

            // Applying the values doesn't mark them as changed, so send them to the players of this server ourselves. Send exactly
            // these values: a value that's back to its default (stopped sprinting, stood up) has to be sent as well
            ChunkMap.TrackedEntity trackedEntity = entity.moonrise$getTrackedEntity();
            if (trackedEntity != null) {
                trackedEntity.serverEntity.multiPaperUpdateTrackedData(); // For players that start to see this entity later
                for (ServerPlayerConnection serverPlayerConnection : trackedEntity.seenBy) {
                    if (MultiPaper.isRealPlayer(serverPlayerConnection.getPlayer())) {
                        serverPlayerConnection.send(new ClientboundSetEntityDataPacket(entity.getId(), packedItems));
                    }
                }
            }
            if (MultiPaper.isRealPlayer(entity)) {
                ((ServerPlayer) entity).connection.send(new ClientboundSetEntityDataPacket(entity.getId(), packedItems));
            }

            if (entity instanceof ExternalPlayer) {
                ((ExternalPlayer) entity).updatingData = false;
            }
        } else if (packet instanceof ClientboundUpdateAttributesPacket updateAttributesPacket) {
            for (ClientboundUpdateAttributesPacket.AttributeSnapshot snapshot : updateAttributesPacket.getValues()) {
                AttributeInstance instance = ((LivingEntity) entity).getAttribute(snapshot.attribute());
                instance.setBaseValue(snapshot.base());
                instance.removeModifiers();
                for (AttributeModifier modifier : snapshot.modifiers()) {
                    instance.addPermanentModifier(modifier);
                }
            }
        } else if (packet instanceof ClientboundAnimatePacket animatePacket) {
            ChunkMap.TrackedEntity trackedEntity = entity.moonrise$getTrackedEntity();
            if (trackedEntity != null) {
                trackedEntity.sendToTrackingPlayers(new ClientboundAnimatePacket(entity, animatePacket.getAction()));
            }
        } else if (packet instanceof ClientboundDamageEventPacket damageEventPacket) {
            ChunkMap.TrackedEntity trackedEntity = entity.moonrise$getTrackedEntity();
            if (trackedEntity != null) {
                trackedEntity.sendToTrackingPlayers(new ClientboundDamageEventPacket(entity, damageEventPacket.getSource(entity.level())));
            }
        } else if (packet instanceof ClientboundEntityEventPacket entityEventPacket) {
            ChunkMap.TrackedEntity trackedEntity = entity.moonrise$getTrackedEntity();
            if (trackedEntity != null) {
                trackedEntity.sendToTrackingPlayers(new ClientboundEntityEventPacket(entity, entityEventPacket.getEventId()));
            }
        } else if (packet instanceof ClientboundSetEquipmentPacket setEquipmentPacket) {
            if (entity instanceof LivingEntity livingEntity) {
                for (Pair<EquipmentSlot, ItemStack> pair : setEquipmentPacket.getSlots()) {
                    livingEntity.setItemSlot(pair.getFirst(), pair.getSecond());
                }
                livingEntity.detectEquipmentUpdates();
            }
        } else {
            LOGGER.warn("Unhandled packet " + packet);
        }
    }

    private static void setFallDistance(Entity entity, double newY) {
        double oldY = entity.getY();

        if (newY >= oldY) {
            entity.fallDistance = 0;
        } else {
            entity.fallDistance += oldY - newY;
        }
    }

    /**
     * Our player got into or out of a vehicle that another server ticks, because of a teleport, a command or a plugin. That server has
     * to know it, it tells everybody else.
     */
    public static void onPassengersChanged(Entity passenger, Entity vehicle) {
        if (!modifyingPassengers && MultiPaper.isRealPlayer(passenger) && !(vehicle instanceof ServerPlayer)) {
            ExternalServerConnection owner = MultiPaperEntityInteractHandler.getOwner(vehicle);
            if (owner != null) {
                owner.send(new EntityUpdateWithDependenciesPacket(vehicle, vehicle.getPassengers(), new ClientboundSetPassengersPacket(vehicle)));
            }
        }
    }

    public static void handleEntityWithDependenicesUpdate(Entity entity, Entity[] entities, Packet<?> packet) {
        if (packet instanceof ClientboundSetPassengersPacket setPassengersPacket) {
            modifyingPassengers = true;
            try {
                for (Entity riding : entity.getPassengers()) {
                    if (!ArrayUtils.contains(entities, riding)) {
                        riding.stopRiding();
                    }
                }
                for (Entity passenger : entities) {
                    if (!entity.getPassengers().contains(passenger)) {
                        passenger.startRiding(entity, true, false);
                    }
                }
            } finally {
                modifyingPassengers = false;
            }
        } else if (packet instanceof ClientboundSetEntityLinkPacket setEntityLinkPacket) {
            net.minecraft.world.entity.Leashable leashable = (net.minecraft.world.entity.Leashable) entity; // Also boats since 1.21.6
            if (entities.length == 0) {
                leashable.removeLeash();
                leashable.setLeashData(null); // Leash data without a holder can't be saved, and the entity wouldn't be either
            } else {
                leashable.setLeashedTo(entities[0], true);
            }
        } else if (packet instanceof ClientboundTakeItemEntityPacket takeItemEntityPacket) {
            takingItem = true;
            try {
                ((LivingEntity) entities[0]).take(entity, takeItemEntityPacket.getAmount());
            } finally {
                takingItem = false;
            }
        } else {
            LOGGER.warn("Unhandled dependencies packet " + packet);
        }
    }

    public static void onEntitySpawn(Entity entity) {
        if (!shouldSyncEntity(entity)) return;

        MultiPaper.runSync(() -> { // Run this after the entity has finished spawning
            if (entity.isRemoved()) {
                return;
            }

            NewChunkHolder newChunkHolder = MultiPaper.getChunkHolder((ServerLevel) entity.level(), entity.chunkPosition().x, entity.chunkPosition().z);
            if (newChunkHolder != null) {
                MultiPaper.broadcastPacketToExternalServers(newChunkHolder.externalEntitiesSubscribers, () -> new EntityUpdateNBTPacket(entity));
                MultiPaper.broadcastPacketToExternalServers(newChunkHolder.externalEntitiesSubscribers, () -> new EntityUpdatePacket(entity, new ClientboundSetEntityDataPacket(entity.getId(), entity.getEntityData().getAll())));
            } else {
                LOGGER.warn(entity + " spawned in an unloaded chunk, broadcasting it to all servers just incase anyone has it loaded");
                MultiPaper.broadcastPacketToExternalServers(new EntityUpdateNBTPacket(entity));
                MultiPaper.broadcastPacketToExternalServers(new EntityUpdatePacket(entity, new ClientboundSetEntityDataPacket(entity.getId(), entity.getEntityData().getAll())));
            }
        });
    }

    /**
     * Another server has changed something of a player that is connected to this server. The whole byte with the shared flags
     * is sent, and what that server knows about sprinting and sneaking may be outdated. Only the player's client decides that.
     */
    private static List<SynchedEntityData.DataValue<?>> withoutClientState(Entity entity, List<SynchedEntityData.DataValue<?>> items) {
        final int clientFlags = 1 << Entity.FLAG_SHIFT_KEY_DOWN | 1 << Entity.FLAG_SPRINTING | 1 << Entity.FLAG_SWIMMING | 1 << Entity.FLAG_FALL_FLYING;
        List<SynchedEntityData.DataValue<?>> result = new ArrayList<>(items.size());
        for (SynchedEntityData.DataValue<?> item : items) {
            if (item.id() == Entity.DATA_POSE.id()) {
                continue;
            }
            if (item.id() == Entity.DATA_SHARED_FLAGS_ID.id()) {
                byte flags = (byte) (((Byte) item.value() & ~clientFlags) | (entity.getEntityData().get(Entity.DATA_SHARED_FLAGS_ID) & clientFlags));
                result.add(SynchedEntityData.DataValue.create(Entity.DATA_SHARED_FLAGS_ID, flags));
            } else {
                result.add(item);
            }
        }
        return result;
    }

    /**
     * Arrows and other projectiles only send their position every 10 or 20 ticks, the clients calculate the rest. If we waited for
     * our own next turn, our players would get a position that's up to a second old, and see the arrow jump back.
     */
    private static void sendToOwnPlayersNow(Entity entity) {
        if (!(entity instanceof ServerPlayer)) {
            entity.needsSync = true;
        }
    }

    /**
     * Arrows, items and other entities that clients move by themselves between two updates. Our copy only has the position of the last
     * update from the server that ticks the entity. It's sent when it arrives, sending it again later would move the entity back.
     */
    public static boolean isMovedByOtherServer(Entity entity) {
        return (entity instanceof net.minecraft.world.entity.projectile.Projectile || entity instanceof net.minecraft.world.entity.item.ItemEntity
                || entity instanceof net.minecraft.world.entity.ExperienceOrb || entity instanceof net.minecraft.world.entity.item.PrimedTnt
                || entity instanceof net.minecraft.world.entity.item.FallingBlockEntity)
                && shouldSyncEntity(entity)
                && MultiPaper.isChunkExternal((ServerLevel) entity.level(), entity.blockPosition());
    }

    public static boolean shouldSyncEntity(Entity entity) {
        return !entity.isFake() && (entity.shouldBeSaved() || entity instanceof LightningBolt || entity instanceof LeashFenceKnotEntity);
    }

    public static void onEntityRemove(Entity entity, Entity.RemovalReason reason) {
        if (!shouldSyncEntity(entity) && MultiPaperEntitiesHandler.getControllingPassenger(entity) == entity && !entity.isPassenger() && !(entity instanceof Player && reason == Entity.RemovalReason.KILLED)) return;
        if (removingEntity) return;
        if (entity instanceof ExternalPlayer) return;
        if (reason == Entity.RemovalReason.UNLOADED_TO_CHUNK) return;

        NewChunkHolder newChunkHolder = MultiPaper.getChunkHolder((ServerLevel) entity.level(), entity.chunkPosition().x, entity.chunkPosition().z);
        if (newChunkHolder != null) {
            MultiPaper.broadcastPacketToExternalServers(newChunkHolder.externalEntitiesSubscribers, () -> new EntityRemovePacket(entity, reason == Entity.RemovalReason.UNLOADED_WITH_PLAYER));
        } else {
            LOGGER.warn(entity + " removed in an unloaded chunk");
        }
    }

    public static void onEntityUpdate(Entity entity, Packet<?> packet, NewChunkHolder newChunkHolder) {
        if (!entity.shouldBeSaved() && !(entity instanceof ServerPlayer) && (entity.getPassengers().isEmpty() || entity.getIndirectPassengersStream().noneMatch(e -> e instanceof ServerPlayer))) return;

        if (packet instanceof ClientboundBundlePacket bundlePacket) {
            // The speed and the acceleration of fireballs. A bundle can't be encoded, it only exists as its parts
            for (Packet<?> subPacket : bundlePacket.subPackets()) {
                onEntityUpdate(entity, subPacket, newChunkHolder);
            }
            return;
        }

        if (packet instanceof ClientboundSetEquipmentPacket && entity instanceof ServerPlayer) {
            // This is handled with inventories for players
            return;
        } else if (packet instanceof ClientboundSetPassengersPacket setPassengersPacket) {
            List<Entity> entities = new ArrayList<>();
            for (int id : setPassengersPacket.getPassengers()) {
                entities.add(entity.level().getEntity(id));
            }
            MultiPaper.broadcastPacketToExternalServers(newChunkHolder.externalEntitiesSubscribers, () -> new EntityUpdateWithDependenciesPacket(entity, entities, packet));
            return;
        } else if (packet instanceof ClientboundSetEntityLinkPacket setEntityLinkPacket) {
            List<Entity> entities = new ArrayList<>();
            entities.add(entity.level().getEntity(setEntityLinkPacket.getDestId()));
            MultiPaper.broadcastPacketToExternalServers(newChunkHolder.externalEntitiesSubscribers, () -> new EntityUpdateWithDependenciesPacket(entity, entities, packet));
            return;
        } else if (packet instanceof ClientboundTakeItemEntityPacket takeItemEntityPacket) {
            List<Entity> entities = new ArrayList<>();
            entities.add(entity.level().getEntity(takeItemEntityPacket.getPlayerId()));
            MultiPaper.broadcastPacketToExternalServers(newChunkHolder.externalEntitiesSubscribers, () -> new EntityUpdateWithDependenciesPacket(entity, entities, packet));
            return;
        }

        if (packet instanceof ClientboundBlockUpdatePacket) {
            MultiPaperChunkHandler.onBlockUpdate(newChunkHolder, packet);
            return;
        }

        if (MultiPaper.isRealPlayer(entity) && !(MultiPaperConfiguration.get().optimizations.reducePlayerPositionUpdatesInUnloadedChunks && packet instanceof ClientboundMoveEntityPacket)) {
            MultiPaper.broadcastPacketToExternalServers(new EntityUpdatePacket(entity, packet));
            return;
        }

        // A position is relative to the previous one that was sent. The other server may have moved its copy in the meantime (a hit,
        // a full update), and would add the movement to that. Always tell it where the entity really is
        final Packet<?> finalPacket = packet instanceof ClientboundMoveEntityPacket moveEntityPacket && moveEntityPacket.hasPosition() && !(entity instanceof ServerPlayer)
                ? net.minecraft.network.protocol.game.ClientboundEntityPositionSyncPacket.of(entity) : packet;
        if (newChunkHolder != null) {
            MultiPaper.broadcastPacketToExternalServers(newChunkHolder.externalEntitiesSubscribers, () -> new EntityUpdatePacket(entity, finalPacket));
        } else {
            LOGGER.warn("onEntityUpdate was called for an unloaded chunk " + entity);
        }
    }
}
