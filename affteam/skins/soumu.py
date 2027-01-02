"""ひとり総務のIT：手順書。左に用件の索引を常に置き、中央は検索と会社のIT地図。飾りの絵ではなく、押せる地図にする。"""
from __future__ import annotations

import json

from .core import esc, stamp, title_parts, ttl

NAV = [("用件を検索", "#search"), ("会社のIT地図", "#map"), ("用件の索引", "#index")]
SPOTS = [(16.6, 7, "ドメイン", "kaisha-domain-kigen-meigi"), (85.7, 5.4, "ホームページ", "hp-server-iten-junban"), (28.5, 24, "アカウント", "taishokusha-mail-account"), (66.6, 17.4, "ルーター", "kaisha-router-koushin"),
         (74, 57, "サーバーとSSL", "ssl-shoumeisho-kigen-tanshuku"), (12, 92, "会社のメール", "kaisha-mail-dokode-hikaku"), (62.6, 84, "Windows 10のPC", "windows10-nokori-pc-taiou"), (91, 93, "セキュリティ", "security-action-sengen")]

LOGO = ('<svg viewBox="0 0 38 38" width="34" height="34" aria-hidden="true"><path d="M19 2l15 8.5v17L19 36 4 27.5v-17z" fill="#12305A"/><path d="M19 2l15 8.500-15 8.500L4 10.500z" fill="#19B3AA"/><path d="M19 19v17l15-8.500v-17z" fill="#0B1F3D"/>'
        '<path d="M8 17l7 4M8 22l7 4M8 27l4 2.300" stroke="#fff" stroke-width="2.200" stroke-linecap="round"/></svg>')

OG = {"navy": "#12305A", "orange": "#0B8C86", "bg": "#F3F7FA", "muted": "#55657A"}  # 共有画像（scripts/make_og_images.py）の色
CSS = """
:root{--sans:"Segoe UI","Hiragino Sans","BIZ UDPGothic","Noto Sans JP","Yu Gothic Medium",Meiryo,sans-serif;--wide:1360px;
--bg:#fff;--fg:#14233A;--muted:#55657A;--accent:#0A6C68;--navy:#12305A;--on-navy:#fff;--orange:#0B8C86;--line:#D4DEE8;--box:#fff;--stripe:#F3F7FA;--th-bg:#EAF1F7;--cta-bg:#F3F7FA;
--cta:#0A6C68;--cta-dark:#074F4C;--fill-orange:#0A6C68;--fill-orange-dark:#074F4C;--fill-red:#B8322A;--fill-green:#1F7A50;--marker:#C5ECE8;--marker-pink:#FFD6D0}
@media (prefers-color-scheme:dark){:root{--bg:#0C1523;--fg:#E6EDF5;--muted:#A2B1C3;--accent:#6FD6CE;--navy:#9CC0EC;--on-navy:#0C1523;--orange:#35B8B0;--line:#2A3A50;--box:#121E30;--stripe:#142236;--th-bg:#1A2A42;--cta-bg:#142236;--cta:#0B7A75;--cta-dark:#096560;--fill-red:#FF968C;--fill-green:#74CFA0;--marker:rgba(53,184,176,.32);--marker-pink:rgba(255,120,105,.34)}}
body{line-height:1.8}
.site-header{background:#12305A;color:#fff}
.site-header .wrap{min-height:56px}
.logo{color:#fff;font-weight:700;font-size:1.06rem}.gnav a{color:#fff;font-size:14px;padding:0 4px}.gnav a:hover{text-decoration:underline}
.site-header :focus-visible{outline-color:#7FE0D8}
/* 文字を大きくしたとき：サイト名が語の途中で何行にも折れて画面をふさがないよう、横に収まらなければメニューを下の段へ送る */
@media (max-width:640px){.tz .site-header .wrap{flex-wrap:wrap;gap:0 10px}.tz .logo{flex:1 1 0;max-width:100%}.tz .logo>span{min-width:0}.tz .logo span span{word-break:keep-all;overflow-wrap:break-word;max-width:100%}.tz .gmenu summary{line-height:1.3}}
.prbar{border-bottom:1px solid var(--line)}.prbar .pr{padding:6px 0;font-size:14px;font-weight:600;color:var(--muted)}
/* 骨格：左に索引 */
.shell{display:grid;grid-template-columns:268px minmax(0,1fr);gap:0 44px}
.side{border-right:1px solid var(--line);padding:24px 18px 40px 0}
.side-in{position:sticky;top:80px;max-height:calc(100vh - 100px);overflow:auto}
.side p{margin:0 0 6px;font-weight:700;font-size:14px}
.side ul{list-style:none;margin:0 0 18px;padding:0}.side li a{display:block;padding:6px 10px;font-size:14px;line-height:1.5;color:var(--fg);text-decoration:none;border-radius:4px}
.side li a:hover{background:var(--stripe)}.side li a[aria-current]{background:var(--th-bg);font-weight:700;color:var(--navy)}
.side .g{color:var(--accent);text-decoration:none}a.g:hover{text-decoration:underline}
@media (max-width:1000px){.shell{grid-template-columns:minmax(0,1fr)}.side{display:none}}
/* 検索 */
.find{padding:44px 0 36px}
.find h1{margin:0 0 .3em;font-size:clamp(1.6rem,3vw,2.25rem);line-height:1.45;letter-spacing:.01em}
.find>p{margin:0 0 1.3em;color:var(--muted);max-width:46em}
.sbox{display:flex;max-width:720px;border:2px solid var(--navy);border-radius:6px;background:var(--box);align-items:center}
.sbox:focus-within{box-shadow:0 0 0 4px var(--marker)}
.sbox svg{flex:0 0 22px;margin-left:16px;color:var(--navy)}
.sbox input{flex:1;min-width:0;border:0;background:none;color:var(--fg);font:inherit;font-size:1.06rem;padding:15px 14px}.sbox input:focus{outline:0}.sbox input::-webkit-search-cancel-button{display:none}
.sbox button{font:inherit;font-size:14px;font-weight:700;min-height:44px;padding:0 16px;border:0;background:none;color:var(--accent);cursor:pointer}
.eg{display:flex;flex-wrap:wrap;gap:4px 8px;align-items:center;margin:14px 0 0;font-size:14px;color:var(--muted)}
.eg button{font:inherit;color:var(--accent);background:var(--stripe);border:1px solid var(--line);border-radius:4px;padding:7px 12px;cursor:pointer}.eg button:hover{border-color:var(--accent)}
.stat{margin:18px 0 0;font-size:14px;font-weight:700;min-height:1.6em}
.hits{list-style:none;margin:0;padding:0;max-width:820px}.hits>li{border-bottom:1px solid var(--line);padding:15px 0}
.hits .t{font-weight:700;font-size:1.05rem;line-height:1.6}.hits p{margin:2px 0 0;font-size:14px;line-height:1.7;color:var(--muted)}
.hits ul{list-style:none;margin:5px 0 0;padding:0}.hits ul a{display:inline-block;padding:4px 0;font-size:14px;line-height:1.6}.hits ul a::before{content:"";display:inline-block;width:12px;height:7px;margin:0 8px 4px 2px;border-left:2px solid var(--line);border-bottom:2px solid var(--line)}
.hits mark{background:var(--marker);color:inherit}
.none{max-width:720px;background:var(--stripe);border-radius:6px;padding:16px 18px;margin:10px 0 0}.none p{margin:0 0 6px;font-size:15px}
.none .none-go{display:flex;flex-wrap:wrap;gap:0 24px;margin:0}.none-go a{display:inline-flex;align-items:center;min-height:44px;font-weight:700}
.searching :is(#map,#tasks,#index){display:none}.searching .find{min-height:60vh}
/* 地図 */
.map{position:relative;background:var(--stripe);border-radius:8px;padding:26px 0 14px}
.map h2{margin:0 28px;font-size:1.25rem}.map>p{margin:2px 28px 0;font-size:14px;color:var(--muted)}
.map-in{position:relative;max-width:1000px;margin:14px auto 0}.map-in img{display:block;width:100%}
.node{position:absolute;transform:translate(-50%,-50%);background:#fff;color:#0B1F3D;border:1.5px solid #0B8C86;border-radius:4px;padding:6px 11px;font-size:14px;font-weight:700;line-height:1.4;text-decoration:none;white-space:nowrap}
.node:hover{background:#0A6C68;color:#fff}
@media (prefers-color-scheme:dark){.map-in{background:#EAF1F7;border-radius:6px}}
.big .nodes{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:12px 16px 0}.big .node{position:static;transform:none;white-space:normal;min-height:44px;display:flex;align-items:center}.big .map-in{background:none}
@media (max-width:760px){.map{padding:20px 0 16px;margin:0 -16px;border-radius:0}.map h2,.map>p{margin-left:16px;margin-right:16px}.nodes{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:12px 16px 0}.node{position:static;transform:none;white-space:normal;min-height:44px;display:flex;align-items:center}.map-in{background:none}
/* 文字を大きくしたとき：入力例が欠けず、地図の項目が画面からはみ出さない並べ方にする */
.big .nodes{grid-template-columns:minmax(0,1fr)}.big .sbox svg{display:none}.big .sbox input{padding:15px 10px}}
/* 代表の用件と索引 */
.sec{padding-top:56px}.sec h2{margin:0 0 14px;font-size:1.45rem;line-height:1.5}
.tasks{list-style:none;margin:0;padding:0;border-top:2px solid var(--navy)}
.tasks li{border-bottom:1px solid var(--line)}.tasks a{display:grid;grid-template-columns:minmax(0,4fr) minmax(0,7fr);gap:2px 28px;padding:14px 4px;text-decoration:none;color:var(--fg);align-items:baseline}
.tasks b{font-size:1.06rem;line-height:1.55;color:var(--navy)}.tasks a:hover{background:var(--stripe)}.tasks span{font-size:15px;line-height:1.65;color:var(--muted)}
@media (max-width:640px){.tasks a{grid-template-columns:minmax(0,1fr)}}
.idx{padding-bottom:88px}.idx h3{margin:26px 0 4px;font-size:1.06rem}.idx h3 a{color:var(--navy)}
table.list{font-size:15px}table.list :is(td,th){text-align:left;padding:10px 12px 10px 0;border-bottom:1px solid var(--line);vertical-align:top;line-height:1.65}table.list th{padding:0}[id]:focus:not(:focus-visible){outline:0}
table.list td:last-child,table.list th:last-child{width:12.5em;color:var(--muted);font-size:14px;white-space:nowrap}
@media (max-width:640px){table.list,table.list tbody{display:block}table.list thead{display:none}table.list tbody tr{display:block;border-bottom:1px solid var(--line);padding:8px 0}table.list td,table.list td:last-child{display:block;width:auto;padding:2px 0;border:0;font-size:inherit}table.list td:last-child{font-size:13px}}
.tp{padding-top:22px;padding-bottom:88px}.tp h1{font-size:1.8rem;margin:.6em 0 .1em}
/* 記事：左に索引、右に章 */
.art{padding-top:20px;padding-bottom:88px;max-width:800px;min-width:0}
.ahead{margin:14px 0 24px;padding-bottom:18px;border-bottom:1px solid var(--line)}.ahead h1{font-size:clamp(1.45rem,2.7vw,1.95rem);line-height:1.5;margin:.3em 0 .45em;color:var(--navy)}.ahead h1 .sub{display:block;font-size:.62em;color:var(--muted);font-weight:600;margin-top:.35em}
.ahead .cat{color:var(--accent);text-decoration:none}.ahead .meta{margin:0}
.eyecatch{height:clamp(130px,22vw,210px);aspect-ratio:auto;border-radius:6px;margin:0 0 26px;background:#EAF1F7}
.art h2{font-size:clamp(1.24rem,2.2vw,1.46rem);color:var(--navy);padding-left:0;margin-top:2.5em;padding-bottom:.4em;border-bottom:2px solid var(--line)}
.art h3:not(.faq-q){font-size:1.08rem}
.box{border:1px solid var(--line);border-radius:6px;background:var(--box)}.box .box-label{font-size:1rem;color:var(--navy)}
.box-conclusion{background:var(--th-bg);border-color:transparent;--tick:var(--orange)}.box-warn{border-color:var(--fill-red)}.box-warn .box-label{color:var(--fill-red)}.box-summary{background:var(--stripe)}.box-summary>h2{border:0;padding:0;margin:0 0 .4em}
details.toc{border:1px solid var(--line);border-radius:6px;padding:4px 16px 8px}details.toc li a{padding:6px 0;font-size:14px}
.vi-flow{border:1px solid var(--line);border-radius:6px;padding:14px 16px}.vi-flow ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:2px 20px}.art .vi-flow li{margin:0}.vi-flow a{display:flex;gap:10px;align-items:baseline;padding:6px 0;color:var(--fg);text-decoration:none;font-size:14px;line-height:1.5}.vi-flow .vi-ic{display:none}.vi-n{font-weight:700;color:var(--accent);min-width:1.2em}
ol.steps>li::before{border-radius:4px;background:var(--orange);color:#fff}@media (prefers-color-scheme:dark){ol.steps>li::before{color:#0C1523}}@media (prefers-color-scheme:light){ol.steps>li::before{background:#0A6C68}}
.faq h3.faq-q::before{border-radius:4px}.table-wrap,.cta-box,.quick-jump,pre{border-radius:6px}.cta{border-radius:5px}
.related{margin:40px 0 0;border:1px solid var(--line);border-radius:6px;padding:16px 20px 8px}.related p{margin:0 0 2px!important}.related li:not(:last-child){border-bottom:1px solid var(--line)}
.author-icon{color:var(--navy)}
@media (min-width:1240px){.art.has-rail{max-width:none;padding-right:264px}.toc-rail{position:absolute;right:0;top:20px;bottom:88px;width:226px}.toc-rail details.toc{position:sticky;top:80px;max-height:calc(100vh - 100px);overflow:auto;border:0;padding:0}.toc-rail details.toc ul{border-left:2px solid var(--line)}.toc-rail details.toc li a{font-size:13.5px;padding:6px 0 6px 14px;margin-left:-2px;border-left:2px solid transparent}.toc-rail details.toc a.now{border-left-color:var(--orange)}.has-rail .vi-flow{display:none}}
.plain h1{font-size:1.75rem}
.site-footer{background:var(--stripe);border-top:1px solid var(--line)}.site-footer .wrap{padding-top:30px;padding-bottom:30px}.site-footer nav{display:flex;flex-wrap:wrap;gap:0 24px}.site-footer nav a{display:inline-flex;align-items:center;min-height:44px;color:var(--fg)}
"""

# 用件の検索：タイトル・説明・章の見出しを、ページの中だけで探す（入力した言葉はどこにも送らない）。
# 件数は role=status で読み上げに伝える（UI-017、WCAG 4.1.3）。空白で区切るとすべてを含むもの。ひらがな・カタカナ、全角・半角、大文字・小文字は区別しない
SEARCH_JS = ("<script>(function(){var D=JSON.parse(document.getElementById('sdata').textContent),i=document.getElementById('q'),b=document.getElementById('sclear'),st=document.getElementById('sstat'),h=document.getElementById('hits'),nn=document.getElementById('snone'),R=document.documentElement,was=0,tm;"
             "function N(s){return s.normalize('NFKC').toLowerCase().replace(/[\\u3041-\\u3096]/g,function(c){return String.fromCharCode(c.charCodeAt(0)+96)})}"
             "D.forEach(function(d){d.a=N(d.t+' '+d.k);d.b=N(d.d);d.c=d.h.map(function(x){return N(x[1])})});"
             # 「ドメインの更新」「ドメイン更新」は、助詞の「の」と、カタカナ・英数字と漢字の境目で分けて探す（つながったままの言葉が用語にあれば先頭に出す）
             "function W(s){return s.normalize('NFKC').replace(/([\\u30a1-\\u30fc\\u4e00-\\u9fffA-Za-z0-9])の(?=[\\u30a1-\\u30fc\\u4e00-\\u9fffA-Za-z0-9])/g,'$1 ').replace(/([\\u30a1-\\u30fcA-Za-z0-9])(?=[\\u4e00-\\u9fff])/g,'$1 ').replace(/([\\u4e00-\\u9fff])(?=[\\u30a1-\\u30fa])/g,'$1 ').split(/\\s+/).filter(Boolean).map(N)}"
             "function el(n,t,c){var e=document.createElement(n);if(t)e.textContent=t;if(c)e.className=c;return e}"
             "function run(){var v=i.value.trim(),f=N(v).replace(/\\s/g,''),w=W(v);b.hidden=!i.value;h.textContent='';nn.hidden=true;"
             "R.classList.toggle('searching',!!w.length);if(!w.length){st.textContent=was?'検索をやめて、全'+D.length+'件の索引に戻しました':'';was=0;return}was=1;var r=[];D.forEach(function(d){var s=0,ok=w.every(function(x){var p=d.a.indexOf(x)>=0?6:0,q=d.c.filter(function(c){return c.indexOf(x)>=0}).length,z=d.b.indexOf(x)>=0?2:0;s+=p+Math.min(q,3)+z;return p||q||z});if(ok)r.push([s+(d.a.replace(/\\s/g,'').indexOf(f)>=0?20:0),d])});"
             "r.sort(function(x,y){return y[0]-x[0]});st.textContent=r.length?'「'+v+'」の手順：'+r.length+'件':'「'+v+'」に合う手順は見つかりませんでした';nn.hidden=r.length>0;"
             "r.forEach(function(x){var d=x[1],li=el('li'),a=el('a',d.t,'t');a.href=d.u;li.appendChild(a);li.appendChild(el('p',d.d));var ul=el('ul'),n=0;d.h.forEach(function(y,k){if(n<3&&w.some(function(z){return d.c[k].indexOf(z)>=0})){n++;var l=el('li'),e=el('a',y[1]);e.href=d.u+'#'+encodeURIComponent(y[0]);l.appendChild(e);ul.appendChild(l)}});if(n)li.appendChild(ul);h.appendChild(li)})}"
             "function clr(){i.value='';run();i.focus()}i.addEventListener('input',function(e){clearTimeout(tm);if(!e.isComposing)tm=setTimeout(run,160)});i.addEventListener('compositionend',run);"
             "i.addEventListener('keydown',function(e){if(e.key==='Escape'&&i.value){e.preventDefault();clr()}});b.onclick=clr;"
             # 検索中は地図・用件・索引を隠している。そこへ行くリンク（ヘッダー、0件の案内など）を押したら、検索をやめてから移動する（2026-12-30）
             "document.addEventListener('click',function(e){var l=e.target.closest&&e.target.closest('a[href]');if(!l||e.ctrlKey||e.metaKey||e.shiftKey||l.pathname!==location.pathname||l.search!==location.search)return;var g=l.hash&&document.getElementById(decodeURIComponent(l.hash.slice(1)));if(!g||!R.classList.contains('searching')||!g.closest('#map,#tasks,#index'))return;clearTimeout(tm);i.value='';run();g.setAttribute('tabindex','-1');setTimeout(function(){g.focus({preventScroll:true})},0)},true);"
             "document.getElementById('sform').addEventListener('submit',function(e){e.preventDefault();clearTimeout(tm);run()});"
             "document.querySelectorAll('.eg button').forEach(function(x){x.onclick=function(){i.value=x.textContent;run();i.focus()}});document.getElementById('finder').hidden=false})();</script>")


def logo(name: str) -> str:
    """折れるなら「ひとり｜総務のIT」で折る（shikaku と同じ形。文字は変えない）"""
    a, cut, b = name.partition("ひとり")
    return f"{LOGO}<span><span>{esc(a + cut)}</span><span>{esc(b)}</span></span>" if cut and b else f"{LOGO}<span>{esc(name)}</span>"


def footer(name: str, prefix: str, disc: str) -> str:
    return (f'<footer class="site-footer"><div class="wrap"><nav aria-label="フッター"><a href="{prefix or "./"}">トップ</a><a href="{prefix}about.html">運営者情報・編集方針</a><a href="{prefix}privacy.html">プライバシーポリシー</a></nav>'
            f'<p>© {esc(name)}</p><p class="disc">{disc}</p></div></footer>')


def side(c: dict, pre: str, now: str = "") -> str:
    """左の用件の索引（広い画面だけ。狭い画面ではトップの索引とパンくずで行き来する）"""
    o = '<nav class="side" aria-label="用件の索引"><div class="side-in">'
    names = {lb: k for k, lb, n_ in c["topics"]}
    for label, arts in c["groups"]:
        head = f'<a class="g" href="{pre}topics/{names[label]}.html">{esc(label)}</a>' if label in names else f'<span class="g">{esc(label)}</span>'
        o += f"<p>{head}</p><ul>" + "".join(f'<li><a href="{pre}articles/{a["slug"]}.html"{" aria-current=" + chr(34) + "page" + chr(34) if a["slug"] == now else ""}>{esc(c["short"].get(a["slug"], title_parts(a["title"])[0]))}</a></li>' for a in arts) + "</ul>"
    return o + "</div></nav>"


def table(arts: list, pre: str) -> str:
    return ('<table class="list"><thead><tr><th scope="col"><span class="vh">手順</span></th><th scope="col"><span class="vh">公開日・更新日</span></th></tr></thead><tbody>'
            + "".join(f'<tr><td><a href="{pre}articles/{a["slug"]}.html">{esc(a["title"])}</a></td><td>{stamp(a)}</td></tr>' for a in arts) + "</tbody></table>")


def home(c: dict) -> str:
    by, h = c["by_slug"], c["s"]["home"]
    data = json.dumps([{"t": a["title"], "d": a["desc"], "k": " ".join([a["keyword"], c["short"].get(a["slug"], ""), *h.get("words", {}).get(a["slug"], [])]), "u": f'articles/{a["slug"]}.html', "h": a["heads"]} for a in c["recent"]], ensure_ascii=False).replace("</", "<\\/")
    eg = "".join(f'<button type="button">{esc(x)}</button>' for x in h["examples"])
    o = ('<section class="find" id="search"><h1>会社のITでお困りのことは？</h1><p>専任のIT担当がいない会社向けに、メールやアカウント、ドメイン、パソコンの作業を順番で説明します。手順は各サービスの公式マニュアルで確かめています。</p>'
         '<div id="finder" hidden><form class="sbox" id="sform" role="search"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.500 15.500L21 21"/></svg>'
         '<input id="q" type="search" aria-label="用件を検索" aria-describedby="sstat" placeholder="用件や製品名" autocomplete="off" enterkeyhint="search"><button type="button" id="sclear" hidden>入力を消す</button></form>'
         f'<div class="eg"><span>検索の例</span>{eg}</div><p class="stat" id="sstat" role="status"></p><ul class="hits" id="hits"></ul>'
         '<div class="none" id="snone" hidden><p>「メール」「ドメイン」のような短い言葉か、製品名だけにすると見つかりやすくなります。</p><p class="none-go"><a href="#index">用件の索引から探す</a><a href="#map">会社のIT地図から探す</a></p></div></div>'
         f'<script type="application/json" id="sdata">{data}</script></section>')
    nodes = "".join(f'<a class="node" style="left:{x}%;top:{y}%" href="articles/{sl}.html">{t}</a>' for x, y, t, sl in SPOTS if sl in by)
    o += (f'<section class="map" id="map"><h2>会社のIT地図</h2><p>気になる場所を選ぶと、その手順を開きます。</p><div class="map-in"><img src="images/scene.svg" alt="" width="1200" height="660"><div class="nodes">{nodes}</div></div></section>')
    o += '<section class="sec" id="tasks"><h2>よくある用件</h2><ul class="tasks">' + "".join(f'<li><a href="articles/{t["slug"]}.html"><b>{esc(t["title"])}</b><span>{esc(t["note"])}</span></a></li>' for t in h["tasks"] if t["slug"] in by) + "</ul></section>"
    names = {lb: k for k, lb, n_ in c["topics"]}
    o += '<section class="sec idx" id="index"><h2>用件の索引</h2>'
    for label, arts in c["groups"]:
        o += "<h3>" + (f'<a href="topics/{names[label]}.html">{esc(label)}</a>' if label in names else esc(label)) + f"</h3>{table(arts, '')}"
    return f'<div class="wrap shell">{side(c, "")}<div>{o}</section></div></div>{SEARCH_JS}'


def topic(c: dict, key: str, label: str, arts: list) -> str:
    return f'<div class="wrap shell">{side(c, "../")}<div class="tp">{c["crumbs"]}<h1>{esc(label)}</h1><p class="meta">{len(arts)}件の手順</p>{table(arts, "../")}</div></div>'


def article(c: dict, a: dict, p: dict) -> str:
    t, sub = title_parts(a["title"])
    h1 = f'<h1>{esc(t)}' + (f'<span class="vh">｜</span><span class="sub">{esc(sub)}</span>' if sub else "") + "</h1>"
    return (f'<div class="wrap shell">{side(c, "../", a["slug"])}<div class="art{" has-rail" if p["toc"] else ""}">{p["crumbs"]}<header class="ahead">{p["chip"]}{h1}{p["meta"]}</header>{p["lead"]}{p["pic"]}{p["toc"]}{p["body"]}{p["author"]}{p["related"]}</div></div>')
