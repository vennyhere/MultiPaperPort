package puregero.multipaper.util;

import java.util.ArrayDeque;
import java.util.function.Supplier;

/**
 * Small thread-safe object pool, replacing Paper's removed com.destroystokyo.paper.util.pooled.PooledObjects.
 */
public final class PooledObjects<E> {
    private final Supplier<E> creator;
    private final int maxPoolSize;
    private final ArrayDeque<E> pool;

    public PooledObjects(Supplier<E> creator, int maxPoolSize) {
        this.creator = creator;
        this.maxPoolSize = maxPoolSize;
        this.pool = new ArrayDeque<>(Math.min(maxPoolSize, 64));
    }

    public E acquire() {
        E value;
        synchronized (pool) {
            value = pool.pollFirst();
        }
        return value != null ? value : creator.get();
    }

    public void release(E value) {
        synchronized (pool) {
            if (pool.size() < maxPoolSize) {
                pool.addFirst(value);
            }
        }
    }
}
