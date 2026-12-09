package app.morphe.extension.music.patches;

import android.app.Activity;
import android.app.Dialog;
import android.content.res.ColorStateList;
import android.os.Handler;
import android.os.Looper;
import android.util.Pair;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.Switch;
import android.widget.TextView;

import java.lang.ref.WeakReference;
import java.text.NumberFormat;
import java.util.function.IntConsumer;

import app.morphe.extension.music.patches.components.MusicActionButtonsFilter;
import app.morphe.extension.music.settings.Settings;
import app.morphe.extension.shared.Logger;
import app.morphe.extension.shared.innertube.IconOuterClass.Icon;
import app.morphe.extension.shared.innertube.IconOuterClass.YTIconType;
import app.morphe.extension.shared.innertube.MusicVideoActionBarElementOuterClass.*;
import app.morphe.extension.shared.patches.components.ByteArrayFilterGroup;
import app.morphe.extension.shared.settings.preference.SeekBarPreference;
import app.morphe.extension.shared.theme.ThemeUtils;
import app.morphe.extension.shared.ui.CustomDialog;
import app.morphe.extension.shared.ui.Dim;

public final class SpeedPitchActionBar {
    private static final String TITLE = "Speed & Pitch";
    public static final String COMMAND_TAG = "morphe_music_local_speed_pitch";
    private static final String SPEED = "Playback speed";
    private static final String PITCH = "Independent pitch";
    // Wire values for the stock Elements button's monochrome, compact pill.
    private static final int BUTTON_STYLE_MONO = 9;
    private static final int BUTTON_TYPE_TONAL = 5;
    // Stock button_inner.eml uses a 36 dp baseline for size 1 and 32 dp for size 2.
    private static final int BUTTON_SIZE_STANDARD = 1;
    private static final ByteArrayFilterGroup ACTION_BAR =
            new ByteArrayFilterGroup(null, "video_action_bar.eml");
    private static final ByteArrayFilterGroup LOCAL_COMMAND = new ByteArrayFilterGroup(null, COMMAND_TAG);
    private static WeakReference<Activity> activity = new WeakReference<>(null);
    private static WeakReference<Dialog> dialog = new WeakReference<>(null);

    private SpeedPitchActionBar() {}

    /** Uses the native Elements button model and lets Litho own layout and reconciliation. */
    public static byte[] addButton(byte[] bytes) {
        try {
            if (bytes == null || Settings.HIDE_ACTION_BAR.get() || !ACTION_BAR.check(bytes).isFiltered()) {
                return bytes;
            }
            var element = VideoActionBarElement.parseFrom(bytes);
            var type = element.getType();
            var component = type.getComponentType();
            var model = component.getModel();
            if (!model.hasVideoActionBarModel()) return bytes;
            var bar = model.getVideoActionBarModel();
            var updated = insertButton(bar);
            if (updated == bar) return bytes;
            return element.toBuilder().setType(type.toBuilder().setComponentType(
                    component.toBuilder().setModel(model.toBuilder().setVideoActionBarModel(updated))))
                    .build().toByteArray();
        } catch (Exception e) {
            Logger.printException(() -> "Cannot add Speed & Pitch to action bar", e);
            return bytes;
        }
    }

    static VideoActionBarModel insertButton(VideoActionBarModel bar) {
        if (bar.getButtonsCount() == 0) return bar;
        for (var existing : bar.getButtonsList()) {
            if (COMMAND_TAG.equals(existing.getButtonViewModel().getButtonViewModel()
                    .getOnTap().getInnertubeCommand().getShowEngagementPanelEndpoint()
                    .getIdentifier().getTag())) {
                return bar;
            }
        }

        var id = EngagementPanelIdentifier.newBuilder()
                .setSurface(EngagementPanelSurface.ENGAGEMENT_PANEL_SURFACE_WATCH)
                .setTag(COMMAND_TAG);
        var endpoint = ShowEngagementPanelEndpoint.newBuilder().setIdentifier(id);
        var command = ActionBarButtonCommand.newBuilder()
                .setInnertubeCommand(ActionBarInnertubeCommand.newBuilder()
                        .setShowEngagementPanelEndpoint(endpoint));

        // The stock action bar passes the button view model to button.eml. Let its
        // tonal pill resolve themed colors and compact geometry. Music 9.30.53
        // qmt.c maps OUTLINE_ADJUST to the app's theme-aware adjustment drawable.
        var viewModel = ActionBarButtonViewModel.newBuilder()
                .setTitle(TITLE)
                .setSecondaryLabel(TITLE)
                .setStyle(BUTTON_STYLE_MONO)
                .setType(BUTTON_TYPE_TONAL)
                .setButtonSize(BUTTON_SIZE_STANDARD)
                .setState(ActionBarButtonState.BUTTON_STATE_ACTIVE)
                .setAppearance28(true)
                .setAppearance29(true)
                .setLeadingIcon(NativeActionBarIcon.newBuilder()
                        .setFlags(NativeActionBarIconFlags.newBuilder().setBits(4 | 8))
                        .setIcon(Icon.newBuilder().setYtIconType(YTIconType.OUTLINE_ADJUST)))
                .setOnTap(command);
        var button = VideoActionBarButton.newBuilder().setButtonViewModel(
                ActionBarButtonViewModelHolder.newBuilder().setButtonViewModel(viewModel));

        return bar.toBuilder().addButtons(findInsertionIndex(bar), button).build();
    }

    /** Keep the custom action in a stable place beside Lyrics when tracks expose that button. */
    static int findInsertionIndex(VideoActionBarModel bar) {
        for (int i = 0; i < bar.getButtonsCount(); i++) {
            var view = bar.getButtons(i).getButtonViewModel().getButtonViewModel();
            if (view.getIconName().contains(MusicActionButtonsFilter.LYRICS_ICON)
                    || "Lyrics".equalsIgnoreCase(view.getTitle().trim())) {
                return i + 1;
            }
        }
        // Keep the established fallback after the native leading cell, which holds row padding.
        return Math.min(1, bar.getButtonsCount());
    }

    /** Tree-node and leaf filters must agree on the identity of the local action. */
    public static boolean hasLocalCommand(byte[] buffer) {
        return buffer != null && LOCAL_COMMAND.check(buffer).isFiltered();
    }

    public static void onResume(Activity current) {
        activity = new WeakReference<>(current);
    }

    public static void onPause(Activity current) {
        if (activity.get() != current) return;
        activity.clear();
        Dialog open = dialog.get();
        if (open != null) open.dismiss();
    }

    /** Returns true only for the local command created in this class. */
    public static boolean handlePanelTag(String tag) {
        if (!COMMAND_TAG.equals(tag)) return false;
        if (Looper.myLooper() == Looper.getMainLooper()) show();
        else new Handler(Looper.getMainLooper()).post(SpeedPitchActionBar::show);
        return true;
    }

    private static void show() {
        Activity current = activity.get();
        if (current == null || current.isFinishing() || current.isDestroyed()) return;
        Dialog open = dialog.get();
        if (open != null && open.isShowing()) return;

        try {
            int padding = dp(current, 4);
            LinearLayout controls = new LinearLayout(current);
            controls.setOrientation(LinearLayout.VERTICAL);
            controls.setPaddingRelative(padding, dp(current, 12), padding, dp(current, 8));
            ScrollView scroll = new ScrollView(current);
            scroll.addView(controls, new ScrollView.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

            Slider speed = new Slider(current, controls, SPEED, 25, 300);
            Slider pitch = new Slider(current, controls, PITCH, 50, 200);
            Switch linked = new Switch(current);
            linked.setText("Link pitch to speed");
            linked.setTextColor(ThemeUtils.getDialogTextColor());
            linked.setMinHeight(dp(current, 48));
            controls.addView(linked);

            Runnable update = () -> {
                int speedPercent = SeekBarPreference.clampToRange(Settings.PLAYBACK_SPEED);
                int pitchPercent = SeekBarPreference.clampToRange(Settings.PLAYBACK_PITCH);
                boolean link = Settings.PLAYBACK_SPEED_CHANGE_PITCH.get();
                speed.display(speedPercent, true);
                pitch.display(link ? speedPercent : pitchPercent, !link);
                linked.setChecked(link);
            };
            update.run();
            speed.onChange(value -> {
                Settings.PLAYBACK_SPEED.save(value);
                update.run();
                PlaybackSpeedPatch.requestRefresh();
            });
            pitch.onChange(value -> {
                if (Settings.PLAYBACK_SPEED_CHANGE_PITCH.get()) return;
                Settings.PLAYBACK_PITCH.save(value);
                update.run();
                PlaybackSpeedPatch.requestRefresh();
            });
            linked.setOnCheckedChangeListener((button, checked) -> {
                if (Settings.PLAYBACK_SPEED_CHANGE_PITCH.get() == checked) return;
                Settings.PLAYBACK_SPEED_CHANGE_PITCH.save(checked);
                update.run();
                PlaybackSpeedPatch.requestRefresh();
            });

            Pair<Dialog, LinearLayout> themed = CustomDialog.create(
                    current, TITLE, null, null, current.getString(android.R.string.ok),
                    () -> {}, null, null, null, false);
            Dialog popup = themed.first;
            Window window = popup.getWindow();
            if (window != null) {
                window.setLayout(Dim.pctPortraitWidth(92), ViewGroup.LayoutParams.WRAP_CONTENT);
            }
            LinearLayout root = themed.second;
            root.addView(scroll, root.getChildCount() - 1,
                    new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                            ViewGroup.LayoutParams.WRAP_CONTENT));
            Button reset = CustomDialog.createButton(current, popup, "Reset", () -> {
                Settings.PLAYBACK_SPEED.save(100);
                Settings.PLAYBACK_PITCH.save(100);
                update.run();
                PlaybackSpeedPatch.requestRefresh();
            }, false, false);
            reset.setMinHeight(dp(current, 48));
            root.addView(reset, root.getChildCount() - 1);
            dialog = new WeakReference<>(popup);
            popup.show();
        } catch (RuntimeException e) {
            Logger.printException(() -> "Cannot open Speed & Pitch", e);
        }
    }

    private static int dp(Activity activity, int dp) {
        return Math.round(dp * activity.getResources().getDisplayMetrics().density);
    }

    private static final class Slider {
        private static final int STEP = 5;
        private final TextView label;
        private final SeekBar seekBar;
        private final String name;
        private final int min;
        private final int max;

        Slider(Activity activity, LinearLayout parent, String name, int min, int max) {
            this.name = name;
            this.min = min;
            this.max = max;
            label = new TextView(activity);
            label.setTextColor(ThemeUtils.getDialogTextColor());
            seekBar = new SeekBar(activity);
            ColorStateList tint = new ColorStateList(
                    new int[][]{new int[]{-android.R.attr.state_enabled}, new int[0]},
                    new int[]{ThemeUtils.getDialogTextColor(), ThemeUtils.getDialogTitleColor()});
            seekBar.setProgressTintList(tint);
            seekBar.setThumbTintList(tint);
            seekBar.setId(android.view.View.generateViewId());
            label.setLabelFor(seekBar.getId());
            seekBar.setMinHeight(dp(activity, 48));
            seekBar.setMax((max - min) / STEP);
            seekBar.setKeyProgressIncrement(1);
            parent.addView(label);
            parent.addView(seekBar);
        }

        void display(int percent, boolean enabled) {
            String value = name + ": " + NumberFormat.getPercentInstance().format(percent / 100.0);
            label.setText(value);
            seekBar.setContentDescription(value);
            seekBar.setProgress((Math.max(min, Math.min(max, percent)) - min) / STEP);
            seekBar.setEnabled(enabled);
        }

        void onChange(IntConsumer change) {
            seekBar.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
                @Override public void onProgressChanged(SeekBar bar, int progress, boolean fromUser) {
                    if (fromUser) change.accept(min + progress * STEP);
                }

                @Override public void onStartTrackingTouch(SeekBar bar) {}
                @Override public void onStopTrackingTouch(SeekBar bar) {}
            });
        }
    }
}
