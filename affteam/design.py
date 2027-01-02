"""記事の分類と、本文の部品（結論・注意・手順・よくある質問・広告の枠）の組み立て。色・書体・骨格・挿絵は affteam/skins/ にある。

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
    ("kisei", "帰省・連休", ("帰省", "年末年始"), "#FDEBD6", "#A34E00"),
    ("cafe", "フリーWi-Fi", ("カフェ", "フリーWi-Fi", "Wi-Fi", "WiFi"), "#E6F4EA", "#276B3F"),
    ("router", "ホームルーター", ("ホームルーター",), "#EDE7F6", "#5B3FA0"),
    ("fiber", "光回線", ("光回線", "光", "開通", "値上げ"), "#FFF4D6", "#7F5800"),
    ("ip", "IP制限・固定IP", ("固定IP", "IP"), "#E0F2F1", "#1F6F6A"),
    ("vpn", "VPN", ("VPN",), "#E3F0FB", "#1F3A5F"),
    ("desk", "在宅ワークの道具", ("チェア", "椅子", "デスク"), "#F3EFE6", "#6B5532"),
]
_DEFAULT = ("telework", "在宅ワークの通信", (), "#E3F0FB", "#1F3A5F")
# 著者欄の説明（サイトごとに config.yaml の site.design で上書きする）
AUTHOR_NOTE = "在宅ワークの通信の困りごとを、公式情報と仕様をもとに確かめて整理しています。"


def configure(site: dict) -> None:
    """config.yaml の site.design で分類・色・文言を差し替える（無ければ在宅ワーク道具箱の既定のまま）。"""
    global CATEGORIES, _DEFAULT, AUTHOR_NOTE
    d = (site or {}).get("design") or {}
    if d.get("categories"):
        CATEGORIES = [(c["key"], c["label"], tuple(c.get("words", [])), c["bg"], c["ink"]) for c in d["categories"]]
    if d.get("default"):
        c = d["default"]
        _DEFAULT = (c["key"], c["label"], (), c["bg"], c["ink"])
    if d.get("author_note"):
        AUTHOR_NOTE = d["author_note"]


def category(a: dict) -> tuple:
    # 原稿に category（分類のキー）があればそれを使う。語だけでは違う棚に入る記事のため（例：WiMAXの「Wi-Fi 7」が「フリーWi-Fi」に入る）
    for c in CATEGORIES:
        if c[0] == a.get("category"):
            return c
    # 狙う検索語（keyword）を先に見て、無ければタイトルで判定する
    for text in (str(a.get("keyword", "")), str(a.get("title", ""))):
        for c in CATEGORIES:
            if any(w in text for w in c[2]):
                return c
    return _DEFAULT


def categories() -> list:
    return list(CATEGORIES)


def default_label() -> str:
    return _DEFAULT[1]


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


def author_card(site_name: str, author: str, about_href: str = "../about.html", icon: str = "") -> str:
    who = html.escape(f"{site_name} {author}".strip())
    return ('<aside class="author"><div class="author-icon" aria-hidden="true">'
            f'{icon}</div>'
            f'<div><p class="author-name">この記事を書いた人：{who}</p>'
            f'<p class="meta">{html.escape(AUTHOR_NOTE)}'
            '料金や条件は記事内の確認日時点のものです。申し込む前に公式サイトで最新の内容をご確認ください。'
            f'<a href="{about_href}">運営者情報・編集方針</a></p></div></aside>')  # 2026-12-13
