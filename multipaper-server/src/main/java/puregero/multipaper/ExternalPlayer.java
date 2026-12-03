package puregero.multipaper;

import com.mojang.authlib.GameProfile;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.network.protocol.game.*;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.level.GameType;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.bukkit.Bukkit;
import org.bukkit.craftbukkit.CraftServer;
import org.bukkit.craftbukkit.CraftWorld;
import puregero.multipaper.config.MultiPaperConfiguration;
import puregero.multipaper.externalserverprotocol.EntityUpdatePacket;
import puregero.multipaper.externalserverprotocol.HurtEntityPacket;

import javax.annotation.Nullable;
import java.net.InetSocketAddress;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.UUID;

public class ExternalPlayer extends ServerPlayer {

    private static final Logger LOGGER = LogManager.getLogger(ExternalPlayer.class.getSimpleName());
    public static HashMap<UUID, String> loadedAdvancements = new HashMap<>();
    public static HashMap<UUID, String> loadedStats = new HashMap<>();
    public ExternalServerConnection externalServerConnection;
    private final InetSocketAddress address;
    private boolean sendPackets = true;
    public boolean updatingData = false;

    public static ExternalPlayer create(ExternalServerConnection externalServerConnection, GameProfile gameProfile, String world, double x, double y, double z, float yaw, float pitch, GameType gamemode, InetSocketAddress address, CompoundTag saveData, String advancements, String stats, int entityId) {
        loadedAdvancements.put(gameProfile.id(), advancements);
        loadedStats.put(gameProfile.id(), stats);
        return new ExternalPlayer(externalServerConnection, gameProfile, world, x, y, z, yaw, pitch, gamemode, address, saveData, entityId);
    }

    public ExternalPlayer(ExternalServerConnection externalServerConnection, GameProfile gameProfile, String world, double x, double y, double z, float yaw, float pitch, GameType gamemode, InetSocketAddress address, CompoundTag saveData, int entityId) {
        super(((CraftServer) Bukkit.getServer()).getServer(), ((CraftWorld) Bukkit.getWorld(world)).getHandle(), gameProfile, net.minecraft.server.level.ClientInformation.createDefault());
        final MinecraftServer server = MinecraftServer.getServer();
        MultiPaperInventoryHandler.updatingInventory = true;
        MultiPaperEnderChestHandler.broadcastChanges = false;
        try (net.minecraft.util.ProblemReporter.ScopedCollector reporter = new net.minecraft.util.ProblemReporter.ScopedCollector(this.problemPath(), com.mojang.logging.LogUtils.getLogger())) {
            this.load(net.minecraft.world.level.storage.TagValueInput.create(reporter, server.registryAccess(), saveData));
        }
        // Otherwise our first change to an item would be sent as a new item, duplicating what the player already had
        MultiPaperInventoryHandler.getComponents(this).forEach(NonNullListFilter::markSynced);
        MultiPaperInventoryHandler.updatingInventory = false;
        MultiPaperEnderChestHandler.broadcastChanges = true;

        if (MultiPaperConfiguration.get().syncSettings.syncEntityIds) {
            setId(entityId);
            if (MultiPaperConfiguration.get().syncSettings.persistentPlayerEntityIds) persistentEntityIds.put(gameProfile.id(), getId());// MultiPaper - persistent entity ids for players across servers
        }

        this.externalServerConnection = externalServerConnection;
        this.address = address;
        this.isRealPlayer = true;
        this.valid = true;
        this.onGround = true;
        connection = new ServerGamePacketListenerImpl(server, new ExternalPlayerConnection(PacketFlow.CLIENTBOUND), this, net.minecraft.server.network.CommonListenerCookie.createInitial(gameProfile, false));
        setPos(x, y, z);
        setYRot(yaw);
        setXRot(pitch);

        for (int i = 0; i < server.getPlayerList().players.size(); ++i) {
            ServerPlayer entityplayer1 = server.getPlayerList().players.get(i);

            if (entityplayer1 instanceof ExternalPlayer || !entityplayer1.getBukkitEntity().canSee(getBukkitEntity())) {
                continue;
            }

            entityplayer1.connection.send(ClientboundPlayerInfoUpdatePacket.createPlayerInitializing(List.of(this)));
        }

        server.getPlayerList().addPlayer(this);
        ((ServerLevel) level()).addNewPlayer(this);
        sendPackets = false;
        containerMenu.transferTo(containerMenu, getBukkitEntity());
        initInventoryMenu();
        sendPackets = true;
        gameMode.changeGameModeForPlayer(gamemode);
        detectEquipmentUpdates();
        server.services().nameToIdCache().add(new net.minecraft.server.players.NameAndId(this.getGameProfile()));
    }

    @Override
    public void tick() {
        // Don't tick
    }

    private class ExternalPlayerConnection extends net.minecraft.network.Connection {
        public ExternalPlayerConnection(PacketFlow side) {
            super(side);
            this.address = ExternalPlayer.this.address;
        }

        @Override
        public void setReadOnly() {
            // Do nothing
        }
 
        @Override
        public boolean isConnected() {
            return true;
        }

        // There is no netty channel behind an external player, packets are forwarded to the player's own server in
        // send(). Paper flushes, ticks and disconnects every player's connection, so these must not touch the channel.
        @Override
        public void flushChannel() {
            // Nothing to flush
        }

        @Override
        public void tick() {
            // Nothing to tick
        }

        @Override
        public void enableAutoRead() {
            // No channel to read from
        }

        @Override
        public void disconnect(net.minecraft.network.DisconnectionDetails disconnectionDetails) {
            // The player's own server owns the real connection; the external player is removed by PlayerRemovePacket
        }

        @Override
        public void send(Packet<?> packet, @Nullable io.netty.channel.ChannelFutureListener sendListener, boolean flush) {
            if (sendPackets && !(packet instanceof ClientboundPlayerAbilitiesPacket)
                    && !(packet instanceof ClientboundSetPlayerTeamPacket)
                    && !(packet instanceof ClientboundCommandsPacket)
                    && !(packet instanceof ClientboundSetScorePacket)
                    && !(packet instanceof ClientboundResetScorePacket)
                    && !(packet instanceof ClientboundTrackedWaypointPacket)
                    && !(packet instanceof ClientboundSetObjectivePacket)
                    && !(packet instanceof ClientboundSetDisplayObjectivePacket)
                    && !(packet instanceof ClientboundSetChunkCacheCenterPacket)
                    && !(packet instanceof ClientboundSetChunkCacheRadiusPacket)) {
//                LOGGER.info("Forwarding packet " + packet);
                externalServerConnection.sendPacket(ExternalPlayer.this, packet);
            } else {
//                LOGGER.info("Not sending packet " + packet.getClass().getSimpleName());
            }
        }
    }

    @Override
    public void applyEffectsFromBlocks() {
        // The old checkInsideBlocks only ran when the chunks were loaded. Without this guard an external player
        // standing in a chunk we haven't loaded causes a sync load on the main thread, which can deadlock two servers.
        net.minecraft.world.phys.AABB box = getBoundingBox().inflate(1.0);
        if (!level().hasChunksAt(net.minecraft.util.Mth.floor(box.minX), net.minecraft.util.Mth.floor(box.minZ), net.minecraft.util.Mth.floor(box.maxX), net.minecraft.util.Mth.floor(box.maxZ))) {
            return;
        }
        super.applyEffectsFromBlocks();
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> data) {
        if (!updatingData) {
            MultiPaper.broadcastPacketToExternalServers(new EntityUpdatePacket(this,
                    new ClientboundSetEntityDataPacket(getId(), Collections.singletonList(getEntityData().getItem(data).value()))));
        }
    }

    @Override
    public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
        externalServerConnection.send(new HurtEntityPacket(this, source, amount));
        return true;
    }
}
