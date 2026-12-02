package puregero.multipaper.externalserverprotocol;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;
import puregero.multipaper.ExternalPlayer;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

import java.util.UUID;

/**
 * Wind charges and mace smash attacks (1.21) change how much fall damage a player takes. When they happen on another
 * server, the player's own server has to know, as it's the one that calculates the fall damage.
 */
public class PlayerImpulsePacket extends ExternalServerPacket {

    private final UUID uuid;
    private final @Nullable Vec3 impactPos;
    private final boolean ignoreFallDamage;
    private final boolean resetFallDistance;

    private PlayerImpulsePacket(ServerPlayer player, boolean ignoreFallDamage, boolean resetFallDistance) {
        this.uuid = player.getUUID();
        this.impactPos = player.currentImpulseImpactPos;
        this.ignoreFallDamage = ignoreFallDamage;
        this.resetFallDistance = resetFallDistance;
    }

    public PlayerImpulsePacket(FriendlyByteBuf in) {
        this.uuid = in.readUUID();
        this.impactPos = in.readBoolean() ? new Vec3(in.readDouble(), in.readDouble(), in.readDouble()) : null;
        this.ignoreFallDamage = in.readBoolean();
        this.resetFallDistance = in.readBoolean();
    }

    public static void sendImpulse(ExternalPlayer player, boolean ignoreFallDamage) {
        if (player.externalServerConnection != null) { // null while the player is still being loaded
            player.externalServerConnection.send(new PlayerImpulsePacket(player, ignoreFallDamage, false));
        }
    }

    public static void sendResetFallDistance(ExternalPlayer player) {
        player.externalServerConnection.send(new PlayerImpulsePacket(player, player.isIgnoringFallDamageFromCurrentImpulse(), true));
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUUID(uuid);
        out.writeBoolean(impactPos != null);
        if (impactPos != null) {
            out.writeDouble(impactPos.x);
            out.writeDouble(impactPos.y);
            out.writeDouble(impactPos.z);
        }
        out.writeBoolean(ignoreFallDamage);
        out.writeBoolean(resetFallDistance);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> {
            ServerPlayer player = MinecraftServer.getServer().getPlayerList().getPlayer(uuid);
            if (player != null && MultiPaper.isRealPlayer(player)) {
                player.currentImpulseImpactPos = impactPos;
                player.setIgnoreFallDamageFromCurrentImpulse(ignoreFallDamage);
                if (resetFallDistance) {
                    player.resetFallDistance();
                }
            }
        });
    }
}
