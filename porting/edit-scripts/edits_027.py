import sys; sys.path.insert(0,'tools'); from sub import *
F='M:world/food/FoodData.java'
R(F,'''    private void add(int nutrition, float saturationLevel) {
        this.foodLevel = Mth.clamp(nutrition + this.foodLevel, 0, 20);
        this.saturationLevel = Mth.clamp(saturationLevel + this.saturationLevel, 0.0F, (float)this.foodLevel);
    }''','''    // MultiPaper start - sync hunger
    public net.minecraft.server.level.@org.jspecify.annotations.Nullable ServerPlayer multiPaperPlayer;
    private void multiPaperSync() {
        if (this.multiPaperPlayer != null) puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(this.multiPaperPlayer, new puregero.multipaper.externalserverprotocol.PlayerFoodUpdatePacket(this.multiPaperPlayer));
    }
    // MultiPaper end

    private void add(int nutrition, float saturationLevel) {
        this.foodLevel = Mth.clamp(nutrition + this.foodLevel, 0, 20);
        this.saturationLevel = Mth.clamp(saturationLevel + this.saturationLevel, 0.0F, (float)this.foodLevel);
        this.multiPaperSync(); // MultiPaper
    }''')
R(F,'''                this.saturationLevel = Math.max(this.saturationLevel - 1.0F, 0.0F);
            } else if (difficulty != Difficulty.PEACEFUL) {''','''                this.saturationLevel = Math.max(this.saturationLevel - 1.0F, 0.0F);
                this.multiPaperSync(); // MultiPaper
            } else if (difficulty != Difficulty.PEACEFUL) {''')
R(F,'''                if (!event.isCancelled()) {
                    this.foodLevel = event.getFoodLevel();
                }''','''                if (!event.isCancelled()) {
                    this.foodLevel = event.getFoodLevel();
                    this.multiPaperSync(); // MultiPaper
                }''')
R(F,'''    public void setFoodLevel(int foodLevel) {
        this.foodLevel = foodLevel;
    }

    public void setSaturation(float saturationLevel) {
        this.saturationLevel = saturationLevel;
    }''','''    public void setFoodLevel(int foodLevel) {
        this.foodLevel = foodLevel;
        this.multiPaperSync(); // MultiPaper
    }

    public void setSaturation(float saturationLevel) {
        this.saturationLevel = saturationLevel;
        this.multiPaperSync(); // MultiPaper
    }''')
R('M:server/level/ServerPlayer.java','''        this.getEnderChestInventory().addListener(new puregero.multipaper.MultiPaperEnderChestHandler(this)); // MultiPaper''','''        this.getEnderChestInventory().addListener(new puregero.multipaper.MultiPaperEnderChestHandler(this)); // MultiPaper
        this.getFoodData().multiPaperPlayer = this; // MultiPaper - sync hunger''')
