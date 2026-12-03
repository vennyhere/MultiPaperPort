package puregero.multipaper;

import ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder;
import net.minecraft.network.protocol.game.ServerboundInteractPacket;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.FishingHook;
import net.minecraft.world.item.MaceItem;
import net.minecraft.world.level.chunk.LevelChunk;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import puregero.multipaper.externalserverprotocol.PlayerActionOnEntityPacket;
import puregero.multipaper.externalserverprotocol.PlayerTouchEntityPacket;

public class MultiPaperEntityInteractHandler {

    private static final Logger LOGGER = LogManager.getLogger(MultiPaperEntityInteractHandler.class.getSimpleName());

    public static ExternalServerConnection getOwner(Entity entity) {
        if (entity.isFake()) return null;
        NewChunkHolder newChunkHolder = MultiPaper.getChunkHolder(entity);

        if (MultiPaperEntitiesHandler.getControllingPassenger(entity) instanceof ExternalPlayer externalPlayer) {
            return externalPlayer.externalServerConnection;
        } else if (MultiPaper.isChunkExternal(newChunkHolder) && !MultiPaper.isRealPlayer(MultiPaperEntitiesHandler.getControllingPassenger(entity))) {
            return newChunkHolder.externalOwner.getConnection();
        }

        return null;
    }

    public static boolean handleEntityInteract(ServerPlayer player, Entity entity, ServerboundInteractPacket packet) {
        if (entity.isFake()) return false;
        ExternalServerConnection owner = getOwner(entity);
        if (owner != null) {
            MultiPaperInventoryHandler.tick(); // The other server needs the items that have changed earlier in this tick
            owner.send(new PlayerActionOnEntityPacket(player, entity, packet));
            if (packet.isAttack() && MultiPaper.isRealPlayer(player) && entity instanceof LivingEntity && entity.isAttackable() && !entity.isInvulnerable()
                    && player.getMainHandItem().getItem() instanceof MaceItem && MaceItem.canSmashAttack(player) && packet.isWithinRange(player, entity.getBoundingBox(), 3.0)) {
                // The player may have landed before the other server's PlayerImpulsePacket arrives
                player.currentImpulseImpactPos = player.position();
                player.setIgnoreFallDamageFromCurrentImpulse(true);
            }
            return true;
        }

        return false;
    }

    public static boolean touchEntity(Player player, Entity entity) {
        NewChunkHolder newChunkHolder = MultiPaper.getChunkHolder(entity);
        if (entity.isFake()) return false;
        if (MultiPaper.isRealPlayer(entity)) {
            return false;
        } else if (MultiPaper.isChunkExternal(newChunkHolder) && !(entity instanceof FishingHook)) {
            newChunkHolder.externalOwner.getConnection().send(new PlayerTouchEntityPacket(player, entity));

            return true;
        }

        return false;
    }
}
