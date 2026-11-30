import sys; sys.path.insert(0,'tools'); from sub import *
PL='M:server/players/'
R(PL+'IpBanList.java','''    public boolean add(IpBanListEntry entry) {
        if (super.add(entry)) {
            if (entry.getUser() != null) {
                this.notificationService.ipBanned(entry);
            }
''','''    public boolean add(IpBanListEntry entry) {
        if (super.add(entry)) {
            if (entry.getUser() != null) {
                this.notificationService.ipBanned(entry);
            }
            puregero.multipaper.externalserverprotocol.BanIpPacket.broadcast(entry.getUser(), entry.getCreated(), entry.getExpires(), entry.getReason(), entry.getSource()); // MultiPaper
''')
R(PL+'IpBanList.java','''        if (super.remove(user)) {
            this.notificationService.ipUnbanned(user);''','''        if (super.remove(user)) {
            this.notificationService.ipUnbanned(user);
            puregero.multipaper.externalserverprotocol.PardonIpPacket.broadcast(user); // MultiPaper''')
R(PL+'ServerOpList.java','''            if (entry.getUser() != null) {
                this.notificationService.playerOped(entry);
            }
''','''            if (entry.getUser() != null) {
                this.notificationService.playerOped(entry);
                puregero.multipaper.externalserverprotocol.OpPlayerPacket.broadcast(entry.getUser().name(), entry.getUser().id(), entry.getLevel().id(), entry.getBypassesPlayerLimit()); // MultiPaper
            }
''')
R(PL+'ServerOpList.java','''            if (serverOpListEntry != null) {
                this.notificationService.playerDeoped(serverOpListEntry);
            }
''','''            if (serverOpListEntry != null) {
                this.notificationService.playerDeoped(serverOpListEntry);
            }
            puregero.multipaper.externalserverprotocol.DeopPlayerPacket.broadcast(user.name(), user.id()); // MultiPaper
''')
SL=PL+'StoredUserList.java'
R(SL,'''        try (BufferedWriter writer = Files.newWriter(this.file, StandardCharsets.UTF_8)) {
            GSON.toJson(jsonArray, GSON.newJsonWriter(writer));
        }
    }''','''        // MultiPaper start - json lists are stored on the master
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {
            puregero.multipaper.MultiPaper.writeJson(this.file.getName(), GSON.toJson(jsonArray));
            return;
        }
        // MultiPaper end
        try (BufferedWriter writer = Files.newWriter(this.file, StandardCharsets.UTF_8)) {
            GSON.toJson(jsonArray, GSON.newJsonWriter(writer));
        }
    }''')
R(SL,'''    public void load() throws IOException {
        if (this.file.exists()) {
            try (BufferedReader reader = Files.newReader(this.file, StandardCharsets.UTF_8)) {
                this.map.clear();
                JsonArray jsonArray = GSON.fromJson(reader, JsonArray.class);''','''    public void load() throws IOException {
        // MultiPaper start - json lists are stored on the master
        final String multiPaperJson = puregero.multipaper.MultiPaper.useMasterRegionStorage() ? puregero.multipaper.MultiPaper.readJson(this.file.getName()) : null;
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage() && (multiPaperJson == null || multiPaperJson.isEmpty())) {
            return;
        }
        // MultiPaper end
        if (multiPaperJson != null || this.file.exists()) { // MultiPaper
            try (java.io.Reader reader = multiPaperJson != null ? new java.io.StringReader(multiPaperJson) : Files.newReader(this.file, StandardCharsets.UTF_8)) { // MultiPaper
                this.map.clear();
                JsonArray jsonArray = GSON.fromJson(reader, JsonArray.class);''')
R(PL+'UserBanList.java','''    public boolean add(UserBanListEntry entry) {
        if (super.add(entry)) {''','''    public boolean add(UserBanListEntry entry) {
        if (super.add(entry)) {
            if (entry.getUser() != null) puregero.multipaper.externalserverprotocol.BanPlayerPacket.broadcast(entry.getUser().name(), entry.getUser().id(), entry.getCreated(), entry.getExpires(), entry.getReason(), entry.getSource()); // MultiPaper''')
R(PL+'UserBanList.java','''    public boolean remove(NameAndId user) {
        if (super.remove(user)) {''','''    public boolean remove(NameAndId user) {
        if (super.remove(user)) {
            puregero.multipaper.externalserverprotocol.PardonPlayerPacket.broadcast(user.name(), user.id()); // MultiPaper''')
R(PL+'UserWhiteList.java','''    public boolean add(UserWhiteListEntry entry) {
''','''    public boolean add(UserWhiteListEntry entry) {
        if (entry.getUser() != null) puregero.multipaper.externalserverprotocol.WhiteListPlayerPacket.broadcast(entry.getUser().name(), entry.getUser().id()); // MultiPaper
''')
R(PL+'UserWhiteList.java','''    public boolean remove(NameAndId user) {
''','''    public boolean remove(NameAndId user) {
        puregero.multipaper.externalserverprotocol.RemoveWhiteListedPlayerPacket.broadcast(user.name(), user.id()); // MultiPaper
''')
R('M:server/dedicated/DedicatedPlayerList.java','''        this.loadUserBanList();
        this.saveUserBanList();
        this.loadIpBanList();
        this.saveIpBanList();
        this.loadOps();
        this.loadWhiteList();
        this.saveOps();
        if (!this.getWhiteList().getFile().exists()) {
            this.saveWhiteList();
        }''','''        // MultiPaper start - why are we saving these if we haven't modified them? (they live on the master)
        this.loadUserBanList();
        if (!puregero.multipaper.MultiPaper.useMasterRegionStorage()) this.saveUserBanList();
        this.loadIpBanList();
        if (!puregero.multipaper.MultiPaper.useMasterRegionStorage()) this.saveIpBanList();
        this.loadOps();
        this.loadWhiteList();
        if (!puregero.multipaper.MultiPaper.useMasterRegionStorage()) this.saveOps();
        if (!puregero.multipaper.MultiPaper.useMasterRegionStorage() && !this.getWhiteList().getFile().exists()) {
            this.saveWhiteList();
        }
        // MultiPaper end''')
