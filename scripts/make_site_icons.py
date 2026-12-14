"""新サイトのファビコン（32px）とホーム画面用アイコン（180px）を作る（2026-12-14）。
各サイトの基調色の角丸の四角に、サイト名の1文字を白で置く。
使い方：python scripts/make_site_icons.py （properties/<id>/content/images/icon-32.png・icon-180.png を書き出す）"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SITES = {  # id: (文字, 背景色)  背景は config.yaml の design の accent（濃い方）
    "jikka": ("実", "#2F5D50"),
    "soumu": ("総", "#0A5BC4"),
    "shikaku": ("資", "#0B6E5F"),
}
FONTS = ["C:/Windows/Fonts/YuGothB.ttc", "C:/Windows/Fonts/meiryob.ttc",
         "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]


def _font(size: int) -> ImageFont.FreeTypeFont:
    for f in FONTS:
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    raise SystemExit("日本語の太字フォントが見つかりません")


def make(char: str, color: str, size: int, radius: float = 0.22) -> Image.Image:
    s = size * 4  # 大きく描いて縮め、縁をなめらかにする
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, s - 1, s - 1), radius=int(s * radius), fill=color)
    f = _font(int(s * 0.62))
    l, t, r, b = d.textbbox((0, 0), char, font=f)
    d.text(((s - (r - l)) / 2 - l, (s - (b - t)) / 2 - t), char, font=f, fill="#FFFFFF")
    return im.resize((size, size), Image.LANCZOS)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    for sid, (char, color) in SITES.items():
        out = root / "properties" / sid / "content" / "images"
        out.mkdir(parents=True, exist_ok=True)
        for size in (32, 180):
            # ホーム画面用（180px）は角を丸めず全面を塗る（iOS が自分で角を丸め、透過部分は黒くなるため）
            im = make(char, color, size, radius=0.22 if size == 32 else 0)
            if size == 180:
                im = im.convert("RGB")
            im.save(out / f"icon-{size}.png", optimize=True)
            print("wrote", out / f"icon-{size}.png")


if __name__ == "__main__":
    main()
