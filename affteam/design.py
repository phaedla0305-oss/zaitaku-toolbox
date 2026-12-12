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


def configure(site: dict) -> None:
    """config.yaml の site.design で分類・色・文言を差し替える（無ければ在宅ワーク道具箱の既定のまま）。"""
    global CATEGORIES, _DEFAULT, TAGLINE, AUTHOR_NOTE
    d = (site or {}).get("design") or {}
    if d.get("categories"):
        CATEGORIES = [(c["key"], c["label"], tuple(c.get("words", [])), c["bg"], c["ink"]) for c in d["categories"]]
    if d.get("default"):
        c = d["default"]
        _DEFAULT = (c["key"], c["label"], (), c["bg"], c["ink"])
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


def eyecatch_svg(a: dict, site_name: str) -> str:
    key, label, _, bg, ink = category(a)
    acc = "#F28C28"
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="4" fill="{ink}" opacity=".18"/>' for x in range(40, 560, 48) for y in range(470, 620, 48))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" role="img" aria-label="{html.escape(label)}のイラスト">'
            f'<rect width="1200" height="630" fill="{bg}"/>{dots}'
            f'<circle cx="930" cy="330" r="250" fill="#fff" opacity=".55"/>'
            f'{_laptop(620, 300, ink)}{_icon(key, ink, acc)}'
            f'<rect x="60" y="90" width="{60 + 44 * len(label)}" height="76" rx="38" fill="{ink}"/>'
            f'<text x="90" y="142" font-family="system-ui,\'Hiragino Sans\',\'Noto Sans JP\',sans-serif" font-weight="800" font-size="40" fill="#fff">{html.escape(label)}</text>'
            f'<text x="64" y="250" font-family="system-ui,\'Hiragino Sans\',\'Noto Sans JP\',sans-serif" font-weight="800" font-size="54" fill="{ink}">{html.escape(TAGLINE[0])}</text>'
            f'<text x="64" y="320" font-family="system-ui,\'Hiragino Sans\',\'Noto Sans JP\',sans-serif" font-weight="800" font-size="54" fill="{ink}">{html.escape(TAGLINE[1])}</text>'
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
    # 番号つきリストはステップ表示
    body = body.replace("<ol>", '<ol class="steps">')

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


def author_card(site_name: str, author: str) -> str:
    who = html.escape(f"{site_name} {author}".strip())
    return ('<aside class="author"><div class="author-icon" aria-hidden="true">'
            '<svg viewBox="0 0 64 64" aria-hidden="true" focusable="false"><rect x="10" y="14" width="44" height="30" rx="5" fill="#fff" stroke="currentColor" stroke-width="4"/>'
            '<path d="M4 48 H60 L56 54 H8 Z" fill="currentColor"/></svg></div>'
            f'<div><p class="author-name">この記事を書いた人：{who}</p>'
            f'<p class="meta">{html.escape(AUTHOR_NOTE)}'
            '料金や条件は記事内の確認日時点のものです。申し込む前に公式サイトで最新の内容をご確認ください。</p></div></aside>')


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
.cta-box{position:relative;text-align:center;background:var(--cta-bg);border:2px solid var(--orange);border-radius:14px;padding:22px 16px 18px;margin:24px 0}
.cta-box .cta-lead{display:block;margin:0 0 10px;color:var(--fg);font-weight:700;font-size:15px}
.cta-box br{display:none}
.cta-box .cta{display:block;max-width:420px;margin:0 auto;background:var(--fill-orange);color:#fff;font-size:1.05rem;padding:16px 20px;border-radius:999px;box-shadow:0 4px 0 var(--fill-orange-dark)}
.cta-box .cta::after{content:" ›";font-weight:800}
.cta-box .cta:hover{box-shadow:0 6px 0 var(--fill-orange-dark)}
.cta-pr{position:absolute;top:8px;right:10px;font-size:11px;color:var(--muted);border:1px solid var(--line);border-radius:4px;padding:0 6px}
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
