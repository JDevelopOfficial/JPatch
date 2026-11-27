/**
 * Copyright 2026 Morphe.
 * https://github.com/MorpheApp/morphe-patches
 * <p>
 * File-Specific License Notice (GPLv3 Section 7 Terms)
 * <p>
 * This file is part of the Morphe patches project and is licensed under
 * the GNU General Public License version 3 (GPLv3), with the Additional
 * Terms under Section 7 described in the Morphe patches
 * LICENSE file: https://github.com/MorpheApp/morphe-patches/blob/main/NOTICE
 * <p>
 * https://www.gnu.org/licenses/gpl-3.0.html
 * <p>
 * Trademark Notice (GPLv3 Section 7(e)):
 * ----------------------------------------------------
 * This file programmatically renders the Morphe logo.
 * <p>
 * “Morphe” and associated logos are trademarks and copyrighted
 * works owned by Morphe. No rights under trademark law are
 * granted by this license.
 * <p>
 * Distribution or modification of this file does not grant
 * permission to use the Morphe name, logo, or branding in a
 * manner that implies endorsement, affiliation, or official status.
 * <p>
 * For official branding assets and usage guidelines, see:
 * https://github.com/MorpheApp/morphe-branding
 * <p>
 * Distribution and Derivative Works:
 * ----------------------------------
 * This comment block MUST be preserved in all copies, distributions,
 * and derivative works of this file, whether in source or modified
 * form.
 * <p>
 * All other terms of the Morphe Patches LICENSE, including Section 7c
 * (Project Name Restriction) and the GPLv3 itself, remain fully
 * applicable to this file.
 */

package app.morphe.extension.reddit.ui;

import static androidx.core.graphics.PathParser.createPathFromPathData;

import android.content.res.Resources;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.ShapeDrawable;
import android.graphics.drawable.shapes.PathShape;

@SuppressWarnings("unused")
public class MorpheSettingsIconVectorDrawable {
    private static final Path JPATCH_MARK =
            createPathFromPathData("M4.608,5.280 H9.984 V7.968 H4.608 Z M7.296,7.968 H9.984 V17.376 H7.296 Z M3.264,16.032 H8.640 V18.720 H3.264 Z M1.920,13.344 H4.608 V17.376 H1.920 Z M12.672,5.280 H15.360 V18.720 H12.672 Z M15.360,5.280 H20.736 V7.968 H15.360 Z M15.360,12.000 H20.736 V14.688 H15.360 Z M19.392,6.624 H22.080 V13.344 H19.392 Z");
    private static final int INTRINSIC_SIZE_PX = (int) (100 * Resources.getSystem().getDisplayMetrics().density);
    private static final float VIEW_PORT_SIZE = 24f; // viewportWidth, viewportHeight

    public static Drawable getIcon() {
        return getShapeDrawable(JPATCH_MARK);
    }

    private static ShapeDrawable getShapeDrawable(Path path) {
        PathShape pathShape = new PathShape(path, VIEW_PORT_SIZE, VIEW_PORT_SIZE);
        ShapeDrawable drawable = new ShapeDrawable(pathShape);
        Paint paint = drawable.getPaint();
        paint.setColor(Color.BLACK);
        paint.setStyle(Paint.Style.FILL);
        paint.setAntiAlias(true);
        drawable.setIntrinsicWidth(INTRINSIC_SIZE_PX);
        drawable.setIntrinsicHeight(INTRINSIC_SIZE_PX);

        return drawable;
    }
}
