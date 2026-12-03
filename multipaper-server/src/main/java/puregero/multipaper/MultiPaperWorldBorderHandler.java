package puregero.multipaper;

import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.*;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.border.BorderChangeListener;
import net.minecraft.world.level.border.WorldBorder;
import org.bukkit.Bukkit;
import org.bukkit.craftbukkit.CraftWorld;
import org.jetbrains.annotations.NotNull;
import puregero.multipaper.externalserverprotocol.SendUpdatePacket;
import puregero.multipaper.externalserverprotocol.WorldBorderDamagePacket;

import java.util.UUID;

public class MultiPaperWorldBorderHandler implements BorderChangeListener {

    public static boolean updatingWorldBorder = false;

    @Override
    public void onSetSize(@NotNull WorldBorder border, double size) {
        onWorldBorderChange(border, new ClientboundSetBorderSizePacket(border));
    }

    @Override
    public void onLerpSize(@NotNull WorldBorder border, double fromSize, double toSize, long time, long startTime) {
        onWorldBorderChange(border, new ClientboundSetBorderLerpSizePacket(border));
    }

    @Override
    public void onSetCenter(@NotNull WorldBorder border, double centerX, double centerZ) {
        onWorldBorderChange(border, new ClientboundSetBorderCenterPacket(border));
    }

    @Override
    public void onSetWarningTime(@NotNull WorldBorder border, int warningTime) {
        onWorldBorderChange(border, new ClientboundSetBorderWarningDelayPacket(border));
    }

    @Override
    public void onSetWarningBlocks(@NotNull WorldBorder border, int warningBlockDistance) {
        onWorldBorderChange(border, new ClientboundSetBorderWarningDistancePacket(border));
    }

    @Override
    public void onSetDamagePerBlock(@NotNull WorldBorder border, double damagePerBlock) {
        onDamageChange(border);
    }

    @Override
    public void onSetSafeZone(@NotNull WorldBorder border, double safeZoneRadius) {
        onDamageChange(border);
    }

    private void onDamageChange(WorldBorder border) {
        if (!updatingWorldBorder && border.world != null && border.world.getWorldBorder() == border) {
            MultiPaper.broadcastPacketToExternalServers(border.world.getWorld().getName(), new WorldBorderDamagePacket(border));
            border.world.saveIncrementally(true);
        }
    }

    public static void handleDamage(WorldBorder border, double damagePerBlock, double safeZone) {
        updatingWorldBorder = true;
        try {
            border.setDamagePerBlock(damagePerBlock);
            border.setSafeZone(safeZone);
        } finally {
            updatingWorldBorder = false;
        }
    }

    private void onWorldBorderChange(WorldBorder border, Packet<?> packet) {
        if (!updatingWorldBorder && border.world != null && border.world.getWorldBorder() == border) {
            MultiPaper.broadcastPacketToExternalServers(border.world.getWorld().getName(), new SendUpdatePacket(border.world.uuid, packet));

            // Save the level.dat
            border.world.saveIncrementally(true);
        }
    }

    public static void handle(UUID world, Packet<?> packet) {
        ServerLevel level = ((CraftWorld) Bukkit.getWorld(world)).getHandle();

        updatingWorldBorder = true;
        try {
            if (packet instanceof ClientboundSetBorderSizePacket setBorderSizePacket) {
                level.getWorldBorder().setSize(setBorderSizePacket.getSize());
            } else if (packet instanceof ClientboundSetBorderLerpSizePacket setBorderLerpSizePacket) {
                level.getWorldBorder().lerpSizeBetween(setBorderLerpSizePacket.getOldSize(), setBorderLerpSizePacket.getNewSize(), setBorderLerpSizePacket.getLerpTime(), level.getGameTime());
            } else if (packet instanceof ClientboundSetBorderCenterPacket setBorderCenterPacket) {
                level.getWorldBorder().setCenter(setBorderCenterPacket.getNewCenterX(), setBorderCenterPacket.getNewCenterZ());
            } else if (packet instanceof ClientboundSetBorderWarningDelayPacket setBorderWarningDelayPacket) {
                level.getWorldBorder().setWarningTime(setBorderWarningDelayPacket.getWarningDelay());
            } else if (packet instanceof ClientboundSetBorderWarningDistancePacket setBorderWarningDistancePacket) {
                level.getWorldBorder().setWarningBlocks(setBorderWarningDistancePacket.getWarningBlocks());
            }
        } finally {
            updatingWorldBorder = false;
        }
    }
}
