import sys; sys.path.insert(0,'tools'); from sub import *
I='M:world/item/ItemStack.java'
R(I,'''    PatchedDataComponentMap components;
    private @Nullable Entity entityRepresentation;''','''    PatchedDataComponentMap components;
    private @Nullable Entity entityRepresentation;
    // MultiPaper start - track changes to items in player inventories so they can be synced to other servers
    public boolean dirty = true;
    public puregero.multipaper.@Nullable MultiPaperItemListener listeningComponent;

    public void markDirty() {
        if (this == EMPTY) return;
        final puregero.multipaper.MultiPaperItemListener listener = this.listeningComponent;
        if (listener == null || listener.markDirty()) {
            this.dirty = true;
        }
    }
    // MultiPaper end''')
R(I,'''    public void restorePatch(DataComponentPatch datacomponentpatch) {
        this.components.restorePatch(datacomponentpatch);
    }''','''    public void restorePatch(DataComponentPatch datacomponentpatch) {
        this.components.restorePatch(datacomponentpatch);
        this.markDirty(); // MultiPaper
    }''')
R(I,'''    public <T> @Nullable T set(DataComponentType<T> component, @Nullable T value) {
        return this.components.set(component, value);
    }

    public <T> @Nullable T set(TypedDataComponent<T> component) {
        return this.components.set(component);
    }''','''    public <T> @Nullable T set(DataComponentType<T> component, @Nullable T value) {
        this.markDirty(); // MultiPaper
        return this.components.set(component, value);
    }

    public <T> @Nullable T set(TypedDataComponent<T> component) {
        this.markDirty(); // MultiPaper
        return this.components.set(component);
    }''')
R(I,'''    public <T> @Nullable T remove(DataComponentType<? extends T> component) {
        return this.components.remove(component);
    }

    public void applyComponentsAndValidate(DataComponentPatch components) {
        DataComponentPatch patch = this.components.asPatch();''','''    public <T> @Nullable T remove(DataComponentType<? extends T> component) {
        this.markDirty(); // MultiPaper
        return this.components.remove(component);
    }

    public void applyComponentsAndValidate(DataComponentPatch components) {
        this.markDirty(); // MultiPaper
        DataComponentPatch patch = this.components.asPatch();''')
R(I,'''    public void applyComponents(DataComponentPatch components) {
        this.components.applyPatch(components);
    }

    public void applyComponents(DataComponentMap components) {
        this.components.setAll(components);
    }''','''    public void applyComponents(DataComponentPatch components) {
        this.components.applyPatch(components);
        this.markDirty(); // MultiPaper
    }

    public void applyComponents(DataComponentMap components) {
        this.components.setAll(components);
        this.markDirty(); // MultiPaper
    }''')
R(I,'''        this.applyComponents(patch);
        // Paper end - change base component prototype
    }''','''        this.applyComponents(patch);
        // Paper end - change base component prototype
        this.markDirty(); // MultiPaper
    }''')
R(I,'''    public void setCount(int count) {
        this.count = count;''','''    public void setCount(int count) {
        this.count = count;
        this.markDirty(); // MultiPaper''')
V='M:world/entity/player/Inventory.java'
R(V,'''    private final NonNullList<ItemStack> items = NonNullList.withSize(36, ItemStack.EMPTY);''','''    public final puregero.multipaper.NonNullListFilter<ItemStack> items; // MultiPaper - Filter the inventory and sync it with other servers''')
R(V,'''    public Inventory(Player player, EntityEquipment equipment) {
        this.player = player;
        this.equipment = equipment;
    }''','''    public Inventory(Player player, EntityEquipment equipment) {
        this.player = player;
        this.equipment = equipment;
        this.items = puregero.multipaper.NonNullListFilter.withSize(36, ItemStack.EMPTY, player, "items"); // MultiPaper - Filter the inventory and sync it with other servers
        this.equipment.multiPaperListener = new puregero.multipaper.EquipmentFilter(player, equipment); // MultiPaper - sync armor and offhand with other servers
    }''')
R(V,'''    public ItemStack removeItem(int index, int count) {
        if (index < this.items.size()) {
            return ContainerHelper.removeItem(this.items, index, count);''','''    public ItemStack removeItem(int index, int count) {
        if (index < this.items.size()) {
            this.items.markDirty(index); // MultiPaper
            return ContainerHelper.removeItem(this.items, index, count);''')
E='M:world/entity/EntityEquipment.java'
R(E,'''    public ItemStack set(EquipmentSlot slot, ItemStack stack) {
        return Objects.requireNonNullElse(this.items.put(slot, stack), ItemStack.EMPTY);
    }''','''    public puregero.multipaper.@org.jspecify.annotations.Nullable EquipmentFilter multiPaperListener; // MultiPaper - player equipment sync

    public ItemStack set(EquipmentSlot slot, ItemStack stack) {
        if (this.multiPaperListener != null) this.multiPaperListener.onSet(slot, stack); // MultiPaper - player equipment sync
        return Objects.requireNonNullElse(this.items.put(slot, stack), ItemStack.EMPTY);
    }''')
