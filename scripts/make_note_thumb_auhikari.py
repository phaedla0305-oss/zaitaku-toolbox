"""note見出し画像（1280x670）：auひかりの値上げで解約を考える前に見る費用。
分担（2026-12-10 ChatGPT合意）：文言・構図はChatGPT案（文言は Claude Code 案（ChatGPT への相談は省略、2026-12-13））、
描画・点検はClaude Code。ブランドの型（クリーム背景・左上に小さなマーク・中央に見出し・オレンジの短い下線・游ゴシックBold）。
文字は画像生成ではなく描画で入れる。出力：output/note/auhikari-header-1280x670.png と幅360pxの確認用。
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_brand_headers import mark, NAVY, ORANGE, CREAM, FB  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/note"
W, H, K = 1280, 670, 3
LINES = ["auひかりの値上げ", "解約の前に見る費用"]
LINE_C = "#C9BFAE"  # 家の輪郭（背景より少し濃いだけ）

im = Image.new("RGB", (W * K, H * K), CREAM)
d = ImageDraw.Draw(im)
mark(d, 92, 86, 72, K)
f = ImageFont.truetype(FB, 92 * K, index=0)
boxes = [d.textbbox((0, 0), t, font=f) for t in LINES]
lh = [(b[3] - b[1]) / K for b in boxes]
gap = 34
total = sum(lh) + gap
y = (H - total) / 2 - 30
for t, b, h in zip(LINES, boxes, lh):
    w = (b[2] - b[0]) / K
    x = (W - w) / 2
    d.text((x * K - b[0], y * K - b[1]), t, font=f, fill=NAVY)
    y += h + gap
uy = y + 8
d.rounded_rectangle([(W / 2 - 70) * K, uy * K, (W / 2 + 70) * K, (uy + 10) * K], radius=5 * K, fill=ORANGE)
# 右下：空欄の四角が2つある小さなメモの線画（解約前に見る項目）
mx, my, mw, mh = 1050, 450, 170, 190
d.rounded_rectangle([mx * K, my * K, (mx + mw) * K, (my + mh) * K], radius=12 * K, outline=LINE_C, width=7 * K)
for k in range(2):
    by = my + 50 + k * 70
    d.rectangle([(mx + 28) * K, by * K, (mx + 58) * K, (by + 30) * K], outline=LINE_C, width=6 * K)
    d.line([((mx + 78) * K, (by + 15) * K), ((mx + mw - 28) * K, (by + 15) * K)], fill=LINE_C, width=6 * K)
out = im.resize((W, H), Image.LANCZOS)
out.save(OUT / "auhikari-header-1280x670.png")
out.resize((360, round(360 * H / W)), Image.LANCZOS).save(OUT / "auhikari-header-check-360.png")
print("ok")
