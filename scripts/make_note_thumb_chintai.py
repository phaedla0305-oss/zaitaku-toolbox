"""note見出し画像（1280x670）：賃貸で在宅勤務の配線をする前に確かめること。
分担（2026-12-10 ChatGPT合意）：文言・構図はChatGPT案（reports/chatgpt/chatgpt-briefing-2026-12-10-note-thumb3.md）、
描画・点検はClaude Code。ブランドの型（クリーム背景・左上に小さなマーク・中央に見出し・オレンジの短い下線・游ゴシックBold）。
文字は画像生成ではなく描画で入れる。出力：output/note/chintai-header-1280x670.png と幅360pxの確認用。
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_brand_headers import mark, NAVY, ORANGE, CREAM, FB  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/note"
W, H, K = 1280, 670, 3
LINES = ["賃貸で配線する前に", "壁の跡と費用のこと"]
LINE_C = "#C9BFAE"  # 壁と床の線（背景より少し濃いだけ）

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
# 右下：壁と床の境目（L字）と、壁ぎわを通るケーブルの線（ChatGPT構図案1「壁と床の境目」。商品は描かない）
x0, y0, y1, x1 = 1080, 480, 630, 1230
d.line([(x0 * K, y0 * K), (x0 * K, y1 * K), (x1 * K, y1 * K)], fill=LINE_C, width=7 * K, joint="curve")
pts = [(x0 + 22, y0 + 20), (x0 + 22, y1 - 40), (x0 + 30, y1 - 24), (x0 + 50, y1 - 20), (x1 - 10, y1 - 20)]
d.line([(px * K, py * K) for px, py in pts], fill=ORANGE, width=6 * K, joint="curve")
out = im.resize((W, H), Image.LANCZOS)
out.save(OUT / "chintai-header-1280x670.png")
out.resize((360, round(360 * H / W)), Image.LANCZOS).save(OUT / "chintai-header-check-360.png")
print("ok")
