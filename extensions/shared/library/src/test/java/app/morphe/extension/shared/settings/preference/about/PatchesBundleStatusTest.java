package app.morphe.extension.shared.settings.preference.about;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

import java.net.HttpURLConnection;

public class PatchesBundleStatusTest {
    @Test
    public void missingLatestBundleIsExpectedBeforeTheFirstRelease() {
        assertTrue(PatchesBundleStatus.isExpectedMissing(HttpURLConnection.HTTP_NOT_FOUND));
    }

    @Test
    public void serverAndAccessErrorsRemainUnexpected() {
        assertFalse(PatchesBundleStatus.isExpectedMissing(HttpURLConnection.HTTP_FORBIDDEN));
        assertFalse(PatchesBundleStatus.isExpectedMissing(HttpURLConnection.HTTP_INTERNAL_ERROR));
        assertFalse(PatchesBundleStatus.isExpectedMissing(HttpURLConnection.HTTP_UNAVAILABLE));
    }
}
