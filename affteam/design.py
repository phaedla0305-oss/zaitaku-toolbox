"""サイトの見せ方（イラストのアイキャッチ、記事の装飾ボックス）。

- アイキャッチは記事のテーマ（タイトル・キーワード）から分類を決め、自作のSVGイラストを生成する。外部画像・素材サイトは使わない
- 記事本文（Markdown）は変えない。原稿の決まった書き方（「先に結論」「この記事でわかること」「注意」「よくある質問」「まとめ」、
  例文の引用、番号つき手順）を、HTMLにしたあとで見出し帯・ボックス・ステップ表示に置き換える
- キャラクターの吹き出しで体験談のように見せることはしない（体験談を作らない決まり）
- 広告リンク（A8の素材文言）は変えない。CSSで見た目だけ整える
"""
from __future__ import annotations

import html
import re

# 分類：（キー, 表示名, 判定語, 背景色, 濃い色）。上から順に判定する
CATEGORIES = [
    ("overseas", "海外から接続", ("海外",), "#E3F0FB", "#2B6CB0"),
    ("kisei", "帰省・年末年始", ("帰省", "年末年始"), "#FDEBD6", "#A34E00"),
    ("cafe", "フリーWi-Fi", ("カフェ", "フリーWi-Fi", "Wi-Fi", "WiFi"), "#E6F4EA", "#276B3F"),
    ("router", "ホームルーター", ("ホームルーター",), "#EDE7F6", "#5B3FA0"),
    ("fiber", "光回線", ("光回線", "光", "開通", "値上げ"), "#FFF4D6", "#7F5800"),
    ("ip", "IP制限・固定IP", ("固定IP", "IP"), "#E0F2F1", "#1F6F6A"),
    ("vpn", "VPN", ("VPN",), "#E3F0FB", "#1F3A5F"),
    ("desk", "在宅ワークの道具", ("チェア", "椅子", "デスク"), "#F3EFE6", "#6B5532"),
]
_DEFAULT = ("telework", "在宅ワークの通信", (), "#E3F0FB", "#1F3A5F")
# 見出し画像の2行の文言と、著者欄の説明（サイトごとに config.yaml の site.design で上書きする）
TAGLINE = ("在宅ワークの", "困りごとを解決")
AUTHOR_NOTE = "在宅ワークの通信の困りごとを、公式情報と仕様をもとに確かめて整理しています。"
# サイトごとの見た目（config.yaml の site.design.theme。2026-12-13〜）。無ければ在宅ワーク道具箱の既定のまま
# style：見出し・枠の型（STYLE_CSS のキー）／motif：アイキャッチの主役の絵／vars・dark：色（CSS変数）
THEME: dict = {}
ICONS: dict = {}  # 分類キー → 右上の小さな絵（_badge の種類）


def configure(site: dict) -> None:
    """config.yaml の site.design で分類・色・文言を差し替える（無ければ在宅ワーク道具箱の既定のまま）。"""
    global CATEGORIES, _DEFAULT, TAGLINE, AUTHOR_NOTE, THEME, ICONS
    d = (site or {}).get("design") or {}
    THEME = d.get("theme") or {}
    if d.get("categories"):
        CATEGORIES = [(c["key"], c["label"], tuple(c.get("words", [])), c["bg"], c["ink"]) for c in d["categories"]]
        ICONS.update({c["key"]: c["icon"] for c in d["categories"] if c.get("icon")})
    if d.get("default"):
        c = d["default"]
        _DEFAULT = (c["key"], c["label"], (), c["bg"], c["ink"])
        if c.get("icon"):
            ICONS[c["key"]] = c["icon"]
    if d.get("tagline"):
        TAGLINE = tuple(d["tagline"])[:2]
    if d.get("author_note"):
        AUTHOR_NOTE = d["author_note"]


def category(a: dict) -> tuple:
    # 狙う検索語（keyword）を先に見て、無ければタイトルで判定する
    for text in (str(a.get("keyword", "")), str(a.get("title", ""))):
        for c in CATEGORIES:
            if any(w in text for w in c[2]):
                return c
    return _DEFAULT


# --- イラスト部品（viewBox 1200x630 の右側 640px に描く） ---------------------------------

def _laptop(x: int, y: int, ink: str) -> str:
    return (f'<g transform="translate({x},{y})">'
            f'<rect x="0" y="0" width="300" height="190" rx="16" fill="#fff" stroke="{ink}" stroke-width="8"/>'
            f'<rect x="22" y="22" width="256" height="146" rx="6" fill="{ink}" opacity=".12"/>'
            f'<rect x="44" y="50" width="120" height="14" rx="7" fill="{ink}" opacity=".55"/>'
            f'<rect x="44" y="78" width="190" height="12" rx="6" fill="{ink}" opacity=".3"/>'
            f'<rect x="44" y="100" width="160" height="12" rx="6" fill="{ink}" opacity=".3"/>'
            f'<path d="M-40 200 H340 L318 226 H-18 Z" fill="#fff" stroke="{ink}" stroke-width="8" stroke-linejoin="round"/></g>')


def _wifi(cx: int, cy: int, ink: str, s: float = 1) -> str:
    arcs = "".join(f'<path d="M{-r} 0 A{r} {r} 0 0 1 {r} 0" fill="none" stroke="{ink}" stroke-width="{12*s:.0f}" '
                   f'stroke-linecap="round" transform="rotate(0)" opacity="{o}"/>' for r, o in ((34*s, 1), (64*s, .8), (94*s, .6)))
    return f'<g transform="translate({cx},{cy})">{arcs}<circle cx="0" cy="8" r="{10*s:.0f}" fill="{ink}"/></g>'


def _icon(key: str, ink: str, acc: str) -> str:
    """分類ごとの主役のイラスト（右上）。"""
    if key == "vpn":
        return (f'<g transform="translate(930,120)"><path d="M0 -70 L80 -40 V20 C80 80 40 110 0 130 C-40 110 -80 80 -80 20 V-40 Z" '
                f'fill="#fff" stroke="{ink}" stroke-width="10" stroke-linejoin="round"/>'
                f'<rect x="-30" y="10" width="60" height="50" rx="8" fill="{acc}"/>'
                f'<path d="M-18 10 V-8 A18 18 0 0 1 18 -8 V10" fill="none" stroke="{acc}" stroke-width="10"/></g>')
    if key == "ip":
        return (f'<g transform="translate(930,110)"><path d="M0 120 C-60 50 -80 20 -80 -10 A80 80 0 0 1 80 -10 C80 20 60 50 0 120 Z" '
                f'fill="#fff" stroke="{ink}" stroke-width="10" stroke-linejoin="round"/>'
                f'<text x="0" y="12" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="46" fill="{acc}">IP</text></g>')
    if key == "router":
        return (f'<g transform="translate(900,60)"><rect x="0" y="40" width="90" height="170" rx="26" fill="#fff" stroke="{ink}" stroke-width="10"/>'
                f'<circle cx="45" cy="90" r="9" fill="{acc}"/><circle cx="45" cy="120" r="9" fill="{ink}" opacity=".4"/>'
                f'</g>{_wifi(945, 90, acc, .8)}')
    if key == "fiber":
        return (f'<g transform="translate(860,60)"><path d="M0 90 L90 20 L180 90 V200 H0 Z" fill="#fff" stroke="{ink}" stroke-width="10" stroke-linejoin="round"/>'
                f'<rect x="70" y="130" width="40" height="70" fill="{ink}" opacity=".25"/>'
                f'<path d="M180 150 C230 150 240 60 300 60" fill="none" stroke="{acc}" stroke-width="10" stroke-linecap="round" stroke-dasharray="2 18"/></g>')
    if key == "cafe":
        return (f'<g transform="translate(880,120)"><path d="M0 20 H140 V90 A60 60 0 0 1 80 150 H60 A60 60 0 0 1 0 90 Z" fill="#fff" stroke="{ink}" stroke-width="10"/>'
                f'<path d="M140 40 H160 A28 28 0 0 1 160 96 H140" fill="none" stroke="{ink}" stroke-width="10"/></g>{_wifi(950, 110, acc, .7)}')
    if key == "kisei":
        return (f'<g transform="translate(880,70)"><rect x="0" y="40" width="160" height="150" rx="18" fill="#fff" stroke="{ink}" stroke-width="10"/>'
                f'<path d="M50 40 V18 A10 10 0 0 1 60 8 H100 A10 10 0 0 1 110 18 V40" fill="none" stroke="{ink}" stroke-width="10"/>'
                f'<rect x="0" y="100" width="160" height="16" fill="{acc}"/></g>')
    if key == "overseas":
        return (f'<g transform="translate(940,140)"><circle r="90" fill="#fff" stroke="{ink}" stroke-width="10"/>'
                f'<ellipse rx="40" ry="90" fill="none" stroke="{ink}" stroke-width="7"/><path d="M-90 0 H90 M-78 -45 H78 M-78 45 H78" stroke="{ink}" stroke-width="7"/>'
                f'<path d="M60 -110 l50 20 -50 20 10 -20 z" fill="{acc}"/></g>')
    if key == "desk":
        return (f'<g transform="translate(890,60)"><rect x="20" y="0" width="120" height="130" rx="30" fill="#fff" stroke="{ink}" stroke-width="10"/>'
                f'<rect x="0" y="140" width="160" height="30" rx="14" fill="{acc}"/><path d="M80 170 V230 M30 240 H130" stroke="{ink}" stroke-width="10" stroke-linecap="round"/></g>')
    return _wifi(940, 150, acc, 1)


# --- サイトごとの主役の絵（THEME["motif"]）。外部素材は使わず自作のSVG -----------------------

def _house(ink: str, acc: str) -> str:  # 離れた実家：家
    return ('<g transform="translate(690,190)">'
            f'<rect x="282" y="30" width="40" height="80" fill="#fff" stroke="{ink}" stroke-width="10"/>'
            f'<rect x="40" y="140" width="300" height="220" fill="#fff" stroke="{ink}" stroke-width="10"/>'
            f'<path d="M0 160 L190 22 L380 160" fill="none" stroke="{ink}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<rect x="78" y="190" width="86" height="72" fill="{ink}" opacity=".14" stroke="{ink}" stroke-width="6"/>'
            f'<path d="M121 190 V262 M78 226 H164" stroke="{ink}" stroke-width="5"/>'
            f'<rect x="212" y="226" width="80" height="134" rx="4" fill="{acc}"/><circle cx="276" cy="296" r="6" fill="#fff"/>'
            f'<path d="M-50 362 H430" stroke="{ink}" stroke-width="10" stroke-linecap="round"/>'
            f'<path d="M-20 362 C-20 320 20 300 30 330 C40 300 70 320 60 362" fill="{ink}" opacity=".2"/></g>')


def _book(ink: str, acc: str) -> str:  # 資格と給付金：開いた本と鉛筆
    lines = "".join(f'<path d="M{x0} {y} H{x0 + 150}" stroke="{ink}" stroke-width="7" stroke-linecap="round" opacity=".3"/>'
                    for x0 in (35, 255) for y in (110, 150, 190, 230))
    return ('<g transform="translate(680,170)">'
            f'<path d="M0 50 Q110 6 220 50 V320 Q110 276 0 320 Z" fill="#fff" stroke="{ink}" stroke-width="10" stroke-linejoin="round"/>'
            f'<path d="M220 50 Q330 6 440 50 V320 Q330 276 220 320 Z" fill="#fff" stroke="{ink}" stroke-width="10" stroke-linejoin="round"/>'
            f'{lines}<path d="M255 110 H330" stroke="{acc}" stroke-width="12" stroke-linecap="round"/>'
            f'<g transform="translate(380,250) rotate(-35)"><rect x="0" y="0" width="150" height="28" rx="4" fill="{acc}" stroke="{ink}" stroke-width="6"/>'
            f'<path d="M150 0 L190 14 L150 28 Z" fill="#fff" stroke="{ink}" stroke-width="6" stroke-linejoin="round"/></g></g>')


def _console(ink: str, acc: str) -> str:  # ひとり総務のIT：管理画面（利用者の一覧とオン・オフ）
    rows = ""
    for i, on in enumerate((True, False, True, True)):
        y = 86 + i * 56
        rows += (f'<circle cx="168" cy="{y + 18}" r="15" fill="{ink}" opacity=".35"/>'
                 f'<rect x="196" y="{y + 6}" width="150" height="13" rx="6" fill="{ink}" opacity=".35"/>'
                 f'<rect x="196" y="{y + 26}" width="96" height="10" rx="5" fill="{ink}" opacity=".18"/>'
                 f'<rect x="372" y="{y + 4}" width="58" height="30" rx="15" fill="{acc if on else "#fff"}" stroke="{ink}" stroke-width="{0 if on else 5}" opacity="{1 if on else .6}"/>'
                 f'<circle cx="{415 if on else 387}" cy="{y + 19}" r="10" fill="#fff" stroke="{ink}" stroke-width="{0 if on else 4}"/>')
    return ('<g transform="translate(650,160)">'
            f'<rect x="0" y="0" width="460" height="330" rx="14" fill="#fff" stroke="{ink}" stroke-width="10"/>'
            f'<path d="M0 56 H460" stroke="{ink}" stroke-width="8"/>'
            + "".join(f'<circle cx="{x}" cy="28" r="9" fill="{ink}" opacity=".35"/>' for x in (32, 60, 88)) +
            f'<rect x="22" y="76" width="104" height="232" rx="8" fill="{ink}" opacity=".1"/>'
            + "".join(f'<rect x="38" y="{y}" width="72" height="12" rx="6" fill="{ink}" opacity=".3"/>' for y in (96, 126, 156)) +
            f'{rows}</g>')


_MOTIFS = {"house": _house, "book": _book, "console": _console}


def _badge(kind: str, ink: str, acc: str) -> str:
    """右上の丸い札の中の小さな絵（分類ごと）。"""
    g = {
        "doc": f'<rect x="-34" y="-44" width="68" height="88" rx="6" fill="#fff" stroke="{ink}" stroke-width="7"/>'
               f'<path d="M-20 -22 H20 M-20 -4 H20 M-20 14 H6" stroke="{ink}" stroke-width="6" stroke-linecap="round"/>'
               f'<circle cx="20" cy="30" r="13" fill="{acc}"/>',
        "yen": f'<circle r="44" fill="#fff" stroke="{ink}" stroke-width="7"/><path d="M-20 -26 L0 0 L20 -26 M0 0 V30 M-18 4 H18 M-18 18 H18" '
               f'fill="none" stroke="{acc}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>',
        "key": f'<circle cx="-18" cy="-14" r="22" fill="#fff" stroke="{ink}" stroke-width="8"/><circle cx="-18" cy="-14" r="7" fill="{acc}"/>'
               f'<path d="M-2 2 L36 40 M20 24 L32 12 M30 34 L40 24" stroke="{ink}" stroke-width="8" stroke-linecap="round"/>',
        "tag": f'<path d="M-40 -10 L-10 -40 H36 V6 L6 36 Z" fill="#fff" stroke="{ink}" stroke-width="7" stroke-linejoin="round"/>'
               f'<circle cx="20" cy="-24" r="7" fill="{acc}"/>',
        "calendar": f'<rect x="-40" y="-34" width="80" height="74" rx="8" fill="#fff" stroke="{ink}" stroke-width="7"/><rect x="-40" y="-34" width="80" height="20" rx="6" fill="{acc}"/>'
                    + "".join(f'<rect x="{x}" y="{y}" width="12" height="10" rx="2" fill="{ink}" opacity=".45"/>' for x in (-26, -6, 14) for y in (-4, 16)),
        "book": f'<path d="M0 -26 Q-22 -38 -42 -30 V32 Q-22 24 0 36 Q22 24 42 32 V-30 Q22 -38 0 -26 Z" fill="#fff" stroke="{ink}" stroke-width="7" stroke-linejoin="round"/>'
                f'<path d="M0 -26 V36" stroke="{acc}" stroke-width="6"/>',
        "cert": f'<rect x="-40" y="-36" width="80" height="58" rx="6" fill="#fff" stroke="{ink}" stroke-width="7"/><circle cx="0" cy="22" r="14" fill="{acc}"/>'
                f'<path d="M-8 34 L-14 50 L0 44 L14 50 L8 34" fill="{acc}"/><path d="M-24 -18 H24 M-24 -4 H10" stroke="{ink}" stroke-width="5" stroke-linecap="round"/>',
        "mail": f'<rect x="-42" y="-30" width="84" height="60" rx="6" fill="#fff" stroke="{ink}" stroke-width="7"/>'
                f'<path d="M-40 -26 L0 6 L40 -26" fill="none" stroke="{acc}" stroke-width="7" stroke-linejoin="round"/>',
        "user": f'<circle cx="0" cy="-14" r="18" fill="#fff" stroke="{ink}" stroke-width="7"/>'
                f'<path d="M-34 40 C-34 10 34 10 34 40" fill="{acc}" stroke="{ink}" stroke-width="7"/>',
        "server": "".join(f'<rect x="-40" y="{y}" width="80" height="24" rx="5" fill="#fff" stroke="{ink}" stroke-width="6"/>'
                          f'<circle cx="26" cy="{y + 12}" r="5" fill="{acc}"/>' for y in (-40, -12, 16)),
    }.get(kind)
    if g is None:
        return f'<g transform="translate(1060,140)">{_wifi(0, 20, acc, .5)}</g>' if kind == "wifi" else ""
    return f'<g transform="translate(1060,140)"><circle r="70" fill="#fff" opacity=".9"/>{g}</g>'


def topic_icon(key: str, ink: str) -> str:
    """トップの「作業から探す」カード用の小さな絵（分類の札をそのまま使う。インラインSVG）。"""
    kind = ICONS.get(key, THEME.get("default_icon", ""))
    g = _badge(kind, ink, THEME.get("accent", "#F28C28")).replace('transform="translate(1060,140)"', "", 1)
    return f'<svg class="topic-ic" viewBox="-75 -75 150 150" width="44" height="44" aria-hidden="true">{g}</svg>' if g else ""


def categories() -> list:
    return list(CATEGORIES)


def eyecatch_svg(a: dict, site_name: str) -> str:
    key, label, _, bg, ink = category(a)
    acc = THEME.get("accent", "#F28C28")
    font = THEME.get("svg_font", "system-ui,'Hiragino Sans','Noto Sans JP',sans-serif")
    pattern = THEME.get("pattern", "dots")
    if pattern == "grid":
        dots = "".join(f'<path d="M{x} 0 V630" stroke="{ink}" stroke-width="2" opacity=".07"/>' for x in range(0, 1200, 40)) + \
               "".join(f'<path d="M0 {y} H1200" stroke="{ink}" stroke-width="2" opacity=".07"/>' for y in range(0, 630, 40))
    elif pattern == "stripes":
        dots = "".join(f'<path d="M{x} 640 L{x + 200} 440" stroke="{ink}" stroke-width="10" opacity=".07"/>' for x in range(-160, 600, 44))
    elif pattern == "none":
        dots = f'<path d="M0 560 H1200" stroke="{ink}" stroke-width="2" opacity=".15"/>'
    else:
        dots = "".join(f'<circle cx="{x}" cy="{y}" r="4" fill="{ink}" opacity=".18"/>' for x in range(40, 560, 48) for y in range(470, 620, 48))
    motif = _MOTIFS.get(THEME.get("motif", ""))
    art = (motif(ink, acc) + _badge(ICONS.get(key, THEME.get("default_icon", "")), ink, acc)) if motif else f'{_laptop(620, 300, ink)}{_icon(key, ink, acc)}'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" role="img" aria-label="{html.escape(label)}のイラスト">'
            f'<rect width="1200" height="630" fill="{bg}"/>{dots}'
            f'<circle cx="930" cy="330" r="250" fill="#fff" opacity=".55"/>'
            f'{art}'
            f'<rect x="60" y="90" width="{60 + 44 * len(label)}" height="76" rx="38" fill="{ink}"/>'
            f'<text x="90" y="142" font-family="system-ui,\'Hiragino Sans\',\'Noto Sans JP\',sans-serif" font-weight="800" font-size="40" fill="#fff">{html.escape(label)}</text>'
            f'<text x="64" y="250" font-family="{html.escape(font, quote=False)}" font-weight="800" font-size="54" fill="{ink}">{html.escape(TAGLINE[0])}</text>'
            f'<text x="64" y="320" font-family="{html.escape(font, quote=False)}" font-weight="800" font-size="54" fill="{ink}">{html.escape(TAGLINE[1])}</text>'
            f'<text x="64" y="400" font-family="system-ui,sans-serif" font-weight="700" font-size="30" fill="{ink}" opacity=".7">{html.escape(site_name)}</text>'
            f'</svg>')


# --- 本文の装飾（Markdown → HTML 変換後に適用） ---------------------------------------

_BOX_LABELS = {
    "この記事でわかること": ("points", "この記事でわかること"),
    "注意": ("warn", "注意"),
    "ポイント": ("point", "ポイント"),
    "確認日": ("note", "確認日"),
}


_ITEM = re.compile(r"\s*([-*+]|\d+\.)\s")


def fix_lists(md: str) -> str:
    """段落の直後に空行なしで続くリスト（「- 」「1. 」）の前に空行を補う。

    Python-Markdown は空行のないリストを段落の一部として扱い、「- 」がそのまま本文に出てしまうため。原稿は変えない。
    """
    out: list[str] = []
    prev, in_code = "", False
    for line in md.split("\n"):
        if line.startswith("```"):
            in_code = not in_code
        if (not in_code and _ITEM.match(line) and not line.startswith(" ") and prev.strip()
                and not _ITEM.match(prev) and not prev.startswith(("|", ">", "#", "    ", "```"))):
            out.append("")
        # 引用（> ）の中でも同じ：「> 見出し」の直後の「> - 項目」の前に「>」だけの行を補う
        if (not in_code and line.startswith(">") and prev.startswith(">") and _ITEM.match(line[1:])
                and prev[1:].strip() and not _ITEM.match(prev[1:])):
            out.append(">")
        out.append(line)
        prev = line
    return "\n".join(out)


def decorate(body: str) -> str:
    # 「先に結論」：段落の太字見出し＋直後のリスト → 結論ボックス
    body = re.sub(r'<p><strong>(先に結論|結論)</strong>：?</p>\s*(<ul>.*?</ul>)',
                  r'<section class="box box-conclusion"><p class="box-label">\1</p>\2</section>', body, flags=re.S)

    # 引用の先頭の太字でボックスの種類を決める。例文（件名・〇〇様など）はメール例文の枠にする
    def bq(m: re.Match) -> str:
        inner = m.group(1)
        head = re.match(r'\s*<p><strong>([^<]{1,20})</strong>', inner)
        if head:
            for k, (cls, label) in _BOX_LABELS.items():
                if head.group(1).startswith(k):
                    rest = inner[head.end():]
                    rest = re.sub(r'^\s*[：:]\s*', '', rest)
                    if rest.lstrip().startswith("</p>"):  # 見出しだけの段落だった（直後にリストなど）
                        rest = rest.lstrip()[4:]
                    elif not rest.lstrip().startswith("<"):  # 見出しの後ろに本文が続く段落
                        rest = "<p>" + rest
                    return f'<aside class="box box-{cls}"><p class="box-label">{label}</p>{rest}</aside>'
        if re.search(r'件名|ご担当者様|お疲れさまです|よろしくお願い', inner):
            return f'<div class="box box-mail"><p class="box-label">例文</p>{inner}</div>'
        return f'<blockquote>{inner}</blockquote>'
    body = re.sub(r'<blockquote>(.*?)</blockquote>', bq, body, flags=re.S)

    # 表は横スクロールの枠に入れる
    body = re.sub(r'<table>(.*?)</table>', r'<div class="table-wrap"><table>\1</table></div>', body, flags=re.S)
    # 比較表：見出しの1列目が「比べること」の表は、選択肢ごとに列の色を分ける（司法書士サイトの「相続する／放棄」の型、2026-12-13）
    body = re.sub(r'<div class="table-wrap"><table>(\s*<thead>\s*<tr>\s*<th[^>]*>比べること)', r'<div class="table-wrap compare"><table>\1', body)
    # 番号つきリストはステップ表示
    body = body.replace("<ol>", '<ol class="steps">')
    # 「- [ ] 項目」のチェックリスト：□ の付いた点線区切りの箇条書きにする（2026-12-14、お手本の check_list の型）
    body = re.sub(r'<ul>(\s*<li>\[ \] )', r'<ul class="checklist">\1', body)
    body = body.replace("<li>[ ] ", "<li>")

    # 「よくある質問」の節：H3 を Q、続く本文を A として表示
    def faq(m: re.Match) -> str:
        sec = m.group(2)
        sec = re.sub(r'<h3 id="([^"]*)">(?:Q[\.．:：]\s*)?(.*?)</h3>', r'<h3 id="\1" class="faq-q">\2</h3>', sec)
        return f'{m.group(1)}<div class="faq">{sec}</div>'
    body = re.sub(r'(<h2 id="[^"]*">よくある質問</h2>)(.*?)(?=<h2 |$)', faq, body, flags=re.S)

    # 「まとめ」の節は色付きの枠
    body = re.sub(r'(<h2 id="[^"]*">まとめ.*?</h2>)(.*?)(?=<h2 |<nav class="related"|$)',
                  r'<section class="box box-summary">\1\2</section>', body, flags=re.S)

    # 広告リンクは枠に入れて目立たせる（A8の素材文言とリンクはそのまま）
    # 段落の途中にあるリンクは、段落をいったん閉じて枠に入れ、空になった段落は消す
    body = re.sub(r'((?:<span class="cta-lead">[^<]*</span><br>\s*)?<a class="cta"[^>]*>[^<]*</a>(?:<img class="a8px"[^>]*>)?)',
                  r'</p><div class="cta-box"><span class="cta-pr">PR</span>\1</div><p>', body)
    body = re.sub(r'<p>\s*</p>', '', body)
    return body


def author_card(site_name: str, author: str, about_href: str = "../about.html", credential: str = "") -> str:
    who = html.escape(f"{site_name} {author}".strip())
    return ('<aside class="author"><div class="author-icon" aria-hidden="true">'
            '<svg viewBox="0 0 64 64" aria-hidden="true" focusable="false"><rect x="10" y="14" width="44" height="30" rx="5" fill="#fff" stroke="currentColor" stroke-width="4"/>'
            '<path d="M4 48 H60 L56 54 H8 Z" fill="currentColor"/></svg></div>'
            f'<div><p class="author-name">この記事を書いた人：{who}</p>'
            + (f'<p class="meta">運営者の資格：{html.escape(credential)}</p>' if credential else '') +
            f'<p class="meta">{html.escape(AUTHOR_NOTE)}'
            '料金や条件は記事内の確認日時点のものです。申し込む前に公式サイトで最新の内容をご確認ください。'
            f'<a href="{about_href}">運営者情報・編集方針</a></p></div></aside>')  # 2026-12-13


CSS = """
.eyecatch{display:block;width:100%;height:auto;aspect-ratio:1200/630;border-radius:14px;margin:8px 0 12px;border:1px solid var(--line)}
.cat{display:inline-block;font-size:12px;font-weight:700;padding:2px 10px;border-radius:999px;background:var(--chip-bg,#E3F0FB);color:var(--chip-fg,#1F3A5F)}
h2{background:var(--navy);color:#fff;border:0;border-radius:10px;padding:.55em .8em;font-size:1.25rem;line-height:1.5}
h2 a{color:#fff}
h3{position:relative;padding-left:1.1em;color:var(--navy)}h3::before{content:"";position:absolute;left:0;top:.45em;width:.6em;height:.6em;border-radius:50%;background:var(--orange)}
.box{position:relative;border-radius:12px;padding:18px 18px 10px;margin:28px 0 20px;background:var(--box);border:2px solid var(--line)}
.box>ul,.box>ol{margin-top:.2em}
.box-label{position:absolute;top:-.95em;left:14px;margin:0;padding:1px 14px;border-radius:999px;font-weight:800;font-size:14px;color:#fff;background:var(--navy)}
.box-conclusion{border-color:var(--orange);background:linear-gradient(var(--box),var(--box)) padding-box}
.box-conclusion .box-label{background:var(--fill-orange)}
.box-conclusion li::marker{color:var(--orange)}
.box-points{border-color:var(--navy)}
.box-points ul{list-style:none;padding-left:0}.box-points li{padding-left:1.6em;position:relative}
.box-points li::before{content:"✓";position:absolute;left:0;color:#fff;background:var(--navy);width:1.2em;height:1.2em;line-height:1.2em;text-align:center;border-radius:50%;font-size:.8em;top:.45em}
.box-warn{border-color:var(--fill-red);background:var(--warn-bg)}.box-warn .box-label{background:var(--fill-red)}
.box-point{border-color:var(--fill-green)}.box-point .box-label{background:var(--fill-green)}
.box-note{border-style:dashed;font-size:14px;color:var(--muted)}.box-note .box-label{background:var(--muted)}
.box-mail{border-style:dashed;font-size:15px;background:var(--mail-bg)}.box-mail .box-label{background:var(--muted)}
.box-summary{border-color:var(--navy)}.box-summary>h2{margin:-18px -18px 14px;border-radius:10px 10px 0 0}
blockquote{margin:16px 0;padding:8px 16px;border-left:4px solid var(--line);color:var(--muted)}
.table-wrap{overflow-x:auto;margin:16px 0;border-radius:10px;border:1px solid var(--line)}
.table-wrap table{display:table;margin:0;min-width:520px}
.table-wrap th{background:var(--navy);color:#fff;white-space:nowrap}.table-wrap tr:nth-child(even) td{background:var(--stripe)}
.table-wrap th,.table-wrap td{border:0;border-bottom:1px solid var(--line)}
ol.steps{list-style:none;counter-reset:st;padding-left:0}
ol.steps>li{counter-increment:st;position:relative;padding:0 0 12px 2.6em;margin:0}
ol.steps>li::before{content:counter(st);position:absolute;left:0;top:.1em;width:1.8em;height:1.8em;line-height:1.8em;text-align:center;border-radius:50%;background:var(--fill-orange);color:#fff;font-weight:800;font-size:.9em}
ol.steps>li:not(:last-child)::after{content:"";position:absolute;left:.85em;top:2.1em;bottom:2px;width:2px;background:var(--line)}
.faq h3.faq-q{padding:12px 14px 12px 2.6em;background:var(--box);border-radius:10px;border:1px solid var(--line)}
.faq h3.faq-q::before{content:"Q";top:.55em;left:.6em;width:1.5em;height:1.5em;line-height:1.5em;text-align:center;color:#fff;background:var(--navy);font-size:.9em;border-radius:6px}
.faq h3.faq-q+p{position:relative;padding-left:2.6em}
.faq h3.faq-q+p::before{content:"A";position:absolute;left:.6em;top:.15em;width:1.5em;height:1.5em;line-height:1.5em;text-align:center;color:#fff;background:var(--fill-orange);font-weight:800;font-size:.9em;border-radius:6px}
.cta-box{position:relative;text-align:center;background:var(--cta-bg);border:2px solid var(--orange);border-radius:14px;padding:36px 16px 18px;margin:24px 0}
.cta-box .cta-lead{display:block;margin:0 0 10px;color:var(--fg);font-weight:700;font-size:15px}
.cta-box br{display:none}
.cta-box .cta{display:block;max-width:420px;margin:0 auto;background:var(--fill-orange);color:#fff;font-size:1.05rem;padding:16px 20px;border-radius:999px;box-shadow:0 4px 0 var(--fill-orange-dark)}
.cta-box .cta::after{content:" ›";font-weight:800}
.cta-box .cta:hover{box-shadow:0 6px 0 var(--fill-orange-dark)}
.cta-pr{position:absolute;top:8px;right:10px;font-size:13px;line-height:1.4;color:var(--muted);border:1px solid var(--line);border-radius:4px;padding:0 6px}
details.toc summary{cursor:pointer;font-weight:700;list-style:none}details.toc summary::-webkit-details-marker{display:none}
details.toc summary::after{content:"（閉じる）";font-weight:400;font-size:13px;color:var(--muted)}details.toc:not([open]) summary::after{content:"（開く）"}
details.toc ul{margin-top:6px}
.author{display:flex;gap:14px;align-items:flex-start;background:var(--box);border:1px solid var(--line);border-radius:12px;padding:16px;margin:32px 0}
.author-icon{flex:0 0 56px;height:56px;border-radius:50%;background:var(--navy);color:var(--orange);display:flex;align-items:center;justify-content:center}
.author-icon svg{width:36px;height:36px}.author-name{margin:0 0 4px;font-weight:800;color:var(--navy)}.author .meta{margin:0;line-height:1.7}
ul.grid{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px}
ul.grid li{margin:0}
a.card.post{padding:0;margin:0;height:100%;display:flex;flex-direction:column}
a.card.post img{width:100%;height:auto;aspect-ratio:1200/630;display:block;border:0;border-radius:0;margin:0}
a.card.post .post-body{padding:10px 14px 14px}
a.card.post strong{display:block;font-size:15px;line-height:1.5;margin:6px 0 4px}
a.card.post .meta{font-size:12px;line-height:1.6}
.hero-illust{display:block;width:100%;max-width:420px;margin:8px auto 0}
@media (prefers-color-scheme:dark){.box-label{color:#121417}.cta-box .cta{color:#121417}h2{color:#121417}h2 a{color:#121417}.table-wrap th{color:#121417}.faq h3.faq-q::before{color:#121417}ol.steps>li::before,.faq h3.faq-q+p::before{color:#121417}}
:root{--warn-bg:#fff5f4;--mail-bg:#fbfaf7;--stripe:#faf6ee;--cta-bg:#fff8ef;--fill-orange:#B35400;--fill-orange-dark:#7a3900;--fill-red:#B33A35;--fill-green:#2F7D4A}
@media (prefers-color-scheme:dark){:root{--warn-bg:#2a1a1a;--mail-bg:#181b20;--stripe:#181b20;--cta-bg:#241c12;--fill-orange:#F28C28;--fill-orange-dark:#9c560f;--fill-red:#e57373;--fill-green:#6cc48a}}
"""

# --- サイトごとの見出し・枠の型（THEME["style"]）。2026-12-13、新サイト3つを道具箱と見分けられるように -------------
_SERIF = '"Hiragino Mincho ProN","Yu Mincho",YuMincho,"BIZ UDPMincho","Noto Serif JP",serif'
STYLE_CSS = {
    # 離れた実家：40〜60代向け。明朝の見出し、紙のような地、二重線の見出し、少し大きい本文
    "jikka": f"""
body{{font-size:17px;line-height:1.95;letter-spacing:.02em}}
h1,h2,h3,.site-header a,a.card.post strong,.author-name{{font-family:{_SERIF};font-weight:700}}
.site-header a::before{{width:.8em;height:.72em;border-radius:0;background:var(--orange);clip-path:polygon(50% 0,100% 46%,86% 46%,86% 100%,14% 100%,14% 46%,0 46%)}}
h2{{background:none;color:var(--navy);border:0;border-top:3px double var(--navy);border-bottom:1px solid var(--line);border-radius:0;padding:.7em .1em .5em;font-size:1.4rem}}
h2 a{{color:var(--navy)}}
h3{{padding-left:.9em}}h3::before{{width:.28em;height:1.05em;top:.42em;border-radius:2px}}
.hero{{background-image:none;border:1px solid var(--line)}}.hero::after{{display:none}}
.hero h1{{font-size:1.9rem;letter-spacing:.06em}}
.box-summary>h2{{margin:0 0 12px;border-top:0;padding-top:0}}
.card::after{{display:none}}.card,a.card.post{{border-radius:4px}}.card:hover{{box-shadow:0 6px 18px rgba(0,0,0,.08)}}
a.card.post img{{border-bottom:1px solid var(--line)}}
@media (prefers-color-scheme:dark){{h2,h2 a{{color:var(--navy)}}}}
""",
    # 資格と給付金：25〜45歳の会社員向け。明るい地、左の太線＋薄い塗りの見出し、丸いカード、手順を目立たせる
    "shikaku": """
h2{background:var(--h2-bg);color:var(--navy);border:0;border-left:8px solid var(--orange);border-radius:4px 12px 12px 4px;padding:.55em .8em}
h2 a{color:var(--navy)}
h3{padding-left:1.3em}h3::before{width:.62em;height:.62em;border-radius:2px;transform:rotate(45deg);top:.52em}
.site-header a::before{border-radius:50%}
.hero{background-image:repeating-linear-gradient(135deg,var(--dot1) 0 2px,transparent 2px 14px);background-size:auto}
.hero::after{background:linear-gradient(100deg,var(--box) 45%,transparent 95%)}
.card,a.card.post{border-radius:18px}.cat{border-radius:6px}
ol.steps>li::before{border-radius:8px}
.box-summary>h2{border-radius:4px 12px 0 0}
@media (prefers-color-scheme:dark){h2,h2 a{color:var(--navy)}}
""",
    # ひとり総務のIT：管理画面・ヘルプセンターの型。白地、細い線、角の小さい枠、上に色の帯
    "soumu": """
.site-header{border-top:4px solid var(--navy)}
.site-header a::before{width:.9em;height:.9em;border-radius:2px;vertical-align:-.08em;background:linear-gradient(var(--navy) 0 0) 0 0/44% 44% no-repeat,linear-gradient(var(--orange) 0 0) 100% 0/44% 44% no-repeat,linear-gradient(var(--orange) 0 0) 0 100%/44% 44% no-repeat,linear-gradient(var(--navy) 0 0) 100% 100%/44% 44% no-repeat}
h2{background:none;color:var(--fg);border:0;border-bottom:1px solid var(--line);border-radius:0;padding:.4em 0 .4em .9em;font-size:1.3rem;position:relative}
h2::before{content:"";position:absolute;left:0;top:.5em;bottom:.5em;width:4px;border-radius:2px;background:var(--navy)}
h2 a{color:var(--fg)}
h3::before{border-radius:1px;width:.45em;height:.45em;top:.62em;background:var(--navy)}
.hero{background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);background-size:22px 22px;background-position:0 0;border:1px solid var(--line)}
.hero::after{background:linear-gradient(100deg,var(--box) 40%,transparent 90%)}
.card,a.card.post,.box,.toc,.related,.table-wrap,.author{border-radius:6px}
.card::after{display:none}.card:hover{box-shadow:0 4px 14px rgba(0,0,0,.08)}
.cat{border-radius:4px}
ol.steps>li::before{border-radius:4px}
.box-summary>h2{margin:0 0 12px;padding-top:0}
main code{background:var(--stripe);padding:0 .3em;border-radius:3px}
@media (prefers-color-scheme:dark){h2,h2 a{color:var(--fg)}}
""",
}


def theme_css() -> str:
    """config の theme から、色（CSS変数）と見出し・枠の型を足す。道具箱（theme なし）は空文字で今までどおり。"""
    if not THEME:
        return ""
    def _vars(d: dict) -> str:
        return ";".join(f"--{k}:{v}" for k, v in (d or {}).items())
    out = f"\n:root{{{_vars(THEME.get('vars'))}}}\n"
    if THEME.get("dark"):
        out += f"@media (prefers-color-scheme:dark){{:root{{{_vars(THEME['dark'])}}}}}\n"
    return out + STYLE_CSS.get(THEME.get("style", ""), "")

# トップの「作業から探す」（site.design.topics、2026-12-13。Microsoft Learn・マナビDXの作業別・目的別の入口の型）
CSS += """
.topics{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:10px;list-style:none;padding:0;margin:12px 0 8px}
.topics li{margin:0}
.topics a,.topics .soon{display:flex;gap:10px;align-items:center;height:100%;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--box);color:var(--fg);text-decoration:none}
.topics a:hover{border-color:var(--navy);box-shadow:0 4px 14px rgba(0,0,0,.07)}
.topics .topic-ic{flex:0 0 44px;border-radius:50%;background:var(--chip-bg)}
.topics b{display:block;font-size:15px;line-height:1.4;color:var(--chip-fg)}
.topics small{display:block;font-size:12px;color:var(--muted)}
.topics .soon{opacity:.7}
@media (prefers-color-scheme:dark){.topics b{color:var(--navy)}}
"""
# 記事の札（給付金の種類など）
CSS += """
.bdgs{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:4px 0 8px;font-size:13px}
.bdg{display:inline-block;padding:1px 9px;border-radius:6px;border:1.5px solid var(--navy);color:var(--navy);font-weight:700;font-size:12px;line-height:1.6;background:var(--box)}
.bdg-label{font-weight:700;color:var(--muted);font-size:12px}
.bdg-note{flex-basis:100%;font-size:12px;color:var(--muted);line-height:1.6}
.bdg-note a{margin-left:4px}
a.card.post .bdgs{margin:2px 0 4px}
"""
# 比較表（1列目が「比べること」の表）
CSS += """
.compare table{min-width:560px}
.compare th:first-child,.compare td:first-child{width:7.5em;background:var(--stripe);color:var(--fg);font-weight:700}
.compare thead th:first-child{background:var(--stripe);color:var(--muted);font-size:13px}
.compare thead th:nth-child(2){background:var(--navy);color:#fff}
.compare thead th:nth-child(3){background:var(--fill-orange);color:#fff}
.compare td:nth-child(2){border-left:3px solid var(--navy)}
.compare td:nth-child(3){border-left:3px solid var(--fill-orange)}
.compare tr:nth-child(even) td{background:transparent}
.compare tr:nth-child(even) td:first-child{background:var(--stripe)}
@media (prefers-color-scheme:dark){.compare thead th:nth-child(2),.compare thead th:nth-child(3){color:#121417}}
"""


# --- 読みやすさ優先の型（2026-12-14、運営者が挙げたお手本「Wi-Fiの森 光回線おすすめ」の構成に倣う） -------------
# 見た目そのものは写さず、効いている「型」だけを取り入れる：白い地・広い本文、塗りの帯のH2、2色の下線のH3、
# 上に帯のある囲み、チェック付きの箇条書き（点線の区切り）、太字に黄色のマーカー、目次の枠、影付きの丸いボタン。
# 色はサイトごとの --navy（主色）をそのまま使い、4サイトを見分けられるようにする。build.py で最後に足すので各サイトの型より優先。
MODEL_CSS = """
:root{--marker:#FCF3A0;--th-bg:#F3F5F8;--cta:#D9363E;--cta-dark:#A3262C}
@media (prefers-color-scheme:light){body{background:#FDFDFD}.site-header{background:rgba(253,253,253,.88)}}
@media (prefers-color-scheme:dark){:root{--marker:rgba(240,214,80,.28);--th-bg:#1d2229;--cta:#C8343A;--cta-dark:#8a2428}}  /* 2026-12-14 白文字とのコントラスト 3.91→5.24（UI UX Pro Max：本文サイズは4.5以上） */
main,footer,.site-header>div{max-width:860px}
body{line-height:1.8}
main p{margin:0 0 1.4em}
h1,h2,h3,.site-header a,a.card.post strong,.author-name{font-family:inherit}
main h2{background:var(--navy);color:#fff;border:0;border-radius:0;padding:.7em 1em;font-size:1.3rem;line-height:1.45;margin:2.4em 0 1.1em;letter-spacing:.02em}
main h2::before{display:none}
main h2 a{color:#fff}
main h3:not(.faq-q){position:relative;padding:0 .3em .45em;margin:2em 0 .9em;color:var(--fg);font-size:1.15rem}
main h3:not(.faq-q)::before{content:"";position:absolute;left:0;right:0;top:auto;bottom:0;width:auto;height:3px;border-radius:0;transform:none;background:linear-gradient(90deg,var(--navy) 0 30%,var(--line) 30% 100%)}
main :is(p,li,td)>strong{background:linear-gradient(transparent 62%,var(--marker) 62%);padding:0 2px;font-weight:700}
.box{border:1.5px solid var(--navy);border-radius:0;padding:0 20px 8px;margin:28px 0;background:var(--box)}
.box-label{position:static;display:block;margin:0 -20px 14px;padding:7px 12px;border-radius:0;text-align:center;font-size:15px;font-weight:700;letter-spacing:.04em}
.box-conclusion{border-color:var(--navy);background:var(--box)}
.box-conclusion .box-label{background:var(--navy)}
.box-warn{border-color:var(--fill-red)}
.box-point{border-color:var(--fill-green)}
.box-note,.box-mail{border:1.5px dashed var(--line)}
.box-summary{padding-top:0}.box-summary>h2{margin:0 -20px 14px}
.box ul{list-style:none;padding-left:0;margin:0 0 6px}
.box ul>li{position:relative;padding:0 0 .6em 1.8em;margin:0 0 .6em;border-bottom:1px dashed var(--line)}
.box ul>li:last-child{border-bottom:0;margin-bottom:0}
.box ul>li::before{content:"";position:absolute;left:.2em;top:.48em;width:.72em;height:.38em;background:none;border:0;border-left:3px solid var(--navy);border-bottom:3px solid var(--navy);border-radius:0;transform:rotate(-45deg)}
.box-warn ul>li::before{border-color:var(--fill-red)}
.box-point ul>li::before{border-color:var(--fill-green)}
ul.checklist{list-style:none;padding:14px 18px;margin:12px 0 20px;border:1.5px solid var(--line);background:var(--box)}
ul.checklist>li{position:relative;padding:0 0 .6em 1.9em;margin:0 0 .6em;border-bottom:1px dashed var(--line)}
ul.checklist>li:last-child{border-bottom:0;margin-bottom:0;padding-bottom:0}
ul.checklist>li::before{content:"";position:absolute;left:0;top:.3em;width:1.05em;height:1.05em;border:2px solid var(--navy);border-radius:3px;background:var(--box)}
.table-wrap{border-radius:0;border:1px solid var(--line)}
.table-wrap th{background:var(--th-bg);color:var(--fg);font-size:14px;border-bottom:2px solid var(--navy)}
.table-wrap td{font-size:15px}
.table-wrap th,.table-wrap td{padding:10px 12px;border-right:1px solid var(--line)}
.table-wrap th:last-child,.table-wrap td:last-child{border-right:0}
details.toc{border:1px solid var(--line);border-radius:0;background:var(--box);padding:16px 22px;margin:28px 0}
details.toc>div.toc{padding:0;margin:0;border:0;background:none}
details.toc summary{font-size:17px;padding-bottom:.6em;margin-bottom:.6em;border-bottom:1px dashed var(--line)}
details.toc ul{list-style:none;padding-left:0;counter-reset:tc}
details.toc li{counter-increment:tc;padding:.2em 0 .2em 2em;position:relative}
details.toc li::before{content:counter(tc);position:absolute;left:0;top:.35em;width:1.5em;height:1.5em;line-height:1.5em;text-align:center;font-size:.8em;font-weight:700;color:#fff;background:var(--navy);border-radius:50%}
.cta-box{border:1.5px solid var(--line);border-radius:6px;background:var(--cta-bg)}
.cta-box .cta{background:var(--cta);color:#fff;border-radius:999px;box-shadow:0 2px 2px rgba(0,0,0,.1),0 6px 12px -4px rgba(0,0,0,.28);transition:transform .15s ease,box-shadow .15s ease}
.cta-box .cta:hover{transform:translateY(-2px);box-shadow:0 4px 4px rgba(0,0,0,.1),0 10px 16px -6px rgba(0,0,0,.3)}
.cta-box img.a8px{position:absolute;left:0;bottom:0;width:1px;height:1px}
.faq h3.faq-q{border-radius:0}
.author,.related,.card,a.card.post{border-radius:6px}
@media (prefers-color-scheme:dark){main h2,main h2 a,.box-label,details.toc li::before{color:#121417}.cta-box .cta{color:#fff}}
"""

# キーボードで移動したとき、いまどこにいるかを見せる枠（2026-12-14、UI UX Pro Max 優先度1「Keyboard nav」・MotionSites review「Hover/focus states」）
# 記事の計算機の入力欄は高さ32px・16px（16px未満だと iPhone の Safari が入力時に画面を拡大する。2026-12-23）
# :focus-visible なので、マウス・タップでは出ない。色はサイトの主色（--navy、ダークモードでは明るい色）。
MODEL_CSS += """
a:focus-visible,button:focus-visible,summary:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:3px solid var(--navy);outline-offset:2px}
.cta-box .cta:focus-visible{outline-offset:4px}
main input[type=number],main form.calc select{font-size:16px;min-height:32px;box-sizing:border-box}
"""

# 目次・「先に結論」から飛んだ見出しが、上に固定したヘッダーの下に隠れないようにする（2026-12-14、UI UX Pro Max 優先度9「Navigation」）
# 2026-12-20（UI-010）：見出しごとの scroll-margin-top から、ページ全体の scroll-padding-top に替えた。idのないリンクへ Shift+Tab で戻るときもヘッダーに隠れない。両方を指定すると余白が足し算になるので、片方だけにする。
# 動きを減らす設定の読者には、なめらかなスクロールを使わない（MotionSites craft「reduced motion respected」）。
MODEL_CSS += """
html{scroll-padding-top:76px}
@media (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
"""

# スマホで押す場所を44px以上に（2026-12-14、UI UX Pro Max 優先度2「Touch：Min size 44×44px」）
# 点検でヘッダーのサイト名・パンくず・目次のリンクが16〜25pxだった。指で操作する端末（pointer:coarse）だけに効かせ、
# ヘッダー・パンくずは負のマージンで見た目の高さを変えずに押せる範囲だけ広げる。
MODEL_CSS += """
@media (pointer:coarse){
.site-header a{display:inline-block;padding:10px 0;margin:-10px 0}
.crumbs a{display:inline-block;padding:14px 0;margin:-14px 0}
details.toc summary{display:block;min-height:44px;box-sizing:border-box;padding-top:10px}
details.toc li a{display:inline-block;padding:8px 0}
details.toc li::before{top:calc(.35em + 8px)}
}
"""
