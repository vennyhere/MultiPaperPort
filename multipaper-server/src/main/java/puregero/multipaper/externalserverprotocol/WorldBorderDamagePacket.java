package puregero.multipaper.externalserverprotocol;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.world.level.border.WorldBorder;
import org.bukkit.Bukkit;
import org.bukkit.World;
import org.bukkit.craftbukkit.CraftWorld;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;
import puregero.multipaper.MultiPaperWorldBorderHandler;

/**
 * The damage of the world border. The client doesn't need to know it, so there is no vanilla packet for it.
 */
public class WorldBorderDamagePacket extends ExternalServerPacket {
    private final String world;
    private final double damagePerBlock;
    private final double safeZone;

    public WorldBorderDamagePacket(WorldBorder border) {
        this.world = border.world.getWorld().getName();
        this.damagePerBlock = border.getDamagePerBlock();
        this.safeZone = border.getSafeZone();
    }

    public WorldBorderDamagePacket(FriendlyByteBuf in) {
        this.world = in.readUtf();
        this.damagePerBlock = in.readDouble();
        this.safeZone = in.readDouble();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUtf(this.world);
        out.writeDouble(this.damagePerBlock);
        out.writeDouble(this.safeZone);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> {
            World bukkitWorld = Bukkit.getWorld(this.world);
            if (bukkitWorld != null) {
                MultiPaperWorldBorderHandler.handleDamage(((CraftWorld) bukkitWorld).getHandle().getWorldBorder(), this.damagePerBlock, this.safeZone);
            }
        });
    }
}
