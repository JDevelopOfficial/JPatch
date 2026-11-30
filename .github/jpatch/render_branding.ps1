# Render the same explicit cubic geometry used by SVG, Android and Lottie.
param([string]$Jobs)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
foreach ($job in (Get-Content -LiteralPath $Jobs -Raw | ConvertFrom-Json)) {
    $bitmap = New-Object System.Drawing.Bitmap ([int]$job.width * 3), ([int]$job.height * 3)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    if ($job.background) { $graphics.Clear([System.Drawing.ColorTranslator]::FromHtml($job.background)) }
    $graphics.SmoothingMode = 'AntiAlias'
    $graphics.ScaleTransform(3, 3)
    foreach ($shape in $job.shapes) {
        $path = New-Object System.Drawing.Drawing2D.GraphicsPath
        $last = @(0, 0)
        foreach ($segment in $shape.segments) {
            $v = $segment.values
            switch ($segment.op) {
                'M' { $path.StartFigure(); $last = @($v[0], $v[1]) }
                'L' { $path.AddLine([single]$last[0], [single]$last[1], [single]$v[0], [single]$v[1]); $last = @($v[0], $v[1]) }
                'C' { $path.AddBezier([single]$last[0], [single]$last[1], [single]$v[0], [single]$v[1], [single]$v[2], [single]$v[3], [single]$v[4], [single]$v[5]); $last = @($v[4], $v[5]) }
                'Z' { $path.CloseFigure() }
            }
        }
        $brush = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml($shape.color))
        $graphics.FillPath($brush, $path)
        $brush.Dispose(); $path.Dispose()
    }
    $small = New-Object System.Drawing.Bitmap ([int]$job.width), ([int]$job.height)
    $g = [System.Drawing.Graphics]::FromImage($small)
    if ($job.background) { $g.Clear([System.Drawing.ColorTranslator]::FromHtml($job.background)) }
    $g.InterpolationMode = 'HighQualityBicubic'
    $attributes = New-Object System.Drawing.Imaging.ImageAttributes
    $attributes.SetWrapMode([System.Drawing.Drawing2D.WrapMode]::TileFlipXY)
    $destination = New-Object System.Drawing.Rectangle 0, 0, ([int]$job.width), ([int]$job.height)
    $g.DrawImage($bitmap, $destination, 0, 0, $bitmap.Width, $bitmap.Height, [System.Drawing.GraphicsUnit]::Pixel, $attributes)
    $small.Save([string]$job.path, [System.Drawing.Imaging.ImageFormat]::Png)
    $attributes.Dispose(); $g.Dispose(); $small.Dispose(); $graphics.Dispose(); $bitmap.Dispose()
}
