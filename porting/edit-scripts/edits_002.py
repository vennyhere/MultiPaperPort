import sys; sys.path.insert(0,'tools'); from sub import *
R('C:command/CraftCommandMap.java','''        super(server, io.papermc.paper.command.brigadier.bukkit.BukkitBrigForwardingMap.INSTANCE);
    }
''','''        super(server, io.papermc.paper.command.brigadier.bukkit.BukkitBrigForwardingMap.INSTANCE);
        this.setDefaultCommands(); // MultiPaper
    }

    // MultiPaper start
    @Override
    public synchronized void clearCommands() {
        super.clearCommands();

        this.setDefaultCommands();
    }

    private void setDefaultCommands() {
        this.register("multipaper", new puregero.multipaper.commands.MPDebugCommand("mpdebug"));
        this.register("multipaper", new puregero.multipaper.commands.ServersCommand("servers"));
        this.register("multipaper", new puregero.multipaper.commands.MPMapCommand("mpmap"));
        this.register("multipaper", new puregero.multipaper.commands.SListCommand("slist"));
        this.register("multipaper", new puregero.multipaper.commands.EntitiesMapCommand("entitiesmap"));
    }
    // MultiPaper end
''')
