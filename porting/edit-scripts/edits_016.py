import sys; sys.path.insert(0,'tools'); from sub import *
H='multipaper-server/src/minecraft/java/ca/spottedleaf/moonrise/patches/chunk_system/scheduling/ChunkHolderManager.java'
R(H,'''            // Note: no need to busy wait on the chunk queue, entity load will complete off-main
            boolean interrupted = false;
            while (!isCompleted.get()) {''','''            // Note: no need to busy wait on the chunk queue, entity load will complete off-main
            // MultiPaper start - don't block the main thread, the master's reply may need it
            if (!isCompleted.get() && TickThread.isTickThread()) {
                this.world.getChunkSource().mainThreadProcessor.managedBlock(isCompleted::get);
            }
            // MultiPaper end
            boolean interrupted = false;
            while (!isCompleted.get()) {''')
R(H,'''            // Note: no need to busy wait on the chunk queue, poi load will complete off-main

            boolean interrupted = false;
            while (!isCompleted.get()) {''','''            // Note: no need to busy wait on the chunk queue, poi load will complete off-main
            // MultiPaper start - don't block the main thread, the master's reply may need it
            if (!isCompleted.get() && TickThread.isTickThread()) {
                this.world.getChunkSource().mainThreadProcessor.managedBlock(isCompleted::get);
            }
            // MultiPaper end

            boolean interrupted = false;
            while (!isCompleted.get()) {''')
R('multipaper-server/src/minecraft/java/ca/spottedleaf/moonrise/patches/chunk_system/io/MoonriseRegionFileIO.java','''        }, true, priority);

        try {
            return ret.join();''','''        }, true, priority);

        // MultiPaper start - don't block the main thread, the master's reply may need it
        if (!ret.isDone() && ca.spottedleaf.moonrise.common.util.TickThread.isTickThread()) {
            world.getChunkSource().mainThreadProcessor.managedBlock(ret::isDone);
        }
        // MultiPaper end

        try {
            return ret.join();''')
