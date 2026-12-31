"""note見出し画像（1280x670）：帰省で増えた通信費はいつの請求に載る？明細の見方と会社への精算（2026-12-31）。
ブランドの型（クリーム背景・左上に小さなマーク・中央に見出し・オレンジの短い下線・游ゴシックBold）は make_note_thumb_setsuzoku.py と同じ。
右下は明細とカレンダーを薄い線で小さく描く。出力：output/note/nenmatsu-seikyuu-header-1280x670.png と幅360pxの確認用。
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
LINES = ["帰省で増えた通信費", "いつの請求に載る？"]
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


def line(x0, y0, x1, y1, w=6):
    d.line([(x0 * K, y0 * K), (x1 * K, y1 * K)], fill=LINE_C, width=w * K)


# 右下：明細（項目と金額の行）
mx, my, mw, mh = 972, 496, 96, 122
d.rounded_rectangle([mx * K, my * K, (mx + mw) * K, (my + mh) * K], radius=10 * K, outline=LINE_C, width=6 * K)
for k in range(3):
    ly = my + 32 + k * 28
    line(mx + 20, ly, mx + 50, ly)
    line(mx + 62, ly, mx + mw - 20, ly)
# 右下：カレンダー（とじ具2つ・見出しの線・日付の点）
cx, cy, cw, ch = 1092, 508, 116, 110
d.rounded_rectangle([cx * K, cy * K, (cx + cw) * K, (cy + ch) * K], radius=10 * K, outline=LINE_C, width=6 * K)
line(cx, cy + 34, cx + cw, cy + 34)
for px in (cx + 32, cx + cw - 32):
    line(px, cy - 12, px, cy + 14)
for r in range(2):
    for c in range(3):
        px, py = cx + 30 + c * 28, cy + 57 + r * 27
        d.rectangle([(px - 6) * K, (py - 6) * K, (px + 6) * K, (py + 6) * K], fill=LINE_C)
out = im.resize((W, H), Image.LANCZOS)
out.save(OUT / "nenmatsu-seikyuu-header-1280x670.png")
out.resize((360, round(360 * H / W)), Image.LANCZOS).save(OUT / "nenmatsu-seikyuu-header-check-360.png")
print("ok")
