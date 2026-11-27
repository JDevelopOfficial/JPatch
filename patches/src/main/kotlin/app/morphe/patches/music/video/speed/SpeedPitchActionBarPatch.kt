package app.morphe.patches.music.video.speed

import app.morphe.patcher.extensions.InstructionExtensions.addInstructions
import app.morphe.patcher.extensions.InstructionExtensions.addInstructionsWithLabels
import app.morphe.patcher.patch.mutableClassDefBy
import app.morphe.patcher.patch.patch
import app.morphe.patcher.util.p0Register
import app.morphe.patches.music.misc.proto.elementProtoParserHookPatch
import app.morphe.patches.music.shared.MusicActivityOnCreateFingerprint
import app.morphe.patches.shared.misc.proto.hookElement

private const val ACTION_BAR = "Lapp/morphe/extension/music/patches/SpeedPitchActionBar;"

val speedPitchActionBarPatch = patch(
    name = "Speed & Pitch action bar button",
    description = "Adds a Speed & Pitch button to the YouTube Music player action bar.",
) {
    dependsOn(playbackSpeedPatch, elementProtoParserHookPatch)
    compatibleWith(compatibilityMusicSpeedPitch)

    execute {
        hookElement("$ACTION_BAR->addButton")

        val activity = MusicActivityOnCreateFingerprint.classDef
        for (name in listOf("onResume", "onPause")) {
            val method = activity.methods.single {
                it.name == name && it.returnType == "V" && it.parameterTypes.isEmpty()
            }
            method.addInstructions(
                0,
                "invoke-static/range { p0 .. p0 }, $ACTION_BAR->$name(Landroid/app/Activity;)V"
            )
        }

        // Both routes receive the native Innertube command. Read the verified
        // ShowEngagementPanelEndpoint extension and consume only the local panel tag.
        for (owner in listOf("Lkbe;", "Lapeq;")) {
            val method = mutableClassDefBy(owner).methods.single {
                it.name == "c" && it.returnType == "V" &&
                    it.parameterTypes == listOf("Lbqlf;", "Ljava/util/Map;")
            }
            check(method.p0Register in 2..14) { "Unexpected Music command register layout" }
            method.addInstructionsWithLabels(
                0,
                """
                    if-eqz p1, :stock
                    sget-object v0, Lccoo;->b:Lbnij;
                    iget-object v0, v0, Lbnij;->d:Lbnii;
                    iget-object v1, p1, Lbnig;->j:Lbnhx;
                    invoke-virtual { v1, v0 }, Lbnhx;->k(Lbnii;)Ljava/lang/Object;
                    move-result-object v0
                    instance-of v1, v0, Lccoo;
                    if-eqz v1, :stock
                    check-cast v0, Lccoo;
                    invoke-static { v0 }, Laoyd;->d(Lccoo;)Ljava/lang/String;
                    move-result-object v0
                    invoke-static { v0 }, $ACTION_BAR->handlePanelTag(Ljava/lang/String;)Z
                    move-result v0
                    if-eqz v0, :stock
                    return-void
                    :stock
                    nop
                """
            )
        }
    }
}
