import sys; sys.path.insert(0,'tools'); from sub import *
R('M:server/level/ServerPlayer.java','''                // Paper end - Reset shield blocking on dimension change
                return this;''','''                // Paper end - Reset shield blocking on dimension change
                // MultiPaper start
                final ServerLevel sourceLevel = serverLevel;
                final ServerLevel destination = level;
                java.util.List<puregero.multipaper.ExternalServerConnection> serversToCreatePlayerOn = new java.util.ArrayList<>();
                puregero.multipaper.MultiPaper.forEachExternalServer(externalServer -> {
                    if (externalServer.getConnection() != null && externalServer.getConnection().isOpen()) {
                        boolean subscribedToSource = externalServer.getConnection().subscribedWorlds.contains(sourceLevel.getWorld().getName());
                        boolean subscribedToDestination = externalServer.getConnection().subscribedWorlds.contains(destination.getWorld().getName());

                        if (subscribedToSource && subscribedToDestination) {
                            externalServer.getConnection().send(new puregero.multipaper.externalserverprotocol.PlayerChangeDimensionPacket(this, false));
                        } else if (subscribedToDestination) {
                            serversToCreatePlayerOn.add(externalServer.getConnection());
                        } else if (subscribedToSource) {
                            externalServer.getConnection().send(new puregero.multipaper.externalserverprotocol.PlayerRemovePacket(this));
                        }
                    }
                });
                puregero.multipaper.externalserverprotocol.PlayerCreatePacket.sendPlayer(this, serversToCreatePlayerOn.toArray(puregero.multipaper.ExternalServerConnection[]::new));
                // MultiPaper end
                return this;''')
