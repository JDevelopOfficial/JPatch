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
            createPathFromPathData("M9.9517 7.62 L12.7586 7.62 L10.7483 13.4993 C10.2172 15.32 8.8517 16.3821 6.9931 16.3821 L1 16.3821 L1.7966 14.22 L6.4241 14.22 C7.3345 14.22 7.7897 13.9166 8.0552 13.0821 Z M14.0103 7.62 L20.0414 7.62 C22.3172 7.62 23.4172 8.5303 22.6207 10.8062 C22.0897 12.3993 20.8759 13.1579 18.8276 13.1579 L14.6552 13.1579 L13.631 16.3821 L11.2034 16.3821 L12.8345 11.2993 L18.9793 11.2993 C19.7 11.2993 20.1931 10.9959 20.3828 10.4269 C20.5724 9.7441 20.269 9.4407 19.4724 9.4407 L13.4034 9.4407 Z");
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
