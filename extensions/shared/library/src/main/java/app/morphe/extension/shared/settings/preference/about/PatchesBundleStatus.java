package app.morphe.extension.shared.settings.preference.about;

import java.net.HttpURLConnection;

/** HTTP statuses that mean the optional JPatch update bundle has not been published yet. */
final class PatchesBundleStatus {
    private PatchesBundleStatus() {
    }

    static boolean isExpectedMissing(int responseCode) {
        return responseCode == HttpURLConnection.HTTP_NOT_FOUND;
    }
}
