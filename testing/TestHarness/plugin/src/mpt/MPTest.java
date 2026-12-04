package mpt;

import java.util.*;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.command.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.plugin.java.JavaPlugin;

/** Console probe for the acceptance tests. Every reply is one line: "MPT <nonce> key=value;key=value". */
public class MPTest extends JavaPlugin implements Listener {
    private final Map<String, Integer> events = new HashMap<>();

    private long lastTick = 0, worstTick = 0, ticks = 0, ticksSince = System.nanoTime();
    @Override public void onEnable() {
        getServer().getPluginManager().registerEvents(this, this);
        Bukkit.getScheduler().runTaskTimer(this, () -> { long now = System.nanoTime(); if (lastTick != 0) worstTick = Math.max(worstTick, now - lastTick); lastTick = now; ticks++; }, 1, 1);
    }

    private void count(String e) { events.merge(e, 1, Integer::sum); }
    @EventHandler public void on(EntityDamageByEntityEvent e) { count("dmg:" + e.getDamager().getType() + ">" + e.getEntity().getType()); }
    @EventHandler public void on(PlayerTeleportEvent e) { count("tp:" + e.getCause()); }
    @EventHandler public void on(PlayerJoinEvent e) { count("join"); }
    @EventHandler public void on(PlayerQuitEvent e) { count("quit"); }
    @EventHandler public void on(puregero.multipaper.event.player.PlayerJoinExternalServerEvent e) { count("extjoin"); }
    @EventHandler public void on(puregero.multipaper.event.player.PlayerLeaveExternalServerEvent e) { count("extleave"); }
    private final List<String> packEvents = new ArrayList<>();
    @EventHandler public void on(PlayerResourcePackStatusEvent e) { packEvents.add(e.getPlayer().getName() + ":" + e.getID().toString().charAt(7) + ":" + e.getStatus()); }
    @EventHandler public void on(ProjectileHitEvent e) { count("hit:" + e.getEntity().getType()); }

    // A server that lags right after a piston has moved
    private int pistonLag = 0; private boolean pistonMoved = false;
    @EventHandler public void on(org.bukkit.event.block.BlockPistonExtendEvent e) { pistonMoved = true; }
    @EventHandler public void on(com.destroystokyo.paper.event.server.ServerTickEndEvent e) throws InterruptedException { if (pistonMoved && pistonLag > 0) Thread.sleep(pistonLag); pistonMoved = false; }

    private static int total(Inventory inv, Material m) {
        int n = 0;
        for (ItemStack i : inv.getContents()) if (i != null && i.getType() == m) n += i.getAmount();
        return n;
    }

    private static Player player(String name) {
        for (Player p : Bukkit.getAllOnlinePlayers()) if (p.getName().equals(name)) return p;
        return null;
    }

    @Override public boolean onCommand(CommandSender s, Command c, String l, String[] a) {
        String r;
        try { r = run(a); } catch (Throwable t) { t.printStackTrace(); r = "error=" + t; }
        s.sendMessage("MPT " + a[0] + " " + r);
        return true;
    }

    private String run(String[] a) throws Exception {
        switch (a[1]) {
            case "owner": {
                World w = Bukkit.getWorld(a[2]); int x = Integer.parseInt(a[3]), z = Integer.parseInt(a[4]);
                if (!w.isChunkLoaded(x, z)) return "owner=unloaded";
                Chunk ch = w.getChunkAt(x, z);
                return "owner=" + (ch.isLocalChunk() ? "local" : ch.isExternalChunk() ? "external" : "none") + ";server=" + Bukkit.getLocalServerName();
            }
            case "ents": {
                StringBuilder b = new StringBuilder(); int n = 0;
                for (World w : Bukkit.getWorlds()) for (Entity e : w.getEntities()) if (e.getScoreboardTags().contains(a[2])) {
                    Location p = e.getLocation(); n++;
                    b.append(String.format(Locale.ROOT, ";e=%s,%s,%s,%.3f,%.3f,%.3f,%d", e.getUniqueId(), e.getType(), w.getName(), p.getX(), p.getY(), p.getZ(), e.getPassengers().size()));
                }
                return "count=" + n + b;
            }
            case "items": {
                int n = 0; Material m = Material.valueOf(a[2]);
                for (World w : Bukkit.getWorlds()) for (Item i : w.getEntitiesByClass(Item.class)) if (i.getItemStack().getType() == m) n += i.getItemStack().getAmount();
                return "count=" + n;
            }
            case "player": {
                Player p = player(a[2]); if (p == null) return "online=false";
                Material m = a.length > 3 ? Material.valueOf(a[3]) : Material.AIR; Location q = p.getLocation();
                return String.format(Locale.ROOT, "online=true;local=%b;world=%s;x=%.3f;y=%.3f;z=%.3f;health=%.2f;food=%d;xp=%d;inv=%d;ender=%d;cursor=%d;vehicle=%s;gliding=%b;effects=%d;helmet=%s;offhand=%s",
                    p.isLocalPlayer(), p.getWorld().getName(), q.getX(), q.getY(), q.getZ(), p.getHealth(), p.getFoodLevel(), p.getLevel(),
                    total(p.getInventory(), m), total(p.getEnderChest(), m), p.getItemOnCursor().getType() == m ? p.getItemOnCursor().getAmount() : 0,
                    p.getVehicle() == null ? "none" : p.getVehicle().getType(), p.isGliding(), p.getActivePotionEffects().size(),
                    p.getInventory().getHelmet() == null ? "none" : p.getInventory().getHelmet().getType(), p.getInventory().getItemInOffHand().getType());
            }
            case "block": {
                Block b = Bukkit.getWorld(a[2]).getBlockAt(Integer.parseInt(a[3]), Integer.parseInt(a[4]), Integer.parseInt(a[5]));
                String extra = "";
                if (b.getState() instanceof Container c) { int n = 0; for (ItemStack i : c.getInventory().getContents()) if (i != null) n += i.getAmount(); extra = ";items=" + n; }
                if (b.getState() instanceof Sign g) extra = ";line=" + net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer.plainText().serialize(g.getSide(org.bukkit.block.sign.Side.FRONT).line(0));
                return "type=" + b.getType() + ";data=" + b.getBlockData().getAsString().replace(';', ',') + extra;
            }
            case "hash": { // hash of a cuboid, to compare the world between servers
                World w = Bukkit.getWorld(a[2]); long h = 1; int n = 0;
                for (int x = Integer.parseInt(a[3]); x <= Integer.parseInt(a[6]); x++) for (int y = Integer.parseInt(a[4]); y <= Integer.parseInt(a[7]); y++) for (int z = Integer.parseInt(a[5]); z <= Integer.parseInt(a[8]); z++) {
                    h = h * 31 + w.getBlockAt(x, y, z).getBlockData().getAsString().hashCode(); n++;
                }
                return "hash=" + h + ";blocks=" + n;
            }
            case "settwice": { // a layer of a chunk: every block is set now and again 1 to 20 ticks later, at the end of the tick like commands do
                World w = Bukkit.getWorld(a[2]); int x = Integer.parseInt(a[3]), y = Integer.parseInt(a[4]), z = Integer.parseInt(a[5]);
                for (int i = 0; i < 256; i++) w.getBlockAt(x + i % 16, y, z + i / 16).setType(Material.GLASS, false);
                Bukkit.getPluginManager().registerEvents(new Listener() {
                    int tick = 0;
                    @EventHandler public void on(com.destroystokyo.paper.event.server.ServerTickEndEvent e) {
                        for (int i = tick++; i < 256; i += 20) w.getBlockAt(x + i % 16, y, z + i / 16).setType(Material.BRICKS, false);
                        if (tick == 20) HandlerList.unregisterAll(this);
                    }
                }, this);
                return "ok=true";
            }
            case "count": { // blocks of a type in a layer of a chunk
                World w = Bukkit.getWorld(a[2]); int n = 0;
                for (int i = 0; i < 256; i++) if (w.getBlockAt(Integer.parseInt(a[3]) + i % 16, Integer.parseInt(a[4]), Integer.parseInt(a[5]) + i / 16).getType() == Material.valueOf(a[6])) n++;
                return "count=" + n;
            }
            case "dump": { // the blocks of a cuboid, one per line
                World w = Bukkit.getWorld(a[2]); getDataFolder().mkdirs(); java.io.File f = new java.io.File(getDataFolder(), "dump.txt");
                try (var out = new java.io.PrintWriter(f)) { for (int x = Integer.parseInt(a[3]); x <= Integer.parseInt(a[6]); x++) for (int y = Integer.parseInt(a[4]); y <= Integer.parseInt(a[7]); y++) for (int z = Integer.parseInt(a[5]); z <= Integer.parseInt(a[8]); z++) out.println(x + "," + y + "," + z + " " + w.getBlockAt(x, y, z).getBlockData().getAsString()); }
                return "file=" + f.getAbsolutePath();
            }
            case "perf": {
                Runtime rt = Runtime.getRuntime(); if (a.length > 2) System.gc(); int ents = 0, chunks = 0;
                for (World w : Bukkit.getWorlds()) { ents += w.getEntityCount(); chunks += w.getLoadedChunks().length; }
                return String.format(Locale.ROOT, "tps=%.2f;mspt=%.2f;mem=%d;ents=%d;chunks=%d;threads=%d", Bukkit.getTPS()[0], Bukkit.getAverageTickTime(), (rt.totalMemory() - rt.freeMemory()) >> 20, ents, chunks, Thread.activeCount());
            }
            case "events": { String r = "n=" + events.size(); for (var e : events.entrySet()) r += ";" + e.getKey() + "=" + e.getValue(); events.clear(); return r; }
            case "datastorage": {
                if (a.length > 4) { Bukkit.getMultiPaperDataStorage().set(a[3], a[4]); return "ok=1"; }
                return "value=" + Bukkit.getMultiPaperDataStorage().get(a[3]).join();
            }
        }
        return more(a);
    }

    private static Entity tagged(String tag) {
        for (World w : Bukkit.getWorlds()) for (Entity e : w.getEntities()) if (e.getScoreboardTags().contains(tag)) return e;
        throw new IllegalStateException("no entity tagged " + tag);
    }
    private static String loc(Location l) { return l == null ? "none" : l.getWorld().getName() + "," + l.getBlockX() + "," + l.getBlockY() + "," + l.getBlockZ(); }
    private static double d(String v) { return Double.parseDouble(v); }
    private final NamespacedKey key = new NamespacedKey(this, "test");

    private String more(String[] a) throws Exception {
        switch (a[1]) {
            case "pinfo": {
                Player p = player(a[2]); if (p == null) return "online=false";
                return "online=true;id=" + p.getEntityId() + ";listname=" + p.getPlayerListName() + ";respawn=" + loc(p.getRespawnLocation()) + ";camera=" + (p.getGameMode() == GameMode.SPECTATOR && p.getSpectatorTarget() != null ? p.getSpectatorTarget().getName() : "none")
                    + ";stat=" + p.getStatistic(Statistic.JUMP) + ";adv=" + p.getAdvancementProgress(Bukkit.getAdvancement(NamespacedKey.minecraft("story/mine_stone"))).isDone() + ";perm=" + p.hasPermission("mptest.perm")
                    + ";sleeping=" + p.isSleeping() + ";gm=" + p.getGameMode() + ";ping=" + p.getPing();
            }
            case "listname": player(a[2]).setPlayerListName(a[3]); return "ok=1";
            case "stat": player(a[2]).setStatistic(Statistic.CAKE_SLICES_EATEN, Integer.parseInt(a[3])); return "ok=1";
            case "statget": return "value=" + player(a[2]).getStatistic(Statistic.CAKE_SLICES_EATEN);
            case "statadd": player(a[2]).incrementStatistic(Statistic.CAKE_SLICES_EATEN, Integer.parseInt(a[3])); return "ok=1";
            case "advrevoke": { var p = player(a[2]).getAdvancementProgress(Bukkit.getAdvancement(NamespacedKey.minecraft("story/mine_stone"))); for (String c : List.copyOf(p.getAwardedCriteria())) p.revokeCriteria(c); return "ok=1"; }
            case "tick": { var t = Bukkit.getServerTickManager(); return "rate=" + t.getTickRate() + ";frozen=" + t.isFrozen() + ";stepping=" + t.isStepping() + ";sprinting=" + t.isSprinting() + ";time=" + Bukkit.getWorlds().get(0).getGameTime(); }
            case "connect": { // through the proxy, like a server selector plugin
                getServer().getMessenger().registerOutgoingPluginChannel(this, "BungeeCord"); var out = com.google.common.io.ByteStreams.newDataOutput();
                out.writeUTF("Connect"); out.writeUTF(a[3]); player(a[2]).sendPluginMessage(this, "BungeeCord", out.toByteArray()); return "ok=1"; }
            case "pack": { // pack <player> set|add|request|remove|clear [number] [url] [sha1] [required]
                Player p = player(a[2]); UUID id = a.length > 4 ? new UUID(Long.parseLong(a[4]) << 32, 1) : null; byte[] hash = a.length > 6 ? HexFormat.of().parseHex(a[6]) : null; boolean force = a.length > 7 && Boolean.parseBoolean(a[7]);
                switch (a[3]) {
                    case "set" -> p.setResourcePack(id, a[5], hash, "Please", force);
                    case "add" -> p.addResourcePack(id, a[5], hash, "Please", force);
                    case "request" -> p.sendResourcePacks(net.kyori.adventure.resource.ResourcePackRequest.resourcePackRequest().packs(net.kyori.adventure.resource.ResourcePackInfo.resourcePackInfo(id, java.net.URI.create(a[5]), a[6])).required(force).replace(false)
                        .callback((uuid, status, audience) -> packEvents.add("callback:" + uuid.toString().charAt(7) + ":" + status)).build());
                    case "remove" -> p.removeResourcePack(id);
                    case "clear" -> p.clearResourcePacks();
                }
                return "ok=1"; }
            case "packs": { Player p = player(a[2]); String r = "status=" + p.getResourcePackStatus() + ";has=" + p.hasResourcePack() + ";events=" + String.join(",", packEvents); packEvents.clear(); return r; }
            case "setperm": { Player p = player(a[2]); p.addAttachment(this, a[3], Boolean.parseBoolean(a[4])); return "ok=1"; } // the last attachment wins
            case "ticks": { // ticks per second and the longest time between two ticks since the last call
                long now = System.nanoTime(); String r = String.format(Locale.ROOT, "tps=%.1f;worst=%d", ticks * 1e9 / (now - ticksSince), worstTick / 1000000); ticks = 0; worstTick = 0; ticksSince = now; return r; }
            case "light": return "light=" + Bukkit.getWorld(a[2]).getBlockAt(Integer.parseInt(a[3]), Integer.parseInt(a[4]), Integer.parseInt(a[5])).getLightFromBlocks();
            case "mount": return "ok=" + player(a[3]).addPassenger(tagged(a[2]));
            case "lag": { int ms = Integer.parseInt(a[2]); Bukkit.getScheduler().runTask(this, () -> { try { Thread.sleep(ms); } catch (InterruptedException e) { } }); return "ok=1"; }
            case "getblocks": { // blocks in unloaded chunks, like plugins ask for them
                World w = Bukkit.getWorld(a[2]); int x = Integer.parseInt(a[3]), z = Integer.parseInt(a[4]), n = Integer.parseInt(a[5]); long start = System.nanoTime(), worst = 0; StringBuilder types = new StringBuilder();
                for (int i = 0; i < n; i++) { long t = System.nanoTime(); types.append(w.getBlockAt(x + i * 48, 60, z).getType().ordinal()).append(','); worst = Math.max(worst, System.nanoTime() - t); }
                return "ms=" + (System.nanoTime() - start) / 1000000 + ";worst=" + worst / 1000000 + ";types=" + types; }
            case "near": { // entities of a type around a block: near <world> <x> <y> <z> <radius> [type]
                World w = Bukkit.getWorld(a[2]); int n = 0, monsters = 0, own = 0; for (Entity e : w.getNearbyEntities(new Location(w, d(a[3]), d(a[4]), d(a[5])), d(a[6]), d(a[6]), d(a[6]))) { if (a.length < 8 || e.getType().name().equals(a[7])) n++; if (e instanceof Monster) { monsters++; } }
                return "count=" + n + ";monsters=" + monsters; }
            case "gateways": { // the 20 places where gateways appear after the dragon has died
                World w = Bukkit.getWorld("world_the_end"); int n = 0; String first = ""; for (int i = 0; i < 20; i++) { int x = (int) Math.floor(96.0 * Math.cos(2.0 * (-Math.PI + Math.PI / 20 * i))), z = (int) Math.floor(96.0 * Math.sin(2.0 * (-Math.PI + Math.PI / 20 * i))); if (w.getBlockAt(x, 75, z).getType() == Material.END_GATEWAY) { n++; first = x + ",75," + z; } }
                return "count=" + n + ";at=" + first; }
            case "perm": player(a[2]).addAttachment(this, "mptest.perm", true); return "ok=1";
            case "winfo": {
                World w = Bukkit.getWorld(a[2]); int raids = w.getRaids().size();
                String dragon = "none";
                if (w.getEnderDragonBattle() != null) { var b = w.getEnderDragonBattle(); dragon = b.getEnderDragon() == null ? "dead" : String.format(Locale.ROOT, "%.1f", b.getEnderDragon().getHealth()); dragon += ";killed=" + b.hasBeenPreviouslyKilled() + ";portal=" + loc(b.getEndPortalLocation()) + ";bar=" + String.format(Locale.ROOT, "%.3f", b.getBossBar().getProgress()) + ";barplayers=" + b.getBossBar().getPlayers().size(); }
                return "difficulty=" + w.getDifficulty() + ";spawn=" + loc(w.getSpawnLocation()) + ";uuid=" + w.getUID() + ";seed=" + w.getSeed() + ";raids=" + raids + ";raid=" + (raids == 0 ? "none" : w.getRaids().get(0).getStatus() + "," + w.getRaids().get(0).getSpawnedGroups() + "," + w.getRaids().get(0).getTotalHealth()) + ";whitelist=" + Bukkit.hasWhitelist() + ";respawnworld=" + Bukkit.getServer().getRespawnWorld().getName() + ";raining=" + w.hasStorm() + ";sleeping=" + w.getGameRuleValue("minecraft:players_sleeping_percentage") + ";border=" + w.getWorldBorder().getSize() + "," + w.getWorldBorder().getDamageAmount() + "," + w.getWorldBorder().getDamageBuffer() + ";time=" + w.getFullTime() + ";dragon=" + dragon;
            }
            case "poi": { // occupied points of interest near a position
                Object level = Bukkit.getWorld(a[2]).getClass().getMethod("getHandle").invoke(Bukkit.getWorld(a[2]));
                Class<?> bp = Class.forName("net.minecraft.core.BlockPos");
                Object pos = bp.getConstructor(int.class, int.class, int.class).newInstance(Integer.parseInt(a[3]), Integer.parseInt(a[4]), Integer.parseInt(a[5]));
                Object type = level.getClass().getMethod("getPoiManager").invoke(level).getClass().getMethod("getType", bp).invoke(level.getClass().getMethod("getPoiManager").invoke(level), pos);
                return "type=" + (((Optional<?>) type).isPresent() ? "present" : "none") + ";village=" + level.getClass().getMethod("isVillage", bp).invoke(level, pos);
            }
            case "setspawn": { World w = Bukkit.getWorld(a[2]); return "ok=" + w.setSpawnLocation(new Location(w, d(a[3]), d(a[4]), d(a[5]))); }
            case "respawnworld": Bukkit.getServer().setRespawnWorld(Bukkit.getWorld(a[2])); return "ok=1";
            case "pistonlag": pistonLag = Integer.parseInt(a[2]); return "ok=1";
            case "eid": return "id=" + tagged(a[2]).getEntityId() + ";uuid=" + tagged(a[2]).getUniqueId();
            case "vel": tagged(a[2]).setVelocity(new org.bukkit.util.Vector(d(a[3]), d(a[4]), d(a[5]))); return "ok=1";
            case "etp": { Entity e = tagged(a[2]); return "ok=" + e.teleport(new Location(e.getWorld(), d(a[3]), d(a[4]), d(a[5]))); }
            case "pdc": { var c = tagged(a[2]).getPersistentDataContainer(); if (a.length > 3) c.set(key, org.bukkit.persistence.PersistentDataType.STRING, a[3]); return "value=" + c.get(key, org.bukkit.persistence.PersistentDataType.STRING); }
            case "entity": { Entity e = tagged(a[2]); return String.format(Locale.ROOT, "health=%.2f;leashed=%b;target=%s;removed=%b;fire=%d", e instanceof LivingEntity l ? l.getHealth() : -1.0, e instanceof io.papermc.paper.entity.Leashable l && l.isLeashed(), e instanceof Mob m && m.getTarget() != null ? m.getTarget().getName() : "none", e.isDead(), e.getFireTicks()); }
            case "fake": { World w = Bukkit.getWorld(a[2]); w.spawn(new Location(w, d(a[3]), d(a[4]), d(a[5])), ArmorStand.class, e -> { e.setFake(); e.addScoreboardTag(a[6]); }); return "ok=1"; }
            case "mapnew": {
                org.bukkit.map.MapView v = Bukkit.createMap(Bukkit.getWorlds().get(0));
                if (a.length > 2) {
                    v.addRenderer(new org.bukkit.map.MapRenderer() { @Override public boolean isExplorerMap() { return false; } @Override public void render(org.bukkit.map.MapView m, org.bukkit.map.MapCanvas c, Player p) { c.setPixel(3, 5, (byte) 34); } });
                    ItemStack i = new ItemStack(Material.FILLED_MAP); var meta = (org.bukkit.inventory.meta.MapMeta) i.getItemMeta(); meta.setMapView(v); i.setItemMeta(meta);
                    player(a[2]).getInventory().setItemInMainHand(i);
                }
                return "id=" + v.getId();
            }
            case "subs": { // who gets the updates of a chunk, as this server sees it
                Object level = Bukkit.getWorld(a[2]).getClass().getMethod("getHandle").invoke(Bukkit.getWorld(a[2]));
                Object sched = level.getClass().getMethod("moonrise$getChunkTaskScheduler").invoke(level), m = sched.getClass().getField("chunkHolderManager").get(sched);
                Object h = m.getClass().getMethod("getChunkHolder", int.class, int.class).invoke(m, Integer.parseInt(a[3]), Integer.parseInt(a[4]));
                if (h == null) return "holder=none";
                String r = "holder=yes";
                for (String f : new String[]{"externalSubscribers", "externalEntitiesSubscribers"}) { List<String> n = new ArrayList<>(); for (Object o : (Set<?>) h.getClass().getField(f).get(h)) n.add((String) o.getClass().getMethod("getName").invoke(o)); r += ";" + f + "=" + n; }
                Object ec = h.getClass().getMethod("getEntityChunk").invoke(h); return r + ";entitychunk=" + (ec != null);
            }
            case "ledger": { // writes every change of the number of gold ingots to ledger.log, to trace lost or duplicated items
                getDataFolder().mkdirs(); var out = new java.io.PrintWriter(new java.io.FileWriter(new java.io.File(getDataFolder(), "ledger.log")), true);
                Map<String, String> last = new HashMap<>();
                Bukkit.getScheduler().runTaskTimer(this, () -> {
                    Map<String, String> now = new HashMap<>();
                    for (Player p : Bukkit.getAllOnlinePlayers()) { StringBuilder b = new StringBuilder(); int n = 0; for (int i = 0; i < 41; i++) { ItemStack q = p.getInventory().getItem(i); if (q != null && q.getType() == Material.GOLD_INGOT) { n += q.getAmount(); b.append(i).append(':').append(q.getAmount()).append(' '); } } now.put((p.isLocalPlayer() ? "P " : "X ") + p.getName(), n + " [" + b.toString().trim() + "]" + (p.getItemOnCursor().getType() == Material.GOLD_INGOT ? " cursor" + p.getItemOnCursor().getAmount() : "") + (p.getOpenInventory().getTopInventory().getType() == org.bukkit.event.inventory.InventoryType.CHEST ? " open" : "") + (p.isDead() ? " dead" : "")); }
                    for (World w : Bukkit.getWorlds()) for (Item i : w.getEntitiesByClass(Item.class)) if (i.getItemStack().getType() == Material.GOLD_INGOT) now.put("I " + i.getUniqueId(), String.valueOf(i.getItemStack().getAmount()));
                    if (a.length > 4 && Bukkit.getWorlds().get(0).getBlockAt(Integer.parseInt(a[2]), Integer.parseInt(a[3]), Integer.parseInt(a[4])).getState() instanceof Container c) now.put("C chest", String.valueOf(total(c.getInventory(), Material.GOLD_INGOT)));
                    long t = System.currentTimeMillis();
                    for (var e : now.entrySet()) { String o = last.get(e.getKey()); if (!e.getValue().equals(o)) out.println(t + " " + e.getKey() + " " + o + " -> " + e.getValue()); }
                    for (var e : last.entrySet()) if (!now.containsKey(e.getKey())) out.println(t + " " + e.getKey() + " " + e.getValue() + " -> gone");
                    last.clear(); last.putAll(now);
                }, 1, 1);
                return "ok=1";
            }
            case "servers": return "all=" + Bukkit.getAllOnlinePlayers().size() + ";local=" + Bukkit.getLocalOnlinePlayers().size() + ";online=" + Bukkit.getOnlinePlayers().size() + ";max=" + Bukkit.getMaxPlayers();
            case "chunks": { // chunk ownership over an area
                World w = Bukkit.getWorld(a[2]); int l = 0, e = 0, n = 0;
                for (Chunk c : w.getLoadedChunks()) if (c.isLocalChunk()) l++; else if (c.isExternalChunk()) e++; else n++;
                return "local=" + l + ";external=" + e + ";none=" + n;
            }
        }
        return "error=unknown";
    }
}
