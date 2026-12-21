#!/bin/bash
# Xuat cac file RM_*.pl (do action DoPlot sinh ra) -> PDF + PNG vao 02_BaoCao/hinh/RM_<SCEN>_*.png
# Dung: bash xuat_hinh_rm.sh <SCEN>
SC=${1:-BASE}
SRC="C:/Users/ADMIN/OneDrive/Documents/Bentley/RM/CDV_SHM/(DefaultSchedule)"
OUT="C:/Users/ADMIN/Downloads/NCKH_DGSKCT/02_BaoCao/hinh/RM_goc/$SC"
CRT="C:/Program Files/Bentley/OpenBridge Designer 2026.00/RMBridge/res/tdvcrt.exe"
mkdir -p "$OUT"; cp "$SRC"/RM_*.pl "$OUT"/ 2>/dev/null || { echo "khong co RM_*.pl"; exit 1; }
cd "$OUT"
for f in RM_*.pl; do timeout 60 "$CRT" -pdf -sil "$f"; done
python - "$OUT" "$SC" <<'E'
import sys, glob, os, pymupdf
out, sc = sys.argv[1], sys.argv[2]
dst = os.path.join(os.path.dirname(os.path.dirname(out)))
for p in sorted(glob.glob(os.path.join(out, "RM_*.pdf"))):
    d = pymupdf.open(p); pg = d[0]
    pix = pg.get_pixmap(dpi=200)
    if pix.height > pix.width:  # trang dung -> xoay ngang
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(200/72, 200/72).prerotate(90))
    fn = os.path.join(dst, f"RM_{sc}_" + os.path.basename(p)[3:-4] + ".png"); pix.save(fn)
    from PIL import Image, ImageOps
    im = Image.open(fn).convert("RGB"); bb = ImageOps.invert(im).getbbox()
    if bb: im = im.crop((max(bb[0]-20,0), max(bb[1]-20,0), bb[2]+20, bb[3]+20))
    from PIL import ImageFilter, ImageEnhance
    im = ImageEnhance.Contrast(im.filter(ImageFilter.MinFilter(3))).enhance(1.6); im.save(fn)
    pix = im
    print(os.path.basename(fn), pix.size)
E
