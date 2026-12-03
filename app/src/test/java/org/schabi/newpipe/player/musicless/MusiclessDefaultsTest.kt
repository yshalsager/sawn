package org.schabi.newpipe.player.musicless

import android.app.Application
import android.app.LocaleManager
import android.content.ComponentName
import android.content.Context
import android.content.pm.PackageManager
import android.os.LocaleList
import androidx.appcompat.app.AppCompatDelegate
import androidx.core.os.LocaleListCompat
import androidx.preference.PreferenceManager
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config
import org.schabi.newpipe.R
import org.schabi.newpipe.settings.WizeStreamDefaultPreferences
import org.schabi.newpipe.settings.sponsorblock.SponsorBlockBehavior
import org.schabi.newpipe.settings.sponsorblock.SponsorBlockCategoryConfig
import org.schabi.newpipe.settings.sponsorblock.SponsorBlockCategoryRepository
import org.schabi.newpipe.settings.tabs.HomeStartupTab
import org.schabi.newpipe.settings.tabs.Tab
import org.schabi.newpipe.settings.tabs.TabsJsonHelper

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [28], application = Application::class)
class MusiclessDefaultsTest {
    private val context = RuntimeEnvironment.getApplication()
    private val prefs = PreferenceManager.getDefaultSharedPreferences(context)

    @Before
    @After
    fun reset() {
        prefs.edit().clear().commit()
        AppCompatDelegate.setApplicationLocales(LocaleListCompat.getEmptyLocaleList())
        context.deleteFile("androidx.appcompat.app.AppCompatDelegate.application_locales_record_file")
    }

    @Test
    fun freshInstallGetsForkDefaultsAndRetainsBundledBaseline() {
        MusiclessDefaults.apply(context)
        PreferenceManager.setDefaultValues(context, R.xml.content_settings, true)
        PreferenceManager.setDefaultValues(context, R.xml.video_audio_settings, true)
        PreferenceManager.setDefaultValues(context, R.xml.sponsor_block_settings, true)
        assertTrue(MusiclessPrefs.isOn(context))
        assertTrue(prefs.getBoolean(context.getString(R.string.youtube_restricted_mode_enabled), false))
        assertEquals("ar", prefs.getString(context.getString(R.string.content_language_key), null))
        assertEquals("system", prefs.getString(context.getString(R.string.content_country_key), null))
        assertTrue(prefs.getBoolean(context.getString(R.string.sponsor_block_enable_key), false))
        val enabledCategories = SponsorBlockCategoryConfig.ALL.filter { SponsorBlockCategoryRepository.isEnabled(context, it) }
        assertEquals(listOf(SponsorBlockCategoryConfig.SPONSOR, SponsorBlockCategoryConfig.SELF_PROMO), enabledCategories)
        enabledCategories.forEach {
            assertEquals(SponsorBlockBehavior.SKIP, SponsorBlockCategoryRepository.getBehavior(context, it))
        }
        assertFalse(prefs.getBoolean(context.getString(R.string.show_next_video_key), true))
        assertTrue(prefs.getBoolean(context.getString(R.string.dearrow_enable_key), false))
        assertTrue(prefs.getBoolean(context.getString(R.string.dearrow_thumbnails_key), false))
        assertEquals("ar", prefs.getString(context.getString(R.string.app_language_key), null))
        assertEquals("ar", AppCompatDelegate.getApplicationLocales().toLanguageTags())
        val tabs = TabsJsonHelper.getTabsFromJson(prefs.getString(context.getString(R.string.saved_tabs_key), null))
        assertEquals(
            TabsJsonHelper.getDefaultTabs().filter { it.tabId != Tab.DefaultKioskTab.ID },
            tabs
        )
        assertEquals(Tab.SubscriptionsTab.ID, tabs[HomeStartupTab.startupIndex(context, tabs)].tabId)
        assertTrue(prefs.getBoolean(WizeStreamDefaultPreferences.DEFAULTS_APPLIED_KEY, false))
        assertFalse(prefs.getBoolean(context.getString(R.string.auto_queue_key), true))
    }

    @Test
    fun userAndBackupValuesWinEvenWithoutMarker() {
        prefs.edit()
            .putBoolean(context.getString(R.string.remove_music_key), false)
            .putBoolean(context.getString(R.string.show_next_video_key), true)
            .putBoolean(context.getString(R.string.dearrow_enable_key), false)
            .putBoolean(context.getString(R.string.dearrow_thumbnails_key), false)
            .putBoolean(context.getString(R.string.auto_queue_key), true)
            .putBoolean(context.getString(R.string.youtube_restricted_mode_enabled), false)
            .putString(context.getString(R.string.content_language_key), "fr")
            .putString(context.getString(R.string.content_country_key), "FR")
            .putBoolean(context.getString(R.string.sponsor_block_enable_key), false)
            .putBoolean(context.getString(R.string.sponsor_block_category_self_promo_key), false)
            .putString(SponsorBlockCategoryConfig.SPONSOR.behaviorKey(), SponsorBlockBehavior.MANUAL.value)
            .putString(context.getString(R.string.app_language_key), "en")
            .putString(context.getString(R.string.saved_tabs_key), TabsJsonHelper.getJsonToSave(listOf(Tab.HistoryTab())))
            .commit()
        HomeStartupTab.save(context, Tab.HistoryTab())
        val before = prefs.all
        MusiclessDefaults.apply(context)
        assertEquals(before, prefs.all - "musicless_defaults_applied")
        assertTrue(AppCompatDelegate.getApplicationLocales().isEmpty)
    }

    @Test
    fun initializedRestorePreservesAbsentSettings() {
        prefs.edit().putInt(context.getString(R.string.last_used_preferences_version), 1).commit()
        val before = prefs.all
        MusiclessDefaults.apply(context)
        assertEquals(before, prefs.all - "musicless_defaults_applied")
        assertFalse(MusiclessPrefs.isOn(context))
    }

    @Test
    fun secondRunDoesNotReapplyDefaultsEvenIfKeysWereRemoved() {
        MusiclessDefaults.apply(context)
        prefs.edit().remove(context.getString(R.string.show_next_video_key))
            .remove(context.getString(R.string.youtube_restricted_mode_enabled))
            .remove(context.getString(R.string.content_language_key))
            .remove(context.getString(R.string.sponsor_block_enable_key))
            .remove(context.getString(R.string.sponsor_block_category_self_promo_key))
            .putString(context.getString(R.string.app_language_key), "fr").commit()
        val before = prefs.all
        MusiclessDefaults.apply(context)
        assertEquals(before, prefs.all)
    }

    @Test
    fun markerPresentLeavesEverythingUntouched() {
        prefs.edit().putBoolean("musicless_defaults_applied", true).commit()
        val before = prefs.all
        MusiclessDefaults.apply(context)
        assertEquals(before, prefs.all)
        assertTrue(AppCompatDelegate.getApplicationLocales().isEmpty)
    }

    @Test
    fun explicitSystemLanguageIsNotReplaced() {
        val key = context.getString(R.string.app_language_key)
        val system = context.getString(R.string.default_localization_key)
        prefs.edit().putString(key, system).commit()
        MusiclessDefaults.apply(context)
        assertEquals(system, prefs.getString(key, null))
        assertTrue(AppCompatDelegate.getApplicationLocales().isEmpty)
    }

    @Test
    fun persistedAppCompatLanguageIsNotReplacedBeforeActivityLoadsIt() {
        context.openFileOutput(
            "androidx.appcompat.app.AppCompatDelegate.application_locales_record_file",
            0
        ).use { it.write("<locales application_locales=\"fr\" />".toByteArray()) }
        MusiclessDefaults.apply(context)
        assertTrue(AppCompatDelegate.getApplicationLocales().isEmpty)
        assertFalse(prefs.getString(context.getString(R.string.app_language_key), null) == "ar")
    }

    @Test
    @Config(sdk = [33])
    fun android13SetsFrameworkLocaleWithoutLegacyMigrationKey() {
        val manager = context.getSystemService(LocaleManager::class.java)
        manager.applicationLocales = LocaleList.getEmptyLocaleList()
        MusiclessDefaults.apply(context)
        // Reproduce first-activity sync before AppCompat has an active delegate/locale manager.
        AppCompatDelegate::class.java.getDeclaredMethod("syncLocalesToFramework", Context::class.java)
            .apply { isAccessible = true }.invoke(null, context)
        assertEquals("ar", manager.applicationLocales.toLanguageTags())
        assertFalse(prefs.contains(context.getString(R.string.app_language_key)))
    }

    @Test
    @Config(sdk = [33])
    fun android13RestoredFrameworkLanguageWins() {
        val manager = context.getSystemService(LocaleManager::class.java)
        manager.applicationLocales = LocaleList.forLanguageTags("fr")
        MusiclessDefaults.apply(context)
        AppCompatDelegate::class.java.getDeclaredMethod("syncLocalesToFramework", Context::class.java)
            .apply { isAccessible = true }.invoke(null, context)
        assertEquals("fr", manager.applicationLocales.toLanguageTags())
    }

    @Test
    @Config(sdk = [33])
    fun android13InitializedSystemLanguageIsNotReplaced() {
        val manager = context.getSystemService(LocaleManager::class.java)
        manager.applicationLocales = LocaleList.getEmptyLocaleList()
        context.packageManager.setComponentEnabledSetting(
            ComponentName(context, "androidx.appcompat.app.AppLocalesMetadataHolderService"),
            PackageManager.COMPONENT_ENABLED_STATE_ENABLED,
            PackageManager.DONT_KILL_APP
        )
        MusiclessDefaults.apply(context)
        AppCompatDelegate::class.java.getDeclaredMethod("syncLocalesToFramework", Context::class.java)
            .apply { isAccessible = true }.invoke(null, context)
        assertTrue(manager.applicationLocales.isEmpty)
    }

    @Test
    @Config(sdk = [23])
    fun unsupportedAndroidStillKeepsMusicRemovalOff() {
        assertFalse(MusiclessPrefs.isOn(context))
    }
}
