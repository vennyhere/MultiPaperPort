package puregero.multipaper;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.util.ArrayList;
import java.util.List;

/**
 * Delayed tasks run on the main thread at the end of a server tick. Replaces Paper's removed
 * CraftScheduler#scheduleInternalTask which MultiPaper used for its internal retries.
 */
public final class MultiPaperScheduler {
    private static final Logger LOGGER = LogManager.getLogger(MultiPaperScheduler.class.getSimpleName());
    private static final List<Task> tasks = new ArrayList<>();
    private static final List<Task> pending = new ArrayList<>();

    private MultiPaperScheduler() {
    }

    public static final class Task {
        private final Runnable runnable;
        private final String name;
        private int ticksRemaining;
        private volatile boolean cancelled;

        private Task(Runnable runnable, int delay, String name) {
            this.runnable = runnable;
            this.ticksRemaining = Math.max(1, delay);
            this.name = name;
        }

        public void cancel() {
            cancelled = true;
        }

        public boolean isCancelled() {
            return cancelled;
        }

        public String getName() {
            return name;
        }
    }

    /**
     * Run the task on the main thread after the given number of ticks (minimum 1)
     */
    public static Task runLater(Runnable runnable, int delayTicks, String name) {
        Task task = new Task(runnable, delayTicks, name);
        synchronized (pending) {
            pending.add(task);
        }
        return task;
    }

    /**
     * Same signature as Paper's removed MCUtil#scheduleTask(int, Runnable)
     */
    public static Task runLater(int delayTicks, Runnable runnable) {
        return runLater(runnable, delayTicks, "MultiPaper task");
    }

    /**
     * Called once per server tick from MultiPaper#tick on the main thread
     */
    static void tick() {
        synchronized (pending) {
            tasks.addAll(pending);
            pending.clear();
        }
        List<Task> toRun = new ArrayList<>();
        tasks.removeIf(task -> {
            if (task.cancelled) return true;
            if (--task.ticksRemaining <= 0) {
                toRun.add(task);
                return true;
            }
            return false;
        });
        for (Task task : toRun) {
            if (task.cancelled) continue;
            try {
                task.runnable.run();
            } catch (Throwable t) {
                LOGGER.error("Error running MultiPaper task " + task.name, t);
            }
        }
    }
}
