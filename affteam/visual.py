"""記事を読みやすくする図解・強調・比較の部品（2026-12-14、運営者が挙げたお手本の型に倣う。見た目・文言・データは自前）

- 冒頭の図解：記事の章（H2）を、絵の付いた番号つきの流れ図にする
- 章ごとの要約図：各H2の直後に、その章の太字（要点）を絵の付いた札にまとめる
- 蛍光線：太字は黄色、注意・できないこと・費用がかかることはピンク
- 比較表：選択肢の表にチェック欄と並べ替えを付け、「チェックしたものだけ比べる」ができる（COMPARE_JS）
すべて build 時に HTML から作る。原稿（.md）は変えない。
"""
from __future__ import annotations

import html
import re

# --- 小さな絵（24x24、線で描く）。見出しの言葉で選ぶ ---------------------------------
_ICONS = {
    "yen": '<path d="M6 4l6 8 6-8M12 12v8M7 13h10M7 17h10"/>',
    "calendar": '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M8 3v4M16 3v4"/>',
    "warn": '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17v.5"/>',
    "doc": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4M9.5 12h5M9.5 16h5"/>',
    "check": '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 12l3 3 5-6"/>',
    "steps": '<path d="M4 18h5v-4h5v-4h6"/><circle cx="20" cy="6" r="2"/>',
    "house": '<path d="M4 11l8-7 8 7"/><path d="M6 10v10h12V10M10 20v-5h4v5"/>',
    "mail": '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 8l9 6 9-6"/>',
    "server": '<rect x="4" y="4" width="16" height="6" rx="1.5"/><rect x="4" y="14" width="16" height="6" rx="1.5"/><path d="M8 7h.5M8 17h.5"/>',
    "net": '<circle cx="12" cy="12" r="8"/><path d="M4 12h16M12 4c3 3 3 13 0 16M12 4c-3 3-3 13 0 16"/>',
    "wifi": '<path d="M3 9a13 13 0 0118 0M6 12.5a8.5 8.5 0 0112 0M9 16a4 4 0 016 0"/><circle cx="12" cy="19" r="1"/>',
    "key": '<circle cx="8" cy="12" r="4"/><path d="M12 12h9M18 12v3M21 12v2"/>',
    "people": '<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><circle cx="17" cy="9" r="2.5"/><path d="M15.5 14.2c2.9-.6 5.5 1.6 5.5 4.8"/>',
    "book": '<path d="M12 6c-2-1.5-5-2-8-1.5V19c3-.5 6 0 8 1.5 2-1.5 5-2 8-1.5V4.5c-3-.5-6 0-8 1.5zM12 6v14.5"/>',
    "compare": '<path d="M12 3v18M5 7l-3 6h6zM19 7l-3 6h6z"/><path d="M5 7h14"/>',
    "search": '<circle cx="11" cy="11" r="6"/><path d="M16 16l5 5"/>',
    "shield": '<path d="M12 3l8 3v6c0 4.5-3.4 8.2-8 9-4.6-.8-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "q": '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 015 0c0 1.8-2.5 2-2.5 4M12 16.5v.5"/>',
}
_ICON_WORDS = [  # 上から順に見て、最初に当たったもの
    ("q", r"よくある質問|FAQ"), ("check", r"チェック|確かめ|確認|点検"), ("warn", r"注意|リスク|落とし穴|気をつけ|できない|対象外|期限切れ"),
    ("yen", r"費用|料金|円|いくら|総額|給付|手数料|税|値上げ|月額|安"), ("calendar", r"期限|いつ|日程|時期|試験日|日まで|か月|年度"),
    ("compare", r"比べ|比較|違い|どっち|選び|向いて"), ("steps", r"順番|手順|流れ|やること|進め|移す|ステップ"),
    ("mail", r"メール|DNS|SPF|DKIM|DMARC|連絡"), ("server", r"サーバー|ドメイン|ホームページ"), ("key", r"アカウント|パスワード|ログイン|IP|VPN"),
    ("wifi", r"Wi-?Fi|ホームルーター|テザリング|回線|光"), ("house", r"実家|空き家|家|登記|相続|建物"), ("people", r"会社|人事|家族|親|取引先|上司"),
    ("book", r"資格|試験|講座|学び|勉強|簿記"), ("doc", r"手続き|申請|書類|届|制度|要件|契約"), ("shield", r"防犯|安全|守る|保険"),
]


def icon_for(text: str) -> str:
    for key, pat in _ICON_WORDS:
        if re.search(pat, text):
            return key
    return "doc"


def icon_svg(key: str, cls: str = "vi-ic") -> str:
    return (f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{_ICONS.get(key, _ICONS["doc"])}</svg>')


def _plain(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


_SKIP_H2 = re.compile(r"よくある質問|チェックリスト|まとめ|参考|出典|関連")


# --- 蛍光線：注意・できないこと・費用がかかることはピンク --------------------------------
_PINK = re.compile(r"できません|できない|ありません|しない|ません[。、]?$|注意|対象外|リセット|解除|失|かかり続け|止まる|消え|切れ|おそれ|違反|過料|使えな|戻ります|廃止|ペナルティ|解約金|違約金|無効|不支給|支給されな|罰則")


def markers(body: str) -> str:
    def f(m: re.Match) -> str:
        inner = m.group(1)
        return f'<strong class="mk-pink">{inner}</strong>' if _PINK.search(_plain(inner)) else m.group(0)
    # 太字だけの段落（「水道」「この記事でわかること」など）は小見出しとして扱い、蛍光線を付けない
    body = re.sub(r"<p><strong>([^<]{1,30})</strong></p>", r'<p class="lead-h">\1</p>', body)
    return re.sub(r"<strong>(.*?)</strong>", f, body, flags=re.S)


# --- 冒頭の図解（この記事の流れ）と、章ごとの要約図 ---------------------------------------
def _sections(body: str):
    """(h2の開始位置, h2の終了位置, 見出しHTML, id, 次のh2までの本文) を返す"""
    hs = list(re.finditer(r'<h2 id="([^"]*)">(.*?)</h2>', body, flags=re.S))
    out = []
    for i, m in enumerate(hs):
        end = hs[i + 1].start() if i + 1 < len(hs) else len(body)
        out.append((m.start(), m.end(), m.group(2), m.group(1), body[m.end():end]))
    return out


def flow_figure(body: str) -> str:
    secs = [s for s in _sections(body) if not _SKIP_H2.search(_plain(s[2]))]
    if len(secs) < 3:
        return ""
    items = []
    for n, (_, _, h, hid, _) in enumerate(secs[:8], 1):
        t = re.sub(r"^\s*\d+[\.．]\s*", "", _plain(h))
        t = re.split(r"[：:。？?（(]", t)[0] if len(t) > 22 else t
        items.append(f'<li><a href="#{html.escape(hid)}"><span class="vi-n">{n}</span>{icon_svg(icon_for(_plain(h)))}'
                     f'<span class="vi-t">{html.escape(t)}</span></a></li>')
    return ('<figure class="vi-flow" aria-label="この記事の流れ（図解）"><figcaption>図解：この記事の流れ</figcaption>'
            f'<ol>{"".join(items)}</ol></figure>')


def chapter_cards(body: str) -> str:
    secs = _sections(body)
    if not secs:
        return body
    out, pos, n = [], 0, 0
    for start, hend, h, _, sec in secs:
        out.append(body[pos:hend])
        pos = hend
        if _SKIP_H2.search(_plain(h)):
            continue
        n += 1
        # 章の中の太字を要点として拾う（表・囲みの中も含む。重複・長すぎるものは除く）
        pts, seen = [], set()
        for m in re.finditer(r'<strong(?: class="([^"]*)")?>(.*?)</strong>', sec, flags=re.S):
            t = _plain(m.group(2)).rstrip("。、：:")
            if 4 <= len(t) <= 34 and t not in seen and not re.match(r"^(Q|A)[\.．]", t):
                seen.add(t)
                pts.append((t, "pink" if (m.group(1) or "") == "mk-pink" else ""))
            if len(pts) == 3:
                break
        if len(pts) < 2:
            continue
        lis = "".join(f'<li class="{c}">{html.escape(t)}</li>' if c else f"<li>{html.escape(t)}</li>" for t, c in pts)
        out.append(f'<figure class="vi-card" aria-label="この章の要点"><div class="vi-card-ic">{icon_svg(icon_for(_plain(h) + " " + pts[0][0]), "vi-ic-lg")}'
                   f'<span>{n}章</span></div><div class="vi-card-b"><figcaption>この章の要点</figcaption><ul>{lis}</ul></div></figure>')
    out.append(body[pos:])
    return "".join(out)


def apply(body: str) -> str:
    body = markers(body)
    fig = flow_figure(body)
    body = chapter_cards(body)
    if fig:  # 結論の囲みの直後（なければ最初のH2の前）に置く
        m = re.search(r'</section>', body) if body.lstrip().startswith('<section class="box box-conclusion"') else None
        if m:
            end = m.end()
            # 結論の直後に置いた囲み（3問の確認など、広告の約束を最初の画面で果たす要素）は結論と一緒に先に出す（2026-12-17）
            nxt = re.match(r'\s*<aside class="box box-[a-z]+">.*?</aside>', body[end:], flags=re.S)
            end += nxt.end() if nxt else 0
            body = body[:end] + fig + body[end:]
        else:
            i = body.find("<h2 ")
            body = (body[:i] + fig + body[i:]) if i >= 0 else fig + body
    body = mark_compare_tables(body)
    body = stack_tables(body)
    return scope_heads(body)


def scope_heads(body: str) -> str:
    """表の見出しセルに scope="col" を付け、読み上げソフトに「この列の見出し」と伝える（2026-12-28、WCAG 1.3.1）。見た目は変わらない。"""
    return re.sub(r"<thead>.*?</thead>", lambda m: re.sub(r"<th(?=[\s>])(?![^>]*\bscope=)", '<th scope="col"', m.group(0)), body, flags=re.S)


# --- 比較表：選択肢の表にチェック欄・並べ替え・「選んだものだけ比べる」 ---------------------
_ROW_OPT = re.compile(r"^(方法|回線|別の回線|種類|仕組み|方式|キャリア|プラン|契約プラン|受験資格|試験|形|候補|サービス|窓口|こんな場面)$")
_COL_OPT = re.compile(r"^(比べること|比較軸|比べるポイント|比較項目|費用|36か月の総額（税込）|)$")


def mark_compare_tables(body: str) -> str:
    def f(m: re.Match) -> str:
        wrap_cls, table = m.group(1), m.group(2)
        heads = [_plain(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", table.split("</thead>")[0], flags=re.S)]
        rows = table.count("<tr>") - 1
        if len(heads) < 3:
            return m.group(0)
        if _ROW_OPT.match(heads[0]) and rows >= 2:
            mode = "rows"
        elif (_COL_OPT.match(heads[0]) or (heads[0] == "項目" and "内容" not in heads[1] and "公式" not in heads[1])) and len(heads) >= 3:
            mode = "cols"
        else:
            return m.group(0)
        return f'<div class="{wrap_cls} cmp-ui" data-cmp="{mode}"><table>{table}</table></div>'
    return re.sub(r'<div class="(table-wrap(?: compare)?)"><table>(.*?)</table></div>', f, body, flags=re.S)


def stack_tables(body: str) -> str:
    """スマホで右端の列が隠れないようにする（2026-12-18 運営者の指摘）。
    4列以上の表と、チェック欄が1列増える3列の表に stack を付け、狭い画面では1行を1枚のカードにして縦に並べる。
    各セルに列の見出し（data-label）を持たせる。3列までの表は CSS で画面の幅に収める。"""
    def f(m: re.Match) -> str:
        cls, attrs, table = m.group(1), m.group(2), m.group(3)
        head, sep, rest = table.partition("</thead>")
        heads = [_plain(h) for h in re.findall(r"<th\b[^>]*>(.*?)</th>", head, flags=re.S)]
        if not sep or not (len(heads) >= 4 or (len(heads) == 3 and 'data-cmp="rows"' in attrs)):
            return m.group(0)

        def row(r: re.Match) -> str:
            i = -1

            def cell(c: re.Match) -> str:
                nonlocal i
                i += 1
                label = html.escape(heads[i], quote=True) if i < len(heads) else ""
                # 1列目はカードの見出し。「1」のように短い値だけのときは、列の見出しも添える
                kind = ""
                if i == 0:
                    kind = ' class="st-h st-s"' if len(_plain(c.group(2))) <= 2 else ' class="st-h"'
                return f'<td{c.group(1)}{kind} data-label="{label}"><span class="st-v">{c.group(2)}</span></td>'
            return re.sub(r"<td([^>]*)>(.*?)</td>", cell, r.group(0), flags=re.S)
        rest = re.sub(r"<tr>.*?</tr>", row, rest, flags=re.S)
        return f'<div class="{cls} stack"{attrs}><table>{head}{sep}{rest}</table></div>'
    return re.sub(r'<div class="(table-wrap[^"]*)"([^>]*)><table>(.*?)</table></div>', f, body, flags=re.S)


COMPARE_JS = ("<script>(function(){document.querySelectorAll('.cmp-ui').forEach(function(w){"
    "var t=w.querySelector('table'),mode=w.getAttribute('data-cmp');if(!t)return;"
    "var bar=document.createElement('div');bar.className='cmp-bar';"
    "bar.innerHTML='<span class=\"cmp-hint\">\\u2611 チェックしたものだけを比べられます</span><button type=\"button\" class=\"cmp-go\" disabled>選んだものだけ比べる</button><button type=\"button\" class=\"cmp-reset\" hidden>すべて表示</button>';"
    "w.parentNode.insertBefore(bar,w);var go=bar.querySelector('.cmp-go'),rs=bar.querySelector('.cmp-reset');"
    "function boxes(){return Array.prototype.slice.call(t.querySelectorAll('input.cmp-ck'))}"
    "function upd(){var n=boxes().filter(function(b){return b.checked}).length;go.disabled=n<1;go.textContent=n?('選んだ'+n+'件だけ比べる'):'選んだものだけ比べる'}"
    "function ck(lbl){var l=document.createElement('label');l.className='cmp-l';var i=document.createElement('input');i.type='checkbox';i.className='cmp-ck';"
    "i.setAttribute('aria-label',lbl+'を比べる');i.addEventListener('change',upd);l.appendChild(i);return l}"
    "if(mode==='rows'){var hr=t.querySelector('thead tr');var th=document.createElement('th');th.scope='col';th.textContent='比較';th.className='cmp-col';hr.insertBefore(th,hr.firstChild);"
    "t.querySelectorAll('tbody tr').forEach(function(r){var td=document.createElement('td');td.className='cmp-col';td.appendChild(ck(r.cells[0].textContent.trim()));r.insertBefore(td,r.firstChild)});"
    "go.onclick=function(){t.querySelectorAll('tbody tr').forEach(function(r){r.hidden=!r.querySelector('input.cmp-ck').checked});rs.hidden=false};"
    "rs.onclick=function(){t.querySelectorAll('tbody tr').forEach(function(r){r.hidden=false});rs.hidden=true};"
    "Array.prototype.slice.call(hr.cells).forEach(function(h,ci){if(ci<2)return;var nums=Array.prototype.slice.call(t.tBodies[0].rows).map(function(r){return parseFloat((r.cells[ci]||{}).textContent.replace(/[,，]/g,'').match(/-?\\d+(\\.\\d+)?/)||NaN)});"
    "if(nums.filter(function(x){return!isNaN(x)}).length<2)return;var b=document.createElement('button');b.type='button';b.className='cmp-sort';b.textContent=h.textContent;b.title='安い順・少ない順に並べ替え';h.textContent='';h.appendChild(b);var asc=true;"
    "b.onclick=function(){var rows=Array.prototype.slice.call(t.tBodies[0].rows);rows.sort(function(x,y){var a=parseFloat((x.cells[ci].textContent.replace(/[,，]/g,'').match(/-?\\d+(\\.\\d+)?/)||[NaN])[0]),c=parseFloat((y.cells[ci].textContent.replace(/[,，]/g,'').match(/-?\\d+(\\.\\d+)?/)||[NaN])[0]);if(isNaN(a))return 1;if(isNaN(c))return -1;return asc?a-c:c-a});"
    "rows.forEach(function(r){t.tBodies[0].appendChild(r)});b.setAttribute('data-dir',asc?'asc':'desc');asc=!asc}})}"
    "else{var hr2=t.querySelector('thead tr');Array.prototype.slice.call(hr2.cells).forEach(function(h,ci){if(ci===0)return;var l=ck(h.textContent.trim());h.insertBefore(l,h.firstChild)});"
    "function show(f){Array.prototype.slice.call(t.rows).forEach(function(r){Array.prototype.slice.call(r.cells).forEach(function(c,ci){if(ci>0)c.hidden=!f(ci)})})}"
    "go.onclick=function(){var on=Array.prototype.slice.call(hr2.cells).map(function(h){var i=h.querySelector('input.cmp-ck');return i&&i.checked});show(function(ci){return on[ci]});rs.hidden=false};"
    "rs.onclick=function(){show(function(){return true});rs.hidden=true}}"
    "})})();</script>")


CSS = """
.lead-h{font-weight:800;margin:1.4em 0 .5em;padding-left:.6em;border-left:4px solid var(--navy);line-height:1.5}
mark,strong.mk{background:linear-gradient(transparent 62%,var(--marker) 62%)}
main :is(p,li,td)>strong.mk-pink{background:linear-gradient(transparent 62%,var(--marker-pink) 62%)}
:root{--marker-pink:#FFD3E2}
@media (prefers-color-scheme:dark){:root{--marker-pink:rgba(255,120,170,.3)}}
.vi-ic{width:28px;height:28px;flex:0 0 28px;color:var(--navy)}
.vi-flow{margin:28px 0;padding:16px 16px 12px;border:1.5px solid var(--line);background:var(--box)}
.vi-flow figcaption{font-weight:700;font-size:15px;margin:0 0 10px;color:var(--fg)}
.vi-flow figcaption::before{content:"";display:inline-block;width:.6em;height:.6em;margin-right:.4em;background:var(--navy);vertical-align:.05em}
.vi-flow ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px 22px;counter-reset:none}
.vi-flow li{position:relative;margin:0}
.vi-flow li:not(:last-child)::after{content:"";position:absolute;right:-16px;top:50%;width:10px;height:10px;border-top:3px solid var(--line);border-right:3px solid var(--line);transform:translateY(-50%) rotate(45deg)}
.vi-flow a{display:flex;flex-direction:column;align-items:center;gap:6px;height:100%;padding:12px 8px 10px;border-radius:10px;background:var(--stripe);color:var(--fg);text-decoration:none;text-align:center;border:1px solid var(--line)}
.vi-flow a:hover{border-color:var(--navy)}
.vi-flow .vi-n{display:inline-block;min-width:1.7em;height:1.7em;line-height:1.7em;border-radius:50%;background:var(--navy);color:#fff;font-weight:800;font-size:13px}
.vi-flow .vi-ic{width:34px;height:34px;flex-basis:34px}
.vi-flow .vi-t{font-size:13.5px;font-weight:700;line-height:1.5}
@media (max-width:560px){.vi-flow ol{grid-template-columns:1fr 1fr;gap:10px 14px}.vi-flow li:not(:last-child)::after{right:-11px;width:7px;height:7px}}
.vi-card{display:flex;gap:16px;align-items:center;margin:0 0 22px;padding:14px 16px;border-radius:12px;background:var(--stripe);border:1px solid var(--line)}
.vi-card-ic{flex:0 0 72px;display:flex;flex-direction:column;align-items:center;gap:4px;color:var(--navy)}
.vi-card-ic .vi-ic-lg{width:52px;height:52px;padding:10px;border-radius:50%;background:var(--box);border:2px solid var(--navy)}
.vi-card-ic span{font-size:12px;font-weight:800;color:var(--muted)}
.vi-card-b{flex:1;min-width:0}
.vi-card figcaption{font-size:13px;font-weight:700;color:var(--muted);margin:0 0 4px}
.vi-card ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:6px 8px}
.vi-card li{margin:0;padding:3px 10px;border-radius:999px;background:var(--box);border:1.5px solid var(--navy);font-size:14px;font-weight:700;line-height:1.5}
.vi-card li.pink{border-color:#D6336C}
/* スマホでは「この記事の流れ」を出さない：目次と同じ章名が2回並び、本文が遠くなるため（2026-12-19） */
@media (max-width:640px){.vi-flow{display:none}}
@media (prefers-color-scheme:dark){.vi-card li.pink{border-color:#ff7aa8}.vi-flow .vi-n{color:#121417}}
.cmp-bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:16px 0 -8px;font-size:13px}
.cmp-hint{color:var(--muted)}
.cmp-bar button{font:inherit;font-weight:700;padding:5px 14px;border-radius:999px;border:1.5px solid var(--navy);background:var(--box);color:var(--navy);cursor:pointer}
.cmp-bar .cmp-go:not(:disabled){background:var(--navy);color:#fff}
.cmp-bar button:disabled{opacity:.5;cursor:default}
.cmp-ui .cmp-col{width:3em;text-align:center}
.cmp-ui[data-cmp=rows] tbody td:nth-child(2){min-width:6.5em;font-weight:700}
.cmp-l{display:inline-flex;align-items:center;margin-right:6px;vertical-align:-3px}
.cmp-ck{width:20px;height:20px;accent-color:var(--navy);cursor:pointer}
.cmp-sort{font:inherit;font-weight:700;background:none;border:0;padding:0;color:inherit;cursor:pointer;text-decoration:underline dotted}
.cmp-sort::after{content:" \\2195";font-size:.9em;color:var(--muted)}
.cmp-sort[data-dir=asc]::after{content:" \\25B2"}.cmp-sort[data-dir=desc]::after{content:" \\25BC"}
@media (prefers-color-scheme:dark){.cmp-bar .cmp-go:not(:disabled){color:#121417}}
@media (max-width:640px){
main{overflow-wrap:break-word}main :not(pre)>code{overflow-wrap:anywhere}
.table-wrap table,.compare table{min-width:0}
.table-wrap th{white-space:normal}
.table-wrap:not(.stack) :is(th,td){padding:9px 8px;font-size:14px;overflow-wrap:anywhere}
.compare:not(.stack) :is(th,td):first-child{width:5.5em}
.table-wrap.stack{border:0;overflow:visible}
.stack :is(table,tbody,tbody tr){display:block}
.stack tbody tr{position:relative;margin:0 0 14px;border:1.5px solid var(--line);background:var(--box)}
.stack tbody td{display:grid;grid-template-columns:6.5em minmax(0,1fr);gap:0 10px;padding:8px 12px;border:0;border-bottom:1px dashed var(--line);background:none;overflow-wrap:anywhere}
.stack tbody td:last-child{border-bottom:0}
.stack tbody td::before{content:attr(data-label);font-size:13px;font-weight:700;color:var(--muted)}
.stack tbody tr td.st-h{display:block;width:auto;min-width:0;background:var(--th-bg);color:var(--fg);font-weight:700;border-bottom:2px solid var(--navy)}
.stack tbody td.st-h::before{content:none}
.stack tbody td.st-s::before{content:attr(data-label) "："}
.stack.cmp-ui tbody td.st-h:not(:first-child){padding-right:48px}
.stack tbody td.cmp-col{position:absolute;right:4px;top:0;z-index:1;display:block;width:auto;padding:8px;border:0;background:none}
.stack thead{display:block}
.stack thead tr{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px}
.stack thead th{display:none}
.stack thead th:has(.cmp-sort,.cmp-ck){display:block;width:auto;padding:5px 10px;border:1px solid var(--line);font-size:13px}
.stack [hidden]{display:none!important}
}
"""
