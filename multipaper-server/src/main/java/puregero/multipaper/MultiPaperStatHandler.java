package puregero.multipaper;

import puregero.multipaper.util.PooledObjects;
import net.minecraft.stats.Stat;
import net.minecraft.world.entity.player.Player;
import puregero.multipaper.externalserverprotocol.PlayerStatsIncreasePacket;

import java.util.HashMap;

/**
 * Pool all stat increase together and only update other servers of any increases every so often
 */
public class MultiPaperStatHandler {
    private static final HashMap<Player, HashMap<Stat<?>, Integer>> statIncreases = new HashMap<>();
    public static final PooledObjects<HashMap<Stat<?>, Integer>> hashMapPool = new PooledObjects<>(HashMap::new, 1024);

    public static void onStatIncrease(Player player, Stat<?> stat, int value) {
        HashMap<Stat<?>, Integer> stats = statIncreases.computeIfAbsent(player, key -> hashMapPool.acquire());

        int newValue = (int) Math.min((long) stats.getOrDefault(stat, 0) + (long) value, 2147483647L);
        stats.put(stat, newValue);
    }

    /**
     * The statistic now has this value on every server, whatever it was before
     */
    public static void onStatSet(@org.jspecify.annotations.Nullable Player player, Stat<?> stat, int value) {
        if (player == null) {
            return;
        }

        HashMap<Stat<?>, Integer> increases = statIncreases.get(player);
        if (increases != null) {
            increases.remove(stat); // Already included
        }

        HashMap<Stat<?>, Integer> stats = hashMapPool.acquire();
        stats.put(stat, value);
        MultiPaper.broadcastPacketToExternalServers(new PlayerStatsIncreasePacket(player, stats, true));
        stats.clear();
        hashMapPool.release(stats);
    }

    public static void sendIncreases() {
        statIncreases.forEach((player, stats) -> {
            MultiPaper.broadcastPacketToExternalServers(new PlayerStatsIncreasePacket(player, stats, false));

            stats.clear();
            hashMapPool.release(stats);
        });
        statIncreases.clear();
    }
}
