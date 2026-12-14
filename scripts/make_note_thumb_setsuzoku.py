"""note見出し画像（1280x670）：帰省する前に5分でできる、テレワークの接続テスト（2026-12-14）。
ブランドの型（クリーム背景・左上に小さなマーク・中央に見出し・オレンジの短い下線・游ゴシックBold）は make_note_thumb_kisei.py と同じ。
右下は家の輪郭のかわりに、電波の弧（テザリング）を薄い線で描く。出力：output/note/setsuzoku-header-1280x670.png と幅360pxの確認用。
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_brand_headers import mark, NAVY, ORANGE, CREAM, FB  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/note"
OUT.mkdir(parents=True, exist_ok=True)
W, H, K = 1280, 670, 3
LINES = ["帰省する前の5分で", "つながるか試す"]
LINE_C = "#C9BFAE"

im = Image.new("RGB", (W * K, H * K), CREAM)
d = ImageDraw.Draw(im)
mark(d, 92, 86, 72, K)
f = ImageFont.truetype(FB, 92 * K, index=0)
boxes = [d.textbbox((0, 0), t, font=f) for t in LINES]
lh = [(b[3] - b[1]) / K for b in boxes]
gap = 34
y = (H - (sum(lh) + gap)) / 2 - 30
for t, b, h in zip(LINES, boxes, lh):
    x = (W - (b[2] - b[0]) / K) / 2
    d.text((x * K - b[0], y * K - b[1]), t, font=f, fill=NAVY)
    y += h + gap
uy = y + 8
d.rounded_rectangle([(W / 2 - 70) * K, uy * K, (W / 2 + 70) * K, (uy + 10) * K], radius=5 * K, fill=ORANGE)
# 右下：電波の弧3本と点
cx, cy = 1150, 590
d.ellipse([(cx - 9) * K, (cy - 9) * K, (cx + 9) * K, (cy + 9) * K], fill=LINE_C)
for r in (40, 75, 110):
    d.arc([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], start=200, end=250, fill=LINE_C, width=8 * K)
out = im.resize((W, H), Image.LANCZOS)
out.save(OUT / "setsuzoku-header-1280x670.png")
out.resize((360, round(360 * H / W)), Image.LANCZOS).save(OUT / "setsuzoku-header-check-360.png")
print("ok")
