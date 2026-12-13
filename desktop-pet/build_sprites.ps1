# 把 assets\cat_sheet.png（四格小猫）切成程序用的逐帧图片
# 用法：右键使用 PowerShell 运行
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing   # 用系统自带的 Windows PowerShell 运行本脚本

$src = @'
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;

public static class CatSprites
{
    public static Bitmap Load32(string path)
    {
        using (var tmp = new Bitmap(path))
            return new Bitmap(tmp);   // 统一成 32bppArgb
    }

    // 某一列里不透明像素的范围：l,t,r,b（找不到返回 null）
    public static int[] BBox(Bitmap bmp, int x0, int w)
    {
        var data = bmp.LockBits(new Rectangle(0, 0, bmp.Width, bmp.Height), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
        byte[] buf = new byte[data.Stride * bmp.Height];
        System.Runtime.InteropServices.Marshal.Copy(data.Scan0, buf, 0, buf.Length);
        bmp.UnlockBits(data);
        int l = int.MaxValue, t = int.MaxValue, r = -1, b = -1;
        for (int y = 0; y < bmp.Height; y++)
        {
            int row = y * data.Stride;
            for (int x = x0; x < x0 + w; x++)
                if (buf[row + x * 4 + 3] > 16)
                {
                    if (x < l) l = x; if (x > r) r = x;
                    if (y < t) t = y; if (y > b) b = y;
                }
        }
        if (r < 0) return null;
        return new int[] { l, t, r + 1, b + 1 };
    }

    static void Prep(Graphics g)
    {
        g.InterpolationMode = InterpolationMode.HighQualityBicubic;
        g.PixelOffsetMode = PixelOffsetMode.HighQuality;
        g.CompositingMode = CompositingMode.SourceOver;
        g.CompositingQuality = CompositingQuality.HighQuality;
    }

    // 输出一张“洋红底 + 不透明小猫”的图：洋红色在程序里会被设为全透明
    public static Bitmap Render(Bitmap src, Rectangle crop, double scale, int canvasW, int canvasH, int margin, bool flip)
    {
        int w = (int)Math.Round(crop.Width * scale);
        int h = (int)Math.Round(crop.Height * scale);
        var dest = new Rectangle((canvasW - w) / 2, canvasH - margin - h, w, h);

        using (var part = src.Clone(crop, PixelFormat.Format32bppArgb))
        {
            if (flip) part.RotateFlip(RotateFlipType.RotateNoneFlipX);

            // 同一张图分别画到黑底、白底上，两者相减即可还原每个像素的透明度和原本颜色
            Bitmap onBlack = new Bitmap(canvasW, canvasH, PixelFormat.Format32bppArgb);
            Bitmap onWhite = new Bitmap(canvasW, canvasH, PixelFormat.Format32bppArgb);
            using (var g = Graphics.FromImage(onBlack)) { Prep(g); g.Clear(Color.Black); g.DrawImage(part, dest, new Rectangle(0, 0, part.Width, part.Height), GraphicsUnit.Pixel); }
            using (var g = Graphics.FromImage(onWhite)) { Prep(g); g.Clear(Color.White); g.DrawImage(part, dest, new Rectangle(0, 0, part.Width, part.Height), GraphicsUnit.Pixel); }

            Bitmap output = new Bitmap(canvasW, canvasH, PixelFormat.Format32bppArgb);
            var db = onBlack.LockBits(new Rectangle(0, 0, canvasW, canvasH), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            var dw = onWhite.LockBits(new Rectangle(0, 0, canvasW, canvasH), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            var dou = output.LockBits(new Rectangle(0, 0, canvasW, canvasH), ImageLockMode.WriteOnly, PixelFormat.Format32bppArgb);
            int n = Math.Min(Math.Min(db.Stride, dw.Stride), dou.Stride) * canvasH;
            byte[] bb = new byte[n], bw = new byte[n], bo = new byte[n];
            System.Runtime.InteropServices.Marshal.Copy(db.Scan0, bb, 0, n);
            System.Runtime.InteropServices.Marshal.Copy(dw.Scan0, bw, 0, n);
            for (int i = 0; i < n; i += 4)
            {
                double alpha = 1.0 - ((bw[i] - bb[i]) + (bw[i + 1] - bb[i + 1]) + (bw[i + 2] - bb[i + 2])) / 765.0;
                if (alpha >= 0.5)
                {
                    double a = Math.Max(alpha, 0.001);
                    for (int c = 0; c < 3; c++)
                        bo[i + c] = (byte)Math.Max(0, Math.Min(255, Math.Round(bb[i + c] / a)));
                    bo[i + 3] = 255;
                }
                else
                {
                    bo[i] = 255; bo[i + 1] = 0; bo[i + 2] = 255; bo[i + 3] = 255;   // 洋红，透明色
                }
            }
            System.Runtime.InteropServices.Marshal.Copy(bo, 0, dou.Scan0, n);
            onBlack.UnlockBits(db); onWhite.UnlockBits(dw); output.UnlockBits(dou);
            onBlack.Dispose(); onWhite.Dispose();
            return output;
        }
    }
}
'@
Add-Type -TypeDefinition $src -ReferencedAssemblies System.Drawing

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$catsDir = Join-Path $here "assets\cats"          # 每张图是一种宠物（四格姿势）
$outRoot = Join-Path $here "assets\frames"
New-Item -ItemType Directory -Force -Path $outRoot | Out-Null
Get-ChildItem -LiteralPath $outRoot -Filter *.png | Remove-Item
Get-ChildItem -LiteralPath $outRoot -Directory | Remove-Item -Recurse -Force

$names = @("idle", "walk1", "walk2", "sit")
$sizes = @{ "small" = 64; "medium" = 90; "large" = 128 }
# 屏幕缩放比例：程序会按当前屏幕的缩放比例选用对应的一组图片，避免被系统拉伸发糊
$scales = @(1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)

foreach ($sheetFile in Get-ChildItem -LiteralPath $catsDir -Filter *.png)
{
    $breed = $sheetFile.BaseName
    $sheet = [CatSprites]::Load32($sheetFile.FullName)
    $outDir = Join-Path $outRoot $breed
    New-Item -ItemType Directory -Force -Path $outDir | Out-Null

    $colW = [int]($sheet.Width / $names.Count)
    $boxes = @{}
    foreach ($i in 0..3) { $boxes[$names[$i]] = [CatSprites]::BBox($sheet, $i * $colW, $colW) }

    $maxH = 0; $maxW = 0
    foreach ($n in $names) { $maxH = [Math]::Max($maxH, $boxes[$n][3] - $boxes[$n][1]); $maxW = [Math]::Max($maxW, $boxes[$n][2] - $boxes[$n][0]) }

    foreach ($size in $sizes.Keys)
    {
        foreach ($sc in $scales)
        {
            $catH = [int][Math]::Round($sizes[$size] * $sc)
            $scale = $catH / $maxH
            $margin = [Math]::Max(3, [int][Math]::Round(3 * $sc))
            $canvasW = [int][Math]::Round($maxW * $scale) + 2 * $margin
            $canvasH = $catH + 2 * $margin
            $tag = "s" + [int][Math]::Round($sc * 100)
            foreach ($n in $names)
            {
                $b = $boxes[$n]
                $crop = New-Object System.Drawing.Rectangle $b[0], $b[1], ($b[2] - $b[0]), ($b[3] - $b[1])
                foreach ($dir in "right", "left")
                {
                    $bmp = [CatSprites]::Render($sheet, $crop, $scale, $canvasW, $canvasH, $margin, ($dir -eq "left"))
                    $bmp.Save((Join-Path $outDir "cat_${n}_${dir}_${size}_${tag}.png"), [System.Drawing.Imaging.ImageFormat]::Png)
                    $bmp.Dispose()
                }
            }
        }
    }
    "宠物 $breed ：已生成 $(@(Get-ChildItem -LiteralPath $outDir -Filter *.png).Count) 张图片"
    $sheet.Dispose()
}

# ---------- 敲键盘动作图（正面蹲坐，四格只有前爪位置不同） ----------
# 四格必须用同一个裁切范围，这样身体在四格中位置一致，切换动作时身体不会跳动
$typeDir = Join-Path $here "assets\cats_type"
foreach ($sheetFile in Get-ChildItem -LiteralPath $typeDir -Filter *.png)
{
    $breed = $sheetFile.BaseName
    $sheet = [CatSprites]::Load32($sheetFile.FullName)
    $outDir = Join-Path $outRoot $breed
    New-Item -ItemType Directory -Force -Path $outDir | Out-Null
    $colW = [int]($sheet.Width / 4)
    $boxLeft = [int]::MaxValue; $boxTop = [int]::MaxValue; $boxRight = 0; $boxBottom = 0
    foreach ($i in 0..3)
    {
        $bb = [CatSprites]::BBox($sheet, $i * $colW, $colW)
        $x0 = $bb[0] - ($i * $colW)
        $x1 = $bb[2] - ($i * $colW)
        if ($x0 -lt $boxLeft) { $boxLeft = $x0 }
        if ($bb[1] -lt $boxTop) { $boxTop = $bb[1] }
        if ($x1 -gt $boxRight) { $boxRight = $x1 }
        if ($bb[3] -gt $boxBottom) { $boxBottom = $bb[3] }
    }
    $fullH = $boxBottom - $boxTop
    $fullW = $boxRight - $boxLeft
    foreach ($size in $sizes.Keys)
    {
        foreach ($sc in $scales)
        {
            $catH = [int][Math]::Round($sizes[$size] * $sc)
            $scale = $catH / $fullH
            $margin = [Math]::Max(3, [int][Math]::Round(3 * $sc))
            $canvasW = [int][Math]::Round($fullW * $scale) + 2 * $margin
            $canvasH = $catH + 2 * $margin
            $tag = "s" + [int][Math]::Round($sc * 100)
            foreach ($i in 0..3)
            {
                $crop = New-Object System.Drawing.Rectangle ($i * $colW + $boxLeft), $boxTop, $fullW, $fullH
                $bmp = [CatSprites]::Render($sheet, $crop, $scale, $canvasW, $canvasH, $margin, $false)
                $bmp.Save((Join-Path $outDir "type_${i}_${size}_${tag}.png"), [System.Drawing.Imaging.ImageFormat]::Png)
                $bmp.Dispose()
            }
        }
    }
    "敲键盘动作 $breed ：已生成 $(@(Get-ChildItem -LiteralPath $outDir -Filter type_*.png).Count) 张图片"
    $sheet.Dispose()
}
