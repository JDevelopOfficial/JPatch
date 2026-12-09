package app.morphe.extension.music.patches;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertSame;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import com.google.protobuf.ByteString;

import org.junit.Test;

import app.morphe.extension.shared.innertube.IconOuterClass.YTIconType;
import app.morphe.extension.shared.innertube.MusicVideoActionBarElementOuterClass.ActionBarButtonState;
import app.morphe.extension.shared.innertube.MusicVideoActionBarElementOuterClass.ActionBarButtonViewModel;
import app.morphe.extension.shared.innertube.MusicVideoActionBarElementOuterClass.ActionBarButtonViewModelHolder;
import app.morphe.extension.shared.innertube.MusicVideoActionBarElementOuterClass.VideoActionBarButton;
import app.morphe.extension.shared.innertube.MusicVideoActionBarElementOuterClass.VideoActionBarModel;

public class SpeedPitchTest {
    private static final float TOLERANCE = 0.0001f;

    @Test
    public void defaultsPreserveBothNativeParameters() {
        assertArrayEquals(new float[]{1.25f, 0.9f},
                PlaybackSpeedPatch.effective(1.25f, 0.9f, 100, 100, false), TOLERANCE);
    }

    @Test
    public void independentSettingsOverrideOnlyTheSelectedParameter() {
        assertArrayEquals(new float[]{1.25f, 0.5f},
                PlaybackSpeedPatch.effective(1.25f, 0.9f, 100, 50, false), TOLERANCE);
        assertArrayEquals(new float[]{0.25f, 0.9f},
                PlaybackSpeedPatch.effective(1.25f, 0.9f, 25, 100, false), TOLERANCE);
    }

    @Test
    public void linkedPitchUsesExtendedRangeAndKeepsManualValueAvailable() {
        assertArrayEquals(new float[]{0.25f, 0.25f},
                PlaybackSpeedPatch.effective(1, 1, 25, 150, true), TOLERANCE);
        assertArrayEquals(new float[]{3, 3},
                PlaybackSpeedPatch.effective(1, 1, 300, 150, true), TOLERANCE);
        assertArrayEquals(new float[]{3, 1.5f},
                PlaybackSpeedPatch.effective(1, 1, 300, 150, false), TOLERANCE);
    }

    @Test
    public void roundTripRetainsNativeAppearanceAndLocalClick() throws Exception {
        var first = stockButton("Like", "", ActionBarButtonState.BUTTON_STATE_ACTIVE);
        var second = stockButton("Share", "yt_outline_share_24", ActionBarButtonState.BUTTON_STATE_ACTIVE);
        var original = VideoActionBarModel.newBuilder().addButtons(first).addButtons(second).build();
        var patched = VideoActionBarModel.parseFrom(SpeedPitchActionBar.insertButton(original).toByteArray());

        assertEquals(3, patched.getButtonsCount());
        assertEquals(first, patched.getButtons(0));
        assertEquals(second, patched.getButtons(2));
        assertLocalButton(patched.getButtons(1));
        assertSame(patched, SpeedPitchActionBar.insertButton(patched));
    }

    @Test
    public void insertsSpeedPitchImmediatelyAfterLyricsButton() {
        var like = stockButton("Like", "yt_outline_thumb_up_24", ActionBarButtonState.BUTTON_STATE_ACTIVE);
        var lyrics = stockButton("Lyrics", "_quote_", ActionBarButtonState.BUTTON_STATE_ACTIVE);
        var share = stockButton("Share", "yt_outline_share_24", ActionBarButtonState.BUTTON_STATE_ACTIVE);
        var result = SpeedPitchActionBar.insertButton(VideoActionBarModel.newBuilder()
                .addButtons(like).addButtons(lyrics).addButtons(share).build());

        assertEquals(like, result.getButtons(0));
        assertEquals(lyrics, result.getButtons(1));
        assertLocalButton(result.getButtons(2));
        assertEquals(share, result.getButtons(3));
    }

    @Test
    public void findsLyricsByStableIconWhenTitleIsLocalized() {
        var like = stockButton("Like", "", ActionBarButtonState.BUTTON_STATE_ACTIVE);
        var lyrics = stockButton("Paroles", "_quote_", ActionBarButtonState.BUTTON_STATE_ACTIVE);
        var result = SpeedPitchActionBar.insertButton(VideoActionBarModel.newBuilder()
                .addButtons(like).addButtons(lyrics).build());

        assertEquals(lyrics, result.getButtons(1));
        assertLocalButton(result.getButtons(2));
    }

    @Test
    public void usesEstablishedFallbackWhenLyricsIsAbsent() {
        var leadingCell = stockButton("Like", "", ActionBarButtonState.BUTTON_STATE_ACTIVE);
        var share = stockButton("Share", "yt_outline_share_24", ActionBarButtonState.BUTTON_STATE_ACTIVE);
        var result = SpeedPitchActionBar.insertButton(VideoActionBarModel.newBuilder()
                .addButtons(leadingCell).addButtons(share).build());

        assertEquals(leadingCell, result.getButtons(0));
        assertLocalButton(result.getButtons(1));
        assertEquals(share, result.getButtons(2));
    }

    @Test
    public void staysPresentWhenTracksHaveDifferentNativeModels() {
        var segmented = VideoActionBarButton.newBuilder().setButtonViewModel(
                ActionBarButtonViewModelHolder.newBuilder()
                        .setSegmentedLikeDislikeButtonViewModel(ByteString.copyFromUtf8("fixture"))).build();
        var rows = new VideoActionBarButton[]{
                stockButton("Share", "yt_outline_share_24", ActionBarButtonState.BUTTON_STATE_ACTIVE),
                stockButton("", "", ActionBarButtonState.BUTTON_STATE_DISABLED),
                segmented,
                VideoActionBarButton.getDefaultInstance()
        };
        for (var original : rows) {
            var input = VideoActionBarModel.newBuilder().addButtons(original).build();
            var output = SpeedPitchActionBar.insertButton(input);
            assertEquals(2, output.getButtonsCount());
            assertEquals(original, output.getButtons(0));
            assertLocalButton(output.getButtons(1));
            assertSame(output, SpeedPitchActionBar.insertButton(output));
        }
    }

    @Test
    public void leafAndTreeNodeMarkerRecognizesOnlyTheLocalFixture() {
        var share = stockButton("Share", "yt_outline_share_24", ActionBarButtonState.BUTTON_STATE_ACTIVE);
        var row = SpeedPitchActionBar.insertButton(VideoActionBarModel.newBuilder().addButtons(share).build());
        assertTrue(SpeedPitchActionBar.hasLocalCommand(row.getButtons(1).toByteArray()));
        assertFalse(SpeedPitchActionBar.hasLocalCommand(share.toByteArray()));
        assertFalse(SpeedPitchActionBar.hasLocalCommand(null));
    }

    @Test
    public void leavesEmptyRowsUnchanged() {
        var empty = VideoActionBarModel.getDefaultInstance();
        assertSame(empty, SpeedPitchActionBar.insertButton(empty));
    }

    private static void assertLocalButton(VideoActionBarButton button) {
        var view = button.getButtonViewModel().getButtonViewModel();
        assertEquals("Speed & Pitch", view.getTitle());
        assertEquals(view.getTitle(), view.getSecondaryLabel());
        assertEquals(9, view.getStyle());
        assertEquals(5, view.getType());
        assertEquals(1, view.getButtonSize());
        assertTrue(view.getAppearance28());
        assertTrue(view.getAppearance29());
        assertEquals(ActionBarButtonState.BUTTON_STATE_ACTIVE, view.getState());
        assertEquals(YTIconType.OUTLINE_ADJUST, view.getLeadingIcon().getIcon().getYtIconType());
        assertEquals(12L, view.getLeadingIcon().getFlags().getBits());
        assertEquals(SpeedPitchActionBar.COMMAND_TAG, view.getOnTap().getInnertubeCommand()
                .getShowEngagementPanelEndpoint().getIdentifier().getTag());
    }

    private static VideoActionBarButton stockButton(
            String title, String icon, ActionBarButtonState state) {
        return VideoActionBarButton.newBuilder().setButtonViewModel(
                ActionBarButtonViewModelHolder.newBuilder().setButtonViewModel(
                        ActionBarButtonViewModel.newBuilder().setTitle(title)
                                .setIconName(icon).setState(state))).build();
    }
}
