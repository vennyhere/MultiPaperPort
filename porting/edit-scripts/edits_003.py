import sys; sys.path.insert(0,'tools'); from sub import *
F='P:io/papermc/paper/configuration/Configurations.java'
R(F,'''    protected G initializeGlobalConfiguration(final RegistryAccess registryAccess,''','''    // MultiPaper start - allow command line override
    private void setFromProperties(String prefix, ConfigurationNode node) {
        for (java.util.Map.Entry<Object, Object> property : System.getProperties().entrySet()) {
            if (property.getKey().toString().startsWith(prefix)) {
                String key = property.getKey().toString().substring(prefix.length());
                try {
                    node.node((Object[]) key.split("\\.")).set(property.getValue());
                } catch (SerializationException e) {
                    e.printStackTrace();
                }
            }
        }
    }
    // MultiPaper end - allow command line override

    protected G initializeGlobalConfiguration(final RegistryAccess registryAccess,''')
R(F,'''        this.applyWorldConfigTransformations(contextMap, node, null);
        final W instance''','''        this.applyWorldConfigTransformations(contextMap, node, null);
        this.setFromProperties("paper.world.defaults.", node); // MultiPaper - allow command line override
        final W instance''')
S='P:org/spigotmc/SpigotConfig.java'
R(S,'''    private static boolean getBoolean(String path, boolean def) {
''','''    private static boolean getBoolean(String path, boolean def) {
        if (System.getProperty("spigot." + path) != null) return Boolean.getBoolean("spigot." + path); // MultiPaper
''')
R(S,'''    private static int getInt(String path, int def) {
''','''    private static int getInt(String path, int def) {
        if (System.getProperty("spigot." + path) != null) return Integer.getInteger("spigot." + path); // MultiPaper
''')
R(S,'''    private static String getString(String path, String def) {
''','''    private static String getString(String path, String def) {
        if (System.getProperty("spigot." + path) != null) return System.getProperty("spigot." + path); // MultiPaper
''')
R(S,'''    private static double getDouble(String path, double def) {
''','''    private static double getDouble(String path, double def) {
        if (System.getProperty("spigot." + path) != null) return Double.parseDouble(System.getProperty("spigot." + path)); // MultiPaper
''')
W='P:org/spigotmc/SpigotWorldConfig.java'
def w(sig, conv):
    R(W, sig + '\n', sig + f'''
        if (System.getProperty("spigot.world-settings." + this.worldName + "." + path) != null) return {conv('"spigot.world-settings." + this.worldName + "." + path')}; // MultiPaper
        if (!this.config.contains("world-settings." + this.worldName + "." + path) && System.getProperty("spigot.world-settings.default." + path) != null) return {conv('"spigot.world-settings.default." + path')}; // MultiPaper
''')
w('    public boolean getBoolean(String path, boolean def) {', lambda k: f'Boolean.getBoolean({k})')
w('    public double getDouble(String path, double def) {', lambda k: f'Double.parseDouble(System.getProperty({k}))')
w('    public int getInt(String path, int def, boolean setDef) {', lambda k: f'Integer.getInteger({k})')
w('    public String getString(String path, String def) {', lambda k: f'System.getProperty({k})')
