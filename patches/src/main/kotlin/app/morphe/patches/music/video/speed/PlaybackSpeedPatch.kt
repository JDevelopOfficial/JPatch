/*
 * Copyright 2026 Morphe.
 * https://github.com/MorpheApp/morphe-patches/pull/3295
 *
 * See the included NOTICE file for GPLv3 Section 7 terms that apply to this code.
 */

package app.morphe.patches.music.video.speed

import app.morphe.patcher.extensions.InstructionExtensions.addInstructionsWithLabels
import app.morphe.patcher.patch.ApkFileType
import app.morphe.patcher.patch.AppTarget
import app.morphe.patcher.patch.Compatibility
import app.morphe.patcher.patch.packageMetadata
import app.morphe.patcher.patch.patch
import app.morphe.patches.music.video.information.musicVideoInformationPatch
import app.morphe.patches.music.video.information.musicVideoTimeHook
import app.morphe.patches.youtube.video.information.addExoPlayerHooks
import app.morphe.patches.music.shared.Constants.COMPATIBILITY_YOUTUBE_MUSIC
import app.morphe.patcher.util.addPatchInterface
import app.morphe.patches.shared.misc.videoinformation.PlaybackParametersSetterFingerprint
import app.morphe.patches.shared.misc.videoinformation.PlaybackParametersToStringFingerprint
import app.morphe.util.addInstructionsAtControlFlowLabel
import app.morphe.util.findInstructionIndicesReversedOrThrow
import com.android.tools.smali.dexlib2.Opcode
import com.android.tools.smali.dexlib2.iface.instruction.ReferenceInstruction
import com.android.tools.smali.dexlib2.iface.reference.FieldReference
import app.morphe.patches.music.misc.extension.sharedExtensionPatch
import app.morphe.patches.music.misc.settings.PreferenceScreen
import app.morphe.patches.music.misc.settings.settingsPatch
import app.morphe.patches.shared.misc.settings.preference.NonInteractivePreference
import app.morphe.patches.shared.misc.settings.preference.SwitchPreference
import app.morphe.patches.shared.misc.settings.preference.noTitleUnsortedPreferenceCategory

private const val EXTENSION_CLASS =
    "Lapp/morphe/extension/music/patches/PlaybackSpeedPatch;"

internal val compatibilityMusicSpeedPitch = Compatibility(
    name = "YouTube Music",
    packageName = "com.google.android.apps.youtube.music",
    apkFileType = ApkFileType.APK_REQUIRED,
    appIconColor = 0xFF0000,
    signatures = COMPATIBILITY_YOUTUBE_MUSIC.signatures,
    targets = listOf(AppTarget(version = "9.30.53", minSdk = 26)),
)

val playbackSpeedPatch = patch(
    name = "Playback speed",
    description = "Adds options to change the playback speed and pitch of tracks.",
) {
    dependsOn(
        sharedExtensionPatch,
        settingsPatch,
        musicVideoInformationPatch,
    )

    compatibleWith(COMPATIBILITY_YOUTUBE_MUSIC)

    execute {
        PreferenceScreen.PLAYER.addPreferences(
            noTitleUnsortedPreferenceCategory(
                NonInteractivePreference(
                    key = "morphe_music_playback_speed",
                    tag = "app.morphe.extension.shared.settings.preference.SeekBarPreference",
                    selectable = true
                ),
                NonInteractivePreference(
                    key = "morphe_music_playback_pitch",
                    tag = "app.morphe.extension.shared.settings.preference.SeekBarPreference",
                    selectable = true
                ),
                SwitchPreference("morphe_music_playback_speed_change_pitch")
            )
        )

        if (packageMetadata.versionName == "9.30.53") {
            hookMusicPlayer()
        } else {
            val legacy = "Lapp/morphe/extension/music/patches/LegacyPlaybackSpeedPatch;"
            addExoPlayerHooks(legacy)
            musicVideoTimeHook(legacy, "setVideoTime")
        }
    }
}

private val PLAYER_INTERFACE = EXTENSION_CLASS.removeSuffix(";") + "\$Player;"

private fun hookMusicPlayer() {
    val match = PlaybackParametersToStringFingerprint
    val parameters = match.classDef.type
    val speed = match.instructionMatches.first().fieldReference
    val pitch = match.instructionMatches.last().fieldReference
    val setter = PlaybackParametersSetterFingerprint.method
    val player = PlaybackParametersSetterFingerprint.classDef
    // Verified against the ExoPlayer application-thread guard in 9.30.53.
    val guard = player.methods.single { it.name == "ad" && it.parameterTypes.isEmpty() && it.returnType == "V" }
    val looper = guard.implementation!!.instructions
        .mapNotNull { (it as? ReferenceInstruction)?.reference as? FieldReference }
        .first { it.definingClass == player.type && it.type == "Landroid/os/Looper;" }
    val getter = player.methods.single {
        it.parameterTypes.isEmpty() && it.returnType == parameters && it.name == "u"
    }

    check(setter.implementation!!.registerCount == 12) { "Unexpected Music playback setter register layout" }
    setter.addInstructionsWithLabels(
        0,
        """
            iget v0, p1, $speed
            iget v1, p1, $pitch
            invoke-static { p0, v0, v1 }, $EXTENSION_CLASS->resolve(${PLAYER_INTERFACE}FF)[F
            move-result-object v0
            if-eqz v0, :original
            const/4 v1, 0x0
            aget v2, v0, v1
            const/4 v1, 0x1
            aget v1, v0, v1
            new-instance p1, $parameters
            invoke-direct { p1, v2, v1 }, $parameters-><init>(FF)V
            :original
            nop
        """
    )

    player.addPatchInterface(
        PLAYER_INTERFACE, "patch_getSpeedPitchLooper",
        """
            iget-object v0, p0, $looper
            return-object v0
        """
    )
    player.addPatchInterface(
        PLAYER_INTERFACE, "patch_getSpeedPitch",
        """
            invoke-virtual { p0 }, ${player.type}->${getter.name}()$parameters
            move-result-object v0
            const/4 v1, 0x2
            new-array v1, v1, [F
            iget v2, v0, $speed
            const/4 v3, 0x0
            aput v2, v1, v3
            iget v2, v0, $pitch
            const/4 v3, 0x1
            aput v2, v1, v3
            return-object v1
        """
    )
    player.addPatchInterface(
        PLAYER_INTERFACE, "patch_setSpeedPitch",
        """
            new-instance v0, $parameters
            invoke-direct { v0, p1, p2 }, $parameters-><init>(FF)V
            invoke-virtual { p0, v0 }, ${player.type}->${setter.name}($parameters)V
            return-void
        """
    )

    val constructor = player.methods.single { it.name == "<init>" }
    check(constructor.implementation!!.registerCount == 34 && constructor.parameterTypes.size == 1) {
        "Unexpected Music player constructor register layout"
    }
    constructor.findInstructionIndicesReversedOrThrow(Opcode.RETURN_VOID).forEach { index ->
        constructor.addInstructionsAtControlFlowLabel(
            index,
            "invoke-static/range { p0 .. p0 }, $EXTENSION_CLASS->initialize($PLAYER_INTERFACE)V"
        )
    }
}
