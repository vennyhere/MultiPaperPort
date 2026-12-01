package puregero.multipaper.util;

import net.minecraft.network.protocol.game.ClientboundTeleportEntityPacket;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.PositionMoveRotation;

import java.util.Set;

/**
 * Helpers replacing packet constructors that took an Entity before 1.21.2.
 */
public final class EntityPackets {
    private EntityPackets() {
    }

    /**
     * Absolute teleport to the entity's current position, rotation and velocity
     */
    public static ClientboundTeleportEntityPacket teleport(Entity entity) {
        return ClientboundTeleportEntityPacket.teleport(entity.getId(), PositionMoveRotation.of(entity), Set.of(), entity.onGround());
    }
}
