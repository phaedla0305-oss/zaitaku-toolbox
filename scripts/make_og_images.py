"""記事ごとの共有画像（og:image、1200x630 PNG）を作る。X・note・LINEなどで記事URLを共有したときの大きなカードに使う。
ブランドの型（クリーム背景・左上に小さなマーク・紺の游ゴシックBold・オレンジの短い下線）。文字は描画で入れる。
ローカル（Windows）では游ゴシックで作ってコミットする。画像のない記事は、公開（Actions「4. 公開」）のときに Noto Sans CJK で自動で作る（2026-12-10）。
使い方：python scripts/make_og_images.py [slug ...]（省略時は画像がない記事だけ作る。--all で全部作り直す）
他のサイトは AFF_SITE=<id> を付ける（properties/<id>/content/images/og/ に出力。色は affteam/skins/<id>.py の OG、マークは道具箱専用なので付けずに色の小さな四角にする。2026-12-13）。--top でトップページ用 site.png も作る
"""
import re
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_brand_headers import mark, NAVY, ORANGE, CREAM  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from affteam import skins  # noqa: E402
from affteam.config import ARTICLES_DIR, SITE_ID, DEFAULT_SITE, load_config  # noqa: E402

ART = ARTICLES_DIR
OUT = ARTICLES_DIR.parent / "images/og"
GRAY = "#5B6573"
_CFG = load_config()
_V = getattr(skins.load((((_CFG.get("site") or {}).get("design")) or {}).get("skin", ""))[0], "OG", {})
if SITE_ID != DEFAULT_SITE:  # サイトごとの配色（道具箱は従来どおり make_brand_headers の色）
    NAVY, ORANGE, CREAM = _V.get("navy", NAVY), _V.get("orange", ORANGE), _V.get("bg", CREAM)
    GRAY = _V.get("muted", GRAY)
W, H, K = 1200, 630, 2


def _font(*paths):
    for p in paths:
        if Path(p).exists():
            return p
    raise SystemExit(f"日本語フォントが見つかりません: {paths}")


# 游ゴシック（Windows）→ Noto Sans CJK（Actions の ubuntu に fonts-noto-cjk を入れたとき）の順に探す
FB = _font("C:/Windows/Fonts/YuGothB.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
FR = _font("C:/Windows/Fonts/YuGothM.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")


AFTER = set("をにでのがはとへもや、。・）」』】？！")
BEFORE = set("【「（")


def chunks(text):
    """文節に近い単位に分ける：助詞・句読点・閉じかっこの後、開きかっこの前で区切る。英数字の連なりは切らない"""
    out, cur = [], ""
    for i, ch in enumerate(text):
        if ch in BEFORE and cur:
            out.append(cur); cur = ""
        cur += ch
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if ch in AFTER and nxt and nxt not in AFTER:
            out.append(cur); cur = ""
    if cur:
        out.append(cur)
    return out


def pack(d, parts, font, maxw):
    lines, cur = [], ""
    for c in parts:
        if cur and d.textlength(cur + c, font=font) > maxw:
            lines.append(cur); cur = c
        else:
            cur += c
    if cur:
        lines.append(cur)
    return lines


def wrap(d, text, font, maxw):
    """文節単位で折り返し、行の長さがそろうように幅を詰める（最後の行だけ極端に短くならないように）"""
    parts = chunks(text)
    if any(d.textlength(c, font=font) > maxw for c in parts):
        parts = list(text)
    best = pack(d, parts, font, maxw)
    n = len(best)
    lo = max(d.textlength(c, font=font) for c in parts)
    w = maxw
    while w > lo:
        w -= 8
        t = pack(d, parts, font, w)
        if len(t) > n:
            break
        best = t
    return best


def render(slug: str, title: str, site: str):
    main, _, sub = title.partition("｜")
    im = Image.new("RGB", (W * K, H * K), CREAM)
    d = ImageDraw.Draw(im)
    if SITE_ID == DEFAULT_SITE:
        mark(d, 84, 78, 64, K)
    else:
        d.rounded_rectangle([62 * K, 56 * K, 106 * K, 100 * K], radius=10 * K, fill=NAVY)
        d.rounded_rectangle([86 * K, 80 * K, 106 * K, 100 * K], radius=6 * K, fill=ORANGE)
    fs = ImageFont.truetype(FR, 28 * K)
    d.text((130 * K, 62 * K), site, font=fs, fill=NAVY)
    size = 68
    while True:
        f = ImageFont.truetype(FB, size * K)
        lines = wrap(d, main, f, (W - 160) * K)
        if len(lines) <= 3 or size <= 48:
            break
        size -= 4
    lh = size * 1.45
    sf = ImageFont.truetype(FR, 34 * K)
    slines = wrap(d, sub, sf, (W - 160) * K)[:2] if sub else []
    total = len(lines) * lh + (24 + 18 + len(slines) * 50 if slines else 0)
    y = (H - total) / 2 + 30
    for ln in lines:
        d.text((80 * K, y * K), ln, font=f, fill=NAVY)
        y += lh
    y += 6
    d.rounded_rectangle([80 * K, y * K, 200 * K, (y + 10) * K], radius=5 * K, fill=ORANGE)
    y += 34
    for ln in slines:
        d.text((80 * K, y * K), ln, font=sf, fill=GRAY)
        y += 50
    out = im.resize((W, H), Image.LANCZOS)
    OUT.mkdir(parents=True, exist_ok=True)
    out.save(OUT / f"{slug}.png", optimize=True)


def main(argv):
    site = (_CFG.get("site") or {}).get("name") or "在宅ワーク道具箱"
    every = "--all" in argv
    if "--top" in argv:  # トップページ用（build.py が images/og/site.png を見て og:image にする）
        render("site", f"{site}｜{_CFG.get('niche', '')}", site)
        print("made site")
    want = [a for a in argv if not a.startswith("--")]
    for p in sorted(ART.glob("*.md")):
        slug = p.stem
        if want and slug not in want:
            continue
        if not want and not every and (OUT / f"{slug}.png").exists():
            continue
        m = re.search(r'^title:\s*"(.*?)"', p.read_text(encoding="utf-8"), re.M)
        render(slug, m.group(1), site)
        print("made", slug)


if __name__ == "__main__":
    main(sys.argv[1:])
