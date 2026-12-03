package org.schabi.newpipe.player.musicless

import com.grack.nanojson.JsonArray
import com.grack.nanojson.JsonObject

internal object MusiclessUpdates {
    const val RELEASES_URL = "https://api.github.com/repos/yshalsager/sawn/releases"
    val revisionPattern = Regex("^v?(\\d+)\\.(\\d+)\\.(\\d+)-(?:m|(?:sawn|musicless)\\.)(\\d+)$")

    fun selectApk(assets: JsonArray, version: String, supportedAbis: List<String>): JsonObject? {
        val abi = supportedAbis.firstOrNull { it in setOf("arm64-v8a", "armeabi-v7a", "x86_64") } ?: return null
        val releaseVersion = version.trim().removePrefix("v").removePrefix("V")
        val baseNames = listOf("sawn_v$releaseVersion", "wizestream-musicless_v$releaseVersion", "wizestream_v$releaseVersion")
        // Prefer fork names; only ARM devices may fall back to an unsuffixed ARM universal APK.
        val expectedNames = baseNames.flatMap { baseName ->
            if (abi == "x86_64") listOf("${baseName}_$abi.apk") else listOf("${baseName}_$abi.apk", "$baseName.apk")
        }
        return expectedNames.firstNotNullOfOrNull { expectedName ->
            assets.filterIsInstance<JsonObject>().firstOrNull { asset ->
                asset.getString("name", "")?.equals(expectedName, ignoreCase = true) == true
            }
        }
    }
}
