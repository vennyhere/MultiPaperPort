package puregero.multipaper.externalserverprotocol;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.world.entity.projectile.Projectile;
import org.bukkit.Bukkit;
import org.bukkit.World;
import org.bukkit.craftbukkit.CraftWorld;
import org.jspecify.annotations.Nullable;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;
import puregero.multipaper.util.EntityNbt;

import java.util.UUID;

/**
 * The reply to a ProjectileHitEntityPacket if the projectile still exists after the hit: a trident that falls down, or an
 * arrow that bounced off a shield. The server where the projectile flies has been waiting for this.
 */
public class ProjectileHitResultPacket extends ExternalServerPacket {
    private final String world;
    private final UUID uuid;
    private final @Nullable CompoundTag tag;

    public ProjectileHitResultPacket(String world, UUID uuid, @Nullable Projectile projectile) {
        this.world = world;
        this.uuid = uuid;
        if (projectile == null) {
            this.tag = null;
            return;
        }

        projectile.isSyncing = true;
        try {
            this.tag = EntityNbt.saveWithoutId(projectile);
        } finally {
            projectile.isSyncing = false;
        }
    }

    public ProjectileHitResultPacket(FriendlyByteBuf in) {
        this.world = in.readUtf();
        this.uuid = in.readUUID();
        this.tag = in.readNbt();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUtf(this.world);
        out.writeUUID(this.uuid);
        out.writeNbt(this.tag);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> {
            World bukkitWorld = Bukkit.getWorld(this.world);
            if (bukkitWorld instanceof CraftWorld craftWorld && craftWorld.getHandle().getEntity(this.uuid) instanceof Projectile projectile) {
                if (this.tag != null && !this.tag.isEmpty()) {
                    EntityNbt.load(projectile, this.tag);
                    projectile.hasHitEntity = false;
                    projectile.needsSync = true; // Tell everyone where it goes now
                }
                projectile.multiPaperHitSentAt = 0;
            }
        });
    }
}
