package puregero.multipaper.externalserverprotocol;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import org.bukkit.Bukkit;
import org.bukkit.World;
import org.bukkit.craftbukkit.CraftWorld;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

public class SpawnUpdatePacket extends ExternalServerPacket {

    public static boolean updatingSpawn = false;

    private final String world;
    private final BlockPos pos;
    private final float angle;
    private final float pitch;
    private final ResourceKey<Level> respawnDimension;

    public SpawnUpdatePacket(ServerLevel level) {
        this.world = level.getWorld().getName();
        final net.minecraft.world.level.storage.LevelData.RespawnData respawnData = level.getLevelData().getRespawnData();
        this.pos = respawnData.pos();
        this.angle = respawnData.yaw();
        this.pitch = respawnData.pitch();
        this.respawnDimension = level.getServer().overworld().serverLevelData.respawnDimension;
    }

    public SpawnUpdatePacket(FriendlyByteBuf in) {
        world = in.readUtf();
        pos = BlockPos.of(in.readLong());
        angle = in.readFloat();
        pitch = in.readFloat();
        respawnDimension = in.readResourceKey(Registries.DIMENSION);
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUtf(world);
        out.writeLong(pos.asLong());
        out.writeFloat(angle);
        out.writeFloat(pitch);
        out.writeResourceKey(respawnDimension);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> {
            World bukkitWorld = Bukkit.getWorld(world);
            if (bukkitWorld instanceof CraftWorld craftWorld) {
                updatingSpawn = true;
                try {
                    ServerLevel level = craftWorld.getHandle();
                    level.setRespawnData(net.minecraft.world.level.storage.LevelData.RespawnData.of(level.dimension(), pos, angle, pitch));
                    // The world where players without a bed respawn. It's not always the world that has got a new spawn
                    level.getServer().overworld().serverLevelData.respawnDimension = respawnDimension;
                    level.getServer().updateEffectiveRespawnData();
                } finally {
                    updatingSpawn = false;
                }
            }
        });
    }

    public static void onSpawnChange(ServerLevel level) {
        if (!updatingSpawn) {
            MultiPaper.broadcastPacketToExternalServers(level.getWorld().getName(), new SpawnUpdatePacket(level));
        }
    }
}
