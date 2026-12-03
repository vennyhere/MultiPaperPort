package puregero.multipaper.externalserverprotocol;

import net.minecraft.advancements.Advancement;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

import java.util.UUID;

public class AdvancementGrantProgressPacket extends ExternalServerPacket {

    private static boolean updatingAdvancements = false;

    private final UUID uuid;
    private final String advancement;
    private final String criterion;
    private final boolean revoke;

    public AdvancementGrantProgressPacket(ServerPlayer player, net.minecraft.advancements.AdvancementHolder advancement, String criterion, boolean revoke) {
        this.revoke = revoke;
        this.uuid = player.getUUID();
        this.advancement = advancement.id().toString();
        this.criterion = criterion;
    }

    public AdvancementGrantProgressPacket(FriendlyByteBuf in) {
        uuid = in.readUUID();
        advancement = in.readUtf();
        criterion = in.readUtf();
        revoke = in.readBoolean();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUUID(uuid);
        out.writeUtf(advancement);
        out.writeUtf(criterion);
        out.writeBoolean(revoke);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> {
            updatingAdvancements = true;
            try {
                ServerPlayer player = MinecraftServer.getServer().getPlayerList().getPlayer(uuid);
                net.minecraft.advancements.AdvancementHolder holder = MinecraftServer.getServer().getAdvancements().get(Identifier.parse(advancement));
                if (player != null && holder != null) {
                    if (revoke) {
                        player.getAdvancements().revoke(holder, criterion);
                    } else {
                        player.getAdvancements().award(holder, criterion);
                    }
                }
            } finally {
                updatingAdvancements = false;
            }
        });
    }

    public static void onAdvancementGrantProgress(ServerPlayer player, net.minecraft.advancements.AdvancementHolder advancement, String criterion) {
        if (!updatingAdvancements) {
            MultiPaper.broadcastPacketToExternalServers(new AdvancementGrantProgressPacket(player, advancement, criterion, false));
        }
    }

    public static void onAdvancementRevokeProgress(ServerPlayer player, net.minecraft.advancements.AdvancementHolder advancement, String criterion) {
        if (!updatingAdvancements) {
            MultiPaper.broadcastPacketToExternalServers(new AdvancementGrantProgressPacket(player, advancement, criterion, true));
        }
    }
}
