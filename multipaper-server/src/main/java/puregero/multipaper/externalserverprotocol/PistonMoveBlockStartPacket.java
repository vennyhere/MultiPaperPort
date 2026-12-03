package puregero.multipaper.externalserverprotocol;

import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.Direction;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.piston.MovingPistonBlock;
import net.minecraft.world.level.block.piston.PistonBaseBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.bukkit.Bukkit;
import org.bukkit.World;
import org.bukkit.craftbukkit.CraftWorld;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

import org.jspecify.annotations.Nullable;
import net.minecraft.world.level.block.Block;
import puregero.multipaper.ExternalServer;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

public class PistonMoveBlockStartPacket extends ExternalServerPacket {

    private static final Logger LOGGER = LogManager.getLogger(PistonMoveBlockStartPacket.class.getSimpleName());

    private static final long HEAD_TIMEOUT_MS = 5000;
    private static final Map<GlobalPos, Long> PLACED_HEADS = new HashMap<>(); // Only used on the main thread

    /**
     * We've put the piston's head where the other server's block was. The other server doesn't know that yet: it's going to tell
     * us that its block has been moved away and that there's air now, which must not remove the head.
     */
    public static void onHeadPlaced(ServerLevel level, BlockPos pos) {
        long now = System.currentTimeMillis();
        PLACED_HEADS.values().removeIf(time -> now - time > HEAD_TIMEOUT_MS);
        PLACED_HEADS.put(GlobalPos.of(level.dimension(), pos.immutable()), now);
    }

    public static boolean shouldKeepHead(ServerLevel level, BlockPos pos, BlockState newState) {
        if (PLACED_HEADS.isEmpty() || !newState.isAir()) {
            return false;
        }

        // It may say so twice if it loses the ownership of the chunk at that moment
        GlobalPos globalPos = GlobalPos.of(level.dimension(), pos);
        Long placed = PLACED_HEADS.get(globalPos);
        BlockState currentState = level.getBlockState(pos);
        if (placed != null && System.currentTimeMillis() - placed <= HEAD_TIMEOUT_MS && (currentState.is(Blocks.MOVING_PISTON) || currentState.is(Blocks.PISTON_HEAD))) {
            return true;
        }

        PLACED_HEADS.remove(globalPos);
        return false;
    }

    public static void startBlockMove(ServerLevel level, BlockPos from, BlockPos to, Direction pistonDir, boolean retract) {
        startBlockMove(level, from, to, pistonDir, retract, null);
    }

    public static void startBlockMove(ServerLevel level, BlockPos from, BlockPos to, Direction pistonDir, boolean retract, @Nullable ExternalServer sender) {
        boolean isExternal = sender != null;
        LevelChunk fromChunk = level.getChunkIfLoaded(from);
        LevelChunk toChunk = level.getChunkIfLoaded(to);

        if (isExternal && MultiPaper.isChunkExternal(fromChunk) && fromChunk.moonrise$getChunkHolder().externalOwner == sender) {
            // The piston's server also requests ownership of the chunks, and received it while this packet was on its way.
            // It may have already replaced the moved block with the piston head, so only we still know what was moved.
            BlockState blockState = level.getBlockState(from);
            if (PistonBaseBlock.isPushable(blockState, level, from, retract ? pistonDir : pistonDir.getOpposite(), true, pistonDir)) {
                PistonMoveBlockEndPacket.finishBlockMove(level, from, to, pistonDir, retract, blockState, true);
            }
            return;
        }

        if (MultiPaper.isChunkExternal(fromChunk) && !MultiPaper.isChunkExternal(toChunk)) {
            // Place a moving piston head in our chunk so that it can start ticking and maintain proper timing
            BlockState movingPiston = Blocks.MOVING_PISTON.defaultBlockState().setValue(PistonBaseBlock.FACING, pistonDir);
            level.setBlock(to, movingPiston, Block.UPDATE_NONE | Block.UPDATE_MOVE_BY_PISTON);
            level.setBlockEntity(MovingPistonBlock.newMovingBlockEntity(to, movingPiston, Blocks.AIR.defaultBlockState(), pistonDir, retract, false));
            level.getChunkSource().blockChanged(to);
        }

        if (!MultiPaper.isChunkExternal(fromChunk)) {
            BlockState blockState = level.getBlockState(from);
            if (PistonBaseBlock.isPushable(blockState, level, from, retract ? pistonDir : pistonDir.getOpposite(), true, pistonDir)) {
                PistonMoveBlockEndPacket.finishBlockMove(level, from, to, pistonDir, retract, blockState, isExternal);
                level.setBlock(from, Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE | Block.UPDATE_MOVE_BY_PISTON | Block.UPDATE_SKIP_ON_PLACE);
                level.getChunkSource().blockChanged(from);
            }

            if (isExternal) {
                fromChunk.moonrise$getChunkHolder().vanillaChunkHolder.broadcastChangesToOtherServers(fromChunk);
            }

            return;
        }

        // Ensure any changes have already been sent over before the server executes the piston move
        fromChunk.moonrise$getChunkHolder().vanillaChunkHolder.broadcastChangesToOtherServers(fromChunk);
        toChunk.moonrise$getChunkHolder().vanillaChunkHolder.broadcastChangesToOtherServers(toChunk);

        fromChunk.moonrise$getChunkHolder().externalOwner.getConnection().send(new PistonMoveBlockStartPacket(level, from, to, pistonDir, retract));
    }

    private final UUID worldUUID;
    private final BlockPos from;
    private final BlockPos to;
    private final Direction pistonDir;
    private final boolean retract;

    public PistonMoveBlockStartPacket(ServerLevel level, BlockPos from, BlockPos to, Direction pistonDir, boolean retract) {
        this.worldUUID = level.getWorld().getUID();
        this.from = from;
        this.to = to;
        this.pistonDir = pistonDir;
        this.retract = retract;
    }

    public PistonMoveBlockStartPacket(FriendlyByteBuf in) {
        this.worldUUID = in.readUUID();
        this.from = in.readBlockPos();
        this.to = in.readBlockPos();
        this.pistonDir = in.readEnum(Direction.class);
        this.retract = in.readBoolean();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUUID(this.worldUUID);
        out.writeBlockPos(this.from);
        out.writeBlockPos(this.to);
        out.writeEnum(this.pistonDir);
        out.writeBoolean(this.retract);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> {
            World world = Bukkit.getWorld(this.worldUUID);

            if (!(world instanceof CraftWorld craftWorld)) {
                LOGGER.warn(connection.externalServer.getName() + " tried to move a block in world " + this.worldUUID + ", but we don't have that world loaded");
                return;
            }

            startBlockMove(craftWorld.getHandle(), from, to, pistonDir, retract, connection.externalServer);
        });
    }
}
