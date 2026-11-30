import java.util.Locale

pluginManagement {
    repositories {
        gradlePluginPortal()
        maven("https://repo.papermc.io/repository/maven-public/")
    }
}

plugins {
    id("org.gradle.toolchains.foojay-resolver-convention") version "1.0.0"
}

rootProject.name = "multipaper"

for (name in listOf("MultiPaper-MasterMessagingProtocol", "MultiPaper-Master")) {
    val projName = name.lowercase(Locale.ENGLISH)
    include(projName)
    findProject(":$projName")!!.projectDir = file(name)
}

// The patched server/api projects only exist after `./gradlew applyAllPatches`
for (name in listOf("multipaper-api", "multipaper-server")) {
    if (file("$name/build.gradle.kts").exists()) {
        include(name)
    }
}
