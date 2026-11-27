/*
 * Copyright 2026 Morphe.
 * https://github.com/MorpheApp/morphe-patches/pull/3295
 *
 * See the included NOTICE file for GPLv3 Section 7 terms that apply to Morphe contributions.
 */

package app.morphe.extension.music.patches;

import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;

import java.lang.ref.WeakReference;
import java.util.ArrayList;
import java.util.Map;
import java.util.WeakHashMap;

import app.morphe.extension.music.settings.Settings;
import app.morphe.extension.shared.Logger;
import app.morphe.extension.shared.settings.Setting;
import app.morphe.extension.shared.settings.preference.SeekBarPreference;

@SuppressWarnings("unused")
public final class PlaybackSpeedPatch {
    /** Implemented by the patched ExoPlayer on Music 9.30.53. */
    public interface Player {
        Looper patch_getSpeedPitchLooper();
        float[] patch_getSpeedPitch();
        void patch_setSpeedPitch(float speed, float pitch);
    }

    private static final Map<Player, PlayerState> players = new WeakHashMap<>();
    private static final SharedPreferences.OnSharedPreferenceChangeListener settingsListener =
            (preferences, key) -> {
                if (key == null || key.equals(Settings.PLAYBACK_SPEED.key)
                        || key.equals(Settings.PLAYBACK_PITCH.key)
                        || key.equals(Settings.PLAYBACK_SPEED_CHANGE_PITCH.key)) {
                    requestRefresh();
                }
            };
    private static boolean observing;

    private PlaybackSpeedPatch() {}

    /** Called after the app initializes a player, including the second player during crossfade. */
    public static void initialize(Player player) {
        try {
            synchronized (players) {
                if (players.containsKey(player)) return;
                PlayerState state = new PlayerState(player.patch_getSpeedPitchLooper());
                players.put(player, state);
                if (!observing) {
                    Setting.preferences.preferences.registerOnSharedPreferenceChangeListener(settingsListener);
                    observing = true;
                }
                enqueue(player, state);
            }
        } catch (RuntimeException e) {
            Logger.printException(() -> "Speed & Pitch player registration failed", e);
        }
    }

    /**
     * Receives the app's own requested values. A null result tells the DEX hook to keep the
     * original PlaybackParameters object. Updates from the popup replay the saved native pair,
     * so applying or clearing an override does not replace the native baseline.
     */
    public static float[] resolve(Player player, float speed, float pitch) {
        synchronized (players) {
            PlayerState state = players.get(player);
            if (state != null) {
                state.nativeSpeed = speed;
                state.nativePitch = pitch;
                state.hasNative = true;
            }
        }
        float[] selected = effective(speed, pitch);
        return selected[0] == speed && selected[1] == pitch ? null : selected;
    }

    static float[] effective(float nativeSpeed, float nativePitch) {
        return effective(nativeSpeed, nativePitch,
                SeekBarPreference.clampToRange(Settings.PLAYBACK_SPEED),
                SeekBarPreference.clampToRange(Settings.PLAYBACK_PITCH),
                Settings.PLAYBACK_SPEED_CHANGE_PITCH.get());
    }

    static float[] effective(float nativeSpeed, float nativePitch, int speed, int pitch, boolean linked) {
        float effectiveSpeed = speed == 100 ? nativeSpeed : speed / 100f;
        float effectivePitch = linked
                ? effectiveSpeed
                : pitch == 100 ? nativePitch : pitch / 100f;
        return new float[]{effectiveSpeed, effectivePitch};
    }

    /** Coalesces slider updates before calling players on their own application loopers. */
    public static void requestRefresh() {
        synchronized (players) {
            for (Player player : new ArrayList<>(players.keySet())) {
                if (player != null) enqueue(player, players.get(player));
            }
        }
    }

    private static void enqueue(Player player, PlayerState state) {
        if (state.queued) return;
        WeakReference<Player> reference = new WeakReference<>(player);
        state.queued = state.handler.post(() -> {
            Player target = reference.get();
            if (target == null) return;
            synchronized (players) {
                state.queued = false;
            }
            refresh(target, state);
        });
    }

    private static void refresh(Player player, PlayerState state) {
        try {
            float[] current = player.patch_getSpeedPitch();
            float speed;
            float pitch;
            synchronized (players) {
                if (!state.hasNative) {
                    state.nativeSpeed = current[0];
                    state.nativePitch = current[1];
                    state.hasNative = true;
                }
                speed = state.nativeSpeed;
                pitch = state.nativePitch;
            }
            float[] selected = effective(speed, pitch);
            if (selected[0] != current[0] || selected[1] != current[1]) {
                player.patch_setSpeedPitch(speed, pitch);
            }
        } catch (RuntimeException e) {
            Logger.printDebug(() -> "Speed & Pitch update skipped: " + e.getClass().getSimpleName());
        }
    }

    private static final class PlayerState {
        final Handler handler;
        boolean queued;
        boolean hasNative;
        float nativeSpeed;
        float nativePitch;

        PlayerState(Looper looper) {
            handler = new Handler(looper);
        }
    }
}
