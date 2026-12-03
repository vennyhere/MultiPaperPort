package puregero.multipaper.externalserverprotocol;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.Vec3;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.bukkit.Bukkit;
import org.bukkit.World;
import org.bukkit.craftbukkit.CraftWorld;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

import java.util.UUID;

public class ProjectileHitEntityPacket extends ExternalServerPacket {

    private static final Logger LOGGER = LogManager.getLogger(ProjectileHitEntityPacket.class.getSimpleName());

    private final String world;
    private final UUID uuid;
    private final UUID entityUuid;
    private final Vec3 location;
    private final Vec3 position;
    private final Vec3 movement;

    public ProjectileHitEntityPacket(Projectile projectile, Entity entity, Vec3 location) {
        this.world = projectile.level().getWorld().getName();
        this.uuid = projectile.getUUID();
        this.entityUuid = entity.getUUID();
        this.location = location;
        this.position = projectile.position();
        this.movement = projectile.getDeltaMovement();
    }

    public ProjectileHitEntityPacket(FriendlyByteBuf in) {
        world = in.readUtf();
        uuid = in.readUUID();
        entityUuid = in.readUUID();
        location = in.readVec3();
        position = in.readVec3();
        movement = in.readVec3();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUtf(world);
        out.writeUUID(uuid);
        out.writeUUID(entityUuid);
        out.writeVec3(location);
        out.writeVec3(position);
        out.writeVec3(movement);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> {
            World bukkitWorld = Bukkit.getWorld(world);

            if (bukkitWorld instanceof CraftWorld craftWorld) {
                ServerLevel level = craftWorld.getHandle();
                Projectile projectile = (Projectile) level.getEntity(uuid);
                Entity entity = level.getEntity(entityUuid);

                if (projectile == null || entity == null) {
                    LOGGER.warn("A projectile has hit an entity, but we don't have the " + (projectile == null ? "projectile " + uuid : "entity " + entityUuid));
                    connection.send(new ProjectileHitResultPacket(world, uuid, null));
                    return;
                }

                // Our copy is behind, and the damage depends on the speed
                projectile.setPos(position);
                projectile.setDeltaMovement(movement);
                projectile.onHit0(new EntityHitResult(entity, location));
                projectile.hasHitEntity = false;
                projectile.needsSync = true;
                if (!projectile.isRemoved()) {
                    connection.send(new ProjectileHitResultPacket(world, uuid, projectile));
                }
            }
        });
    }
}
