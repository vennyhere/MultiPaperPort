import sys; sys.path.insert(0,'tools'); from sub import *
C='C:CraftServer.java'
R(C,'''    private final Map<String, World> worlds = new LinkedHashMap<>();''','''    private final Map<String, World> worlds = new LinkedHashMap<>();
    private final Map<UUID, World> worldsByUUID = new it.unimi.dsi.fastutil.objects.Object2ObjectLinkedOpenHashMap<>(); // MultiPaper - optimize getWorld(UUID)''')
R(C,'''    private final Object2IntOpenHashMap<SpawnCategory> spawnCategoryLimit = new Object2IntOpenHashMap<>();''','''    private final Object2IntOpenHashMap<SpawnCategory> spawnCategoryLimit = new Object2IntOpenHashMap<>();
    private final puregero.multipaper.CraftMultiPaperNotificationManager multipaperNotificationManager = new puregero.multipaper.CraftMultiPaperNotificationManager(); // MultiPaper
    private final puregero.multipaper.CraftMultiPaperDataStorage multipaperDataStorage = new puregero.multipaper.CraftMultiPaperDataStorage(); // MultiPaper
    public static final ThreadLocal<Boolean> MULTIPAPER_IN_TAB_COMPLETION = ThreadLocal.withInitial(() -> Boolean.FALSE); // MultiPaper''')
R(C,'''    private final List<CraftPlayer> playerView;''','''    private final List<CraftPlayer> playerView;
    private final List<CraftPlayer> localPlayerView; // MultiPaper''')
R(C,'''        this.playerView = Collections.unmodifiableList(Lists.transform(playerList.players, new Function<ServerPlayer, CraftPlayer>() {
            @Override
            public CraftPlayer apply(ServerPlayer player) {
                return player.getBukkitEntity();
            }
        }));''','''        this.playerView = Collections.unmodifiableList(Lists.transform(playerList.players, new Function<ServerPlayer, CraftPlayer>() {
            @Override
            public CraftPlayer apply(ServerPlayer player) {
                return player.getBukkitEntity();
            }
        }));
        // MultiPaper start
        this.localPlayerView = Collections.unmodifiableList(Lists.transform(playerList.localPlayers, new Function<ServerPlayer, CraftPlayer>() {
            @Override
            public CraftPlayer apply(ServerPlayer player) {
                return player.getBukkitEntity();
            }
        }));
        // MultiPaper end''')
R(C,'''    public List<CraftPlayer> getOnlinePlayers() {
        return this.playerView;
    }''','''    // MultiPaper start
    public List<CraftPlayer> getOnlinePlayers() {
        if (MULTIPAPER_IN_TAB_COMPLETION.get()) {
            // If we're tab-completing, we probably want all the players instead of just the ones on our server.
            return this.getAllOnlinePlayers();
        } else {
            return this.getLocalOnlinePlayers();
        }
    }

    @Override
    public List<CraftPlayer> getLocalOnlinePlayers() {
        return this.localPlayerView;
    }

    @Override
    public List<CraftPlayer> getAllOnlinePlayers() {
        return this.playerView;
    }
    // MultiPaper end''')
fp=path(C); s=open(fp,encoding='utf-8',newline='').read()
s=s.replace('''        for (Player player : this.getOnlinePlayers()) {
            if (player.getName().toLowerCase''','''        for (Player player : this.getAllOnlinePlayers()) { // MultiPaper
            if (player.getName().toLowerCase''',1)
s=s.replace('''        for (Player iterPlayer : this.getOnlinePlayers()) {''','''        for (Player iterPlayer : this.getAllOnlinePlayers()) { // MultiPaper''',1)
s=s.replace('''        players.addAll(this.getOnlinePlayers());''','''        players.addAll(this.getAllOnlinePlayers()); // MultiPaper''',1)
s=s.replace('''            for (Player player : CraftServer.this.getOnlinePlayers()) {''','''            for (Player player : CraftServer.this.getAllOnlinePlayers()) { // MultiPaper''')
open(fp,'w',encoding='utf-8',newline='').write(s)
R(C,'''            CraftDefaultPermissions.registerCorePermissions();
            if (!io.papermc.paper.configuration.GlobalConfiguration.get().misc.loadPermissionsYmlBeforePlugins) this.loadCustomPermissions();''','''            CraftDefaultPermissions.registerCorePermissions();
            puregero.multipaper.permissions.MultiPaperPermissions.registerCorePermissions(); // MultiPaper
            if (!io.papermc.paper.configuration.GlobalConfiguration.get().misc.loadPermissionsYmlBeforePlugins) this.loadCustomPermissions();''') or None
R(C,'''    public ServicesManager getServicesManager() {
        return this.servicesManager;
    }''','''    public ServicesManager getServicesManager() {
        return this.servicesManager;
    }

    // MultiPaper start
    @Override
    public puregero.multipaper.CraftMultiPaperNotificationManager getMultiPaperNotificationManager() {
        return this.multipaperNotificationManager;
    }

    @Override
    public String getLocalServerName() {
        return puregero.multipaper.config.MultiPaperConfiguration.get().masterConnection.myName;
    }

    @Override
    public puregero.multipaper.MultiPaperDataStorage getMultiPaperDataStorage() {
        return this.multipaperDataStorage;
    }
    // MultiPaper end''')
R(C,'''        this.worlds.remove(world.getName().toLowerCase(Locale.ROOT));''','''        this.worldsByUUID.remove(world.getUID()); // MultiPaper - optimize getWorld(UUID)
        this.worlds.remove(world.getName().toLowerCase(Locale.ROOT));''')
R(C,'''    public World getWorld(UUID uid) {
        for (World world : this.worlds.values()) {''','''    public World getWorld(UUID uid) {
        if (true) return this.worldsByUUID.get(uid); // MultiPaper - optimize getWorld(UUID)
        for (World world : this.worlds.values()) {''')
R(C,'''        this.worlds.put(world.getName().toLowerCase(Locale.ROOT), world);
    }''','''        this.worldsByUUID.put(world.getUID(), world); // MultiPaper - optimize getWorld(UUID)
        this.worlds.put(world.getName().toLowerCase(Locale.ROOT), world);
        puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(new puregero.multipaper.externalserverprotocol.SubscribeToWorldPacket(world.getName())); // MultiPaper
    }''')
B='P:io/papermc/paper/command/brigadier/bukkit/BukkitCommandNode.java'
R(B,'''            try {
                results = this.command.tabComplete(sender, this.literal, args, pos.clone());''','''            final boolean multiPaperWasInTabCompletion = org.bukkit.craftbukkit.CraftServer.MULTIPAPER_IN_TAB_COMPLETION.get(); // MultiPaper
            org.bukkit.craftbukkit.CraftServer.MULTIPAPER_IN_TAB_COMPLETION.set(Boolean.TRUE); // MultiPaper - plugins tab completing player names want all players
            try {
                results = this.command.tabComplete(sender, this.literal, args, pos.clone());''')
R(B,'''            if (sender instanceof final Player player) {
                TabCompleteEvent tabEvent = new org.bukkit.event.server.TabCompleteEvent(player, builder.getInput(), results != null ? results : new ArrayList<>(), true, pos); // Paper - AsyncTabCompleteEvent
                if (!tabEvent.callEvent()) {
                    results = null;
                } else {
                    results = tabEvent.getCompletions();
                }
            }''','''            try { // MultiPaper
            if (sender instanceof final Player player) {
                TabCompleteEvent tabEvent = new org.bukkit.event.server.TabCompleteEvent(player, builder.getInput(), results != null ? results : new ArrayList<>(), true, pos); // Paper - AsyncTabCompleteEvent
                if (!tabEvent.callEvent()) {
                    results = null;
                } else {
                    results = tabEvent.getCompletions();
                }
            }
            } finally { org.bukkit.craftbukkit.CraftServer.MULTIPAPER_IN_TAB_COMPLETION.set(multiPaperWasInTabCompletion); } // MultiPaper''')
