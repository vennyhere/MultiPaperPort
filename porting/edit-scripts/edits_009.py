import sys; sys.path.insert(0,'tools'); from sub import *
R('M:server/level/ServerLevel.java','''        if (captureBlockStates) { return; } // Paper - Cancel all physics during placement
        this.updateNeighborsAt(pos, block, ExperimentalRedstoneUtils.initialOrientation(this, null, null));''','''        if (captureBlockStates) { return; } // Paper - Cancel all physics during placement
        // MultiPaper start - run neighbour updates later if we're handling block changes from another server
        if (puregero.multipaper.MultiPaperChunkHandler.blockUpdateChunk != null) {
            io.papermc.paper.util.MCUtil.ensureMain(() -> this.updateNeighborsAt(pos, block, ExperimentalRedstoneUtils.initialOrientation(this, null, null)));
            return;
        }
        // MultiPaper end - run neighbour updates later if we're handling block changes from another server
        this.updateNeighborsAt(pos, block, ExperimentalRedstoneUtils.initialOrientation(this, null, null));''')
R('M:world/level/Level.java','''            } else if (runsNormally && this.shouldTickBlocksAt(tickingBlockEntity.getPos())) {
                tickingBlockEntity.tick();''','''            } else if (runsNormally && this.shouldTickBlocksAt(tickingBlockEntity.getPos())) {
                if (!puregero.multipaper.MultiPaperChunkHandler.shouldTick(this, tickingBlockEntity.getPos())) continue; // MultiPaper - only tick block entities in chunks we own
                tickingBlockEntity.tick();''')
