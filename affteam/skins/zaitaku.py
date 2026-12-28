"""在宅ワーク道具箱：編集誌。紺の表紙いっぱいに夜の机を置き、道具から記事へ行ける。症状は大きな字の目次、回線の比較は橙の見開き。"""
from __future__ import annotations

from .core import esc, title_parts, ttl

NAV = [("症状から探す", "#symptoms"), ("回線を比べる", "#compare"), ("記事の索引", "#index"), ("運営者情報", "about.html")]
# 表紙の絵の道具 → 記事（横%, 縦%, 札, slug）。広い画面だけに出す。狭い画面では下の「症状から探す」が同じ役目をする
SPOTS = [(19.4, 85, "ホームルーター", "home-router-company-vpn-troubleshooting"), (51.2, 5, "賃貸の回線工事", "rental-fiber-landlord-check"),
         (72.5, 32, "LANケーブル", "betsushitsu-lan-cable-chintai-zaitaku"), (55, 55, "会社のVPN", "company-vpn-changed-home-not-connecting"),
         (77.2, 85, "テザリング", "tethering-company-pc-data-usage"), (92.8, 25, "海外から仕事", "year-end-overseas-remote-work-checklist")]

LOGO = ('<svg viewBox="0 0 40 34" width="40" height="34" aria-hidden="true"><path d="M13 9V6a4 4 0 0 1 4-4h6a4 4 0 0 1 4 4v3" fill="none" stroke="currentColor" stroke-width="3"/>'
        '<rect x="2" y="9" width="36" height="23" rx="3" fill="#EE7B22"/><path d="M2 18h36" stroke="#17305A" stroke-width="2.4"/><path d="M13 27a10 10 0 0 1 14 0" fill="none" stroke="#FBEFD8" stroke-width="2.6" stroke-linecap="round"/>'
        '<rect x="17" y="15" width="6" height="7" rx="1.2" fill="#FBEFD8"/></svg>')

VARS = """
:root{--sans:"Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic Medium","Yu Gothic","Noto Sans JP",Meiryo,sans-serif;--wide:1200px;
--bg:#fff;--fg:#17223A;--muted:#5A6478;--accent:#1D4B91;--navy:#17305A;--on-navy:#fff;--orange:#EE7B22;--line:#D9DEE8;--box:#fff;--stripe:#F3F5F9;--th-bg:#EDF1F7;--cta-bg:#FFF6EA;--cream:#FBEFD8;
--cta:#B84A0C;--cta-dark:#8E3707;--fill-orange:#B84A0C;--fill-orange-dark:#8E3707;--fill-red:#B3302B;--fill-green:#2B7A4B;--marker:#FFE1BC;--marker-pink:#FFD0CB}
@media (prefers-color-scheme:dark){:root{--bg:#0D1729;--fg:#EDF1F8;--muted:#A5B0C4;--accent:#9CC0F5;--navy:#A9C6F2;--on-navy:#0D1729;--line:#2B3A55;--box:#131F36;--stripe:#17243D;--th-bg:#1B2A47;--cta-bg:#1E2538;--cream:#17243D;--cta:#C4540F;--cta-dark:#A3430A;--fill-red:#F08A80;--fill-green:#74C99A;--marker:rgba(238,123,34,.34);--marker-pink:rgba(240,110,100,.34)}}
"""

CSS = VARS + """
body{font-feature-settings:"palt" 0}
:is(h1,h2,h3,.ttl,.sy-q){font-weight:800;letter-spacing:.005em}
.site-header{background:#17305A;color:#fff}
.site-header .wrap{min-height:64px}
.logo{color:#fff;font-weight:800;font-size:1.12rem}
.gnav a{color:#fff;font-size:15px;font-weight:700;border-bottom:3px solid transparent;border-top:3px solid transparent}.gnav a:hover{border-bottom-color:#EE7B22}
.site-header :focus-visible{outline-color:#FFC38A}
.prbar{background:#0C1E3C;color:#FBEFD8}.prbar .pr{padding:7px 0}
/* 表紙 */
.cover{position:relative;background:#17305A;color:#fff;overflow:hidden}
/* 文字は絵の左の壁（絵の幅の36%まで）に収める。絵は1720pxまで広がるので、位置も幅も絵を基準にする */
.cover-t{position:absolute;z-index:2;left:max(16px,calc(50% - min(50vw,860px) + min(6vw,100px)));top:clamp(26px,3.6vw,58px);width:min(31vw,540px)}
.cover h1{margin:0 0 .55em;font-size:clamp(1.8rem,2.6vw,2.8rem);line-height:1.32;letter-spacing:-.01em}
.cover h1 span{display:block}
.cover p{margin:0;font-size:1rem;line-height:1.85;color:#E4EAF5}
.cover p span{display:inline-block}
.cover-art{position:relative;max-width:1720px;margin:0 auto}
/* 1720pxより広い画面では、机と床の色を左右へ続ける */
.cover-art::before{content:"";position:absolute;left:50%;top:0;bottom:0;width:100vw;transform:translateX(-50%);background:linear-gradient(#17305A 0% 77.78%,#FFC98A 77.78% 78.29%,#F3AD66 78.29% 78.42%,#EDA056 78.42% 79.07%,#E8994F 79.07% 79.84%,#E39148 79.84% 80.62%,#DE8A41 80.62% 80.75%,#C07031 80.75% 80.88%,#8C4517 80.88% 81.65%,#102548 81.65% 100.0%)}
.cover-art img{position:relative;display:block;width:100%;height:auto}
.spot{position:absolute;transform:translate(-50%,-50%);background:#fff;color:#17305A;font-weight:800;font-size:14px;line-height:1.3;padding:8px 13px;text-decoration:none;white-space:nowrap;box-shadow:0 0 0 2px #17305A}
.spot::after{content:"";position:absolute;left:50%;top:100%;border:7px solid transparent;border-top-color:#fff;transform:translateX(-50%)}
.spot.up::after{top:auto;bottom:100%;border-top-color:transparent;border-bottom-color:#fff}
.spot:hover{background:#FFC38A}.spot:hover::after{border-top-color:#FFC38A}.spot.up:hover::after{border-top-color:transparent;border-bottom-color:#FFC38A}
@media (max-width:1079px){.spot{display:none}.cover-t{position:static;width:auto;max-width:660px;margin:0 auto;padding:30px 16px 0}.cover-art img{height:clamp(270px,50vw,440px);object-fit:cover;object-position:46% 100%}}
@media (max-width:640px){.cover-art img{height:62vw;object-position:43% 100%}}
.quick{display:none;list-style:none;margin:18px 0 0;padding:0}.quick a{display:block;padding:10px 0;color:#fff;font-weight:700;font-size:1.06rem;line-height:1.5;text-decoration:underline;text-decoration-color:#EE7B22;text-decoration-thickness:3px;text-underline-offset:.3em}
@media (max-width:1079px){.quick{display:block}}
/* 文字を130%以上に大きくしたとき（core.JS の .big）は、絵に文字を重ねない */
.big .spot{display:none}.big .cover-t{position:static;width:auto;max-width:900px;margin:0 auto;padding:30px 16px 0}.big .quick{display:block}
/* 季節の帯 */
.season{background:var(--cream);color:var(--fg)}
.season .wrap{display:grid;grid-template-columns:minmax(0,4fr) minmax(0,8fr);gap:8px 40px;padding-top:26px;padding-bottom:26px;align-items:baseline}
.season h2{margin:0;font-size:1.3rem;line-height:1.5}
.season ul{margin:0;padding:0;list-style:none;columns:2;column-gap:32px}.season li{break-inside:avoid}
.lk{display:block;padding:8px 0;color:inherit;text-decoration:underline;text-decoration-color:var(--orange);text-decoration-thickness:2px;text-underline-offset:.3em;line-height:1.65}
.lk:hover{color:var(--accent)}
/* 症状：左に読者の言葉、右に記事 */
.sec{padding-top:clamp(56px,7vw,104px)}
.sec-h{font-size:clamp(1.7rem,3.4vw,2.7rem);line-height:1.35;margin:0 0 1.1em}
.sy{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:6px 48px;padding:30px 0 32px;border-top:3px solid var(--navy)}
.sy-q{margin:0;font-size:clamp(1.3rem,2.1vw,1.72rem);line-height:1.45}
.sy p{margin:.6em 0 0;color:var(--muted);font-size:15px;line-height:1.7}
.sy ul{list-style:none;margin:0;padding:0}
.sy li a{display:block;padding:9px 0;text-decoration:none;color:var(--fg);line-height:1.6}
.sy li:first-child a{padding-top:2px}
.sy .ttl{font-weight:700}.sy .sub{display:block;font-size:14px;color:var(--muted)}
.sy li a:hover .ttl{text-decoration:underline;text-decoration-color:var(--orange);text-decoration-thickness:3px;text-underline-offset:.28em}
/* 回線の比較：橙の見開き */
.cmp{margin-top:clamp(56px,7vw,104px);background:#EE7B22;color:#0C1E3C}
.cmp .wrap{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:32px 56px;padding-top:clamp(44px,5vw,76px);padding-bottom:clamp(44px,5vw,76px)}
.cmp h2{margin:0 0 .5em;font-size:clamp(1.9rem,4vw,3.1rem);line-height:1.25}
.cmp p{margin:0 0 1.4em;line-height:1.85}
.cmp-b{display:grid;gap:12px}.cmp-b a{display:block;background:#0C1E3C;color:#fff;text-decoration:none;padding:17px 20px;font-weight:800;font-size:1.1rem;line-height:1.5}
.cmp-b small{display:block;font-weight:400;font-size:14px;color:#D5DEEE}.cmp-b a:hover{background:#17305A}
.cmp h3{margin:0 0 8px;font-size:1.05rem}
.cmp ul{list-style:none;margin:0;padding:0}.cmp li{border-top:1.5px solid #0C1E3C}.cmp li:last-child{border-bottom:1.5px solid #0C1E3C}
.cmp li a{display:block;padding:12px 0;color:#0C1E3C;font-weight:700;text-decoration:none;line-height:1.55}.cmp li a:hover{text-decoration:underline;text-decoration-thickness:2px}.cmp li .sub{display:block;font-weight:400;font-size:14px}
.cmp :focus-visible{outline-color:#0C1E3C}
/* 直した記事 */
.fresh{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,5fr);gap:32px 48px}
.fresh a{color:var(--fg);text-decoration:none;display:block}
.fresh .big img{display:block;width:100%;aspect-ratio:1200/630;object-fit:cover}
.fresh .big .ttl{display:block;font-size:clamp(1.3rem,2.3vw,1.8rem);line-height:1.5;margin:18px 0 4px}
.fresh .ttl{line-height:1.55}.fresh a:hover .ttl{text-decoration:underline;text-decoration-color:var(--orange);text-decoration-thickness:3px;text-underline-offset:.25em}
.fresh .sub{color:var(--muted);font-size:15px}
.fresh ul{list-style:none;margin:0;padding:0}.fresh li a{display:grid;grid-template-columns:132px minmax(0,1fr);gap:4px 18px;padding:0 0 22px}
.fresh li img{width:132px;aspect-ratio:1200/630;object-fit:cover;display:block}.fresh li .ttl{font-size:1rem;display:block}.fresh li .sub{display:none}
/* 索引 */
.idx{columns:3;column-gap:44px;padding-bottom:clamp(64px,8vw,112px)}
.idx section{break-inside:avoid-column;margin:0 0 34px}
.idx h3{margin:0 0 6px;font-size:1.05rem;color:var(--navy);padding-bottom:7px;border-bottom:3px solid var(--orange)}
.idx ul{list-style:none;margin:0;padding:0}.idx li a{display:block;padding:8px 0;color:var(--fg);text-decoration:none;font-size:15px;line-height:1.6}.idx li a:hover{text-decoration:underline}
@media (max-width:960px){.idx{columns:2}}
@media (max-width:760px){.season .wrap,.sy,.cmp .wrap,.fresh{grid-template-columns:minmax(0,1fr)}.season ul,.idx{columns:1}.sy{gap:14px;padding:24px 0}}
@media (max-width:420px){.fresh li a{grid-template-columns:104px minmax(0,1fr)}.fresh li img{width:104px}}
/* 記事：大見出しの見開き＋右の目次 */
.ahead{background:var(--cream)}
.ahead .wrap{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,5fr);gap:20px 48px;padding-top:26px;padding-bottom:40px;align-items:end}
.ahead .crumbs{grid-column:1/-1}
.ahead h1{margin:0;font-size:clamp(1.6rem,3.2vw,2.6rem);line-height:1.42;color:var(--navy)}
.ahead h1 .sub{display:block;margin-top:.5em;font-size:.56em;font-weight:700;color:var(--fg);line-height:1.6}
.ahead .cat{color:#9A3D06;margin:0 0 8px}
.ahead .meta{margin:16px 0 0}
.ahead img{display:block;width:100%;aspect-ratio:1200/630;object-fit:cover}
@media (prefers-color-scheme:dark){.ahead .cat{color:#FFB277}}
@media (max-width:860px){.ahead .wrap{grid-template-columns:minmax(0,1fr);padding-bottom:0}.ahead img{height:150px;width:calc(100% + 32px);max-width:none;margin:0 -16px;aspect-ratio:auto}}
.art{max-width:744px;padding-top:40px;padding-bottom:88px}
.art h2{font-size:clamp(1.36rem,2.4vw,1.72rem);color:var(--navy);padding-top:.7em;border-top:4px solid var(--navy)}
.art h3:not(.faq-q){border-left:0;color:var(--fg)}.art h3:not(.faq-q)::before{content:"";display:inline-block;width:.62em;height:.62em;margin-right:.5em;background:var(--orange)}
.box{border:0;background:var(--stripe)}
.box-conclusion{background:var(--navy);color:var(--on-navy);--tick:var(--orange);padding:26px 28px 14px}.box-conclusion .box-label{font-size:1.25rem;font-weight:800}
.box-conclusion>*:not(.quick-jump) a{color:inherit}.box-conclusion .quick-jump{background:var(--box);color:var(--fg)}.art .box-conclusion strong{background:none;text-decoration:underline;text-decoration-color:var(--orange);text-decoration-thickness:3px;text-underline-offset:.24em}
.box-warn{background:var(--box);border:2px solid var(--fill-red)}
.box-summary{background:var(--cream)}.box-summary>h2{border:0;padding:0}
.vi-flow ol{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0;padding:0;margin:0;list-style:none;border-top:2px solid var(--navy)}
.art .vi-flow li{margin:0;border-bottom:1px solid var(--line)}.vi-flow a{display:flex;flex-direction:column;gap:4px;padding:12px 12px 14px 0;color:var(--fg);text-decoration:none;font-size:14px;line-height:1.5}
.vi-n{font-weight:800;color:#9A3D06}.vi-flow .vi-ic{display:none}
@media (prefers-color-scheme:dark){.vi-n{color:#FFB277}}
.vi-card{border-left:0;background:none;padding:0}.vi-card-ic{display:none}.vi-card figcaption{font-size:14px;font-weight:700;color:var(--muted)}
.art .vi-card ul{list-style:none;padding:0;margin:4px 0 0}.art .vi-card li{margin:0;padding:5px 0 5px 1.3em;position:relative;font-weight:700}.vi-card li::before{content:"";position:absolute;left:0;top:1em;width:.7em;height:3px;background:var(--orange)}.vi-card li.pink::before{background:var(--fill-red)}
ol.steps>li::before{border-radius:0}
.table-wrap{border-width:2px 0 1px;border-color:var(--navy)}.table-wrap th{border-bottom-width:1px}
.related{margin:40px 0;border-top:4px solid var(--navy)}.related p{font-size:1.2rem;font-weight:800;margin:14px 0 4px!important}.related li{border-bottom:1px solid var(--line)}.related li a{color:var(--fg);font-weight:700;text-decoration:none}.related li a:hover{text-decoration:underline}
.author{border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
details.toc{border:2px solid var(--navy);padding:4px 18px 8px}
@media (min-width:1160px){
.art.has-rail{max-width:var(--wide);padding-right:456px}
.toc-rail{position:absolute;right:16px;top:40px;bottom:88px;width:296px}
.toc-rail details.toc{position:sticky;top:84px;max-height:calc(100vh - 110px);overflow:auto;border:0;border-top:4px solid var(--navy);padding:0}
.toc-rail details.toc li a{font-size:14px;border-bottom:1px solid var(--line)}
.has-rail .vi-flow{display:none}}
.plain h1{font-size:2rem;color:var(--navy)}
.site-footer{background:#17305A;color:#D5DEEE}.site-footer .wrap{padding-top:44px;padding-bottom:36px}.site-footer a{color:#fff}
.site-footer nav{display:flex;flex-wrap:wrap;gap:4px 28px}.site-footer nav a{display:inline-flex;min-height:44px;align-items:center}
"""


def logo(name: str) -> str:
    return f"{LOGO}<span>{esc(name)}</span>"


def footer(name: str, prefix: str, disc: str) -> str:
    return (f'<footer class="site-footer"><div class="wrap"><nav aria-label="フッター"><a href="{prefix or "./"}">トップ</a><a href="{prefix}about.html">運営者情報・編集方針</a><a href="{prefix}privacy.html">プライバシーポリシー</a></nav>'
            f'<p>© {esc(name)}</p><p class="disc">{disc}</p></div></footer>')


def after_pin(e: dict, today: str) -> dict:
    """pin_until を過ぎた入口は、after_pin の題・説明・記事に替える（書いていなければそのまま）"""
    return {**e, **e["after_pin"]} if e.get("after_pin") and str(e.get("pin_until", "")) < today else e


def home(c: dict) -> str:
    by, s = c["by_slug"], c["s"]
    eps = [{**e, "arts": [by[x] for x in e.get("slugs", []) if x in by]} for e in (after_pin(x, c["today"]) for x in s.get("entry_points", []))]
    pinned = [e for e in eps if str(e.get("pin_until", "")) >= c["today"]]
    compare = [e for e in eps if e.get("kind") == "compare"]
    rest = [e for e in eps if e not in pinned and e not in compare]
    spots = "".join(f'<a class="spot{" up" if y > 80 else ""}" style="left:{x}%;top:{y}%" href="articles/{sl}.html">{t}</a>' for x, y, t, sl in SPOTS if sl in by)
    # 絵の札が出ない狭い画面で、最初の画面から困りごとへ行ける入口
    quick = "".join(f'<li><a href="#{u}">{esc(e["title"])}</a></li>' for u, e in [(f"sy-{n}", e) for n, e in enumerate(rest[:2])] + [("compare", e) for e in compare])
    o = ('<section class="cover"><div class="cover-t"><h1><span>会社のVPNに入れない。</span><span>会議が途切れる。</span></h1>'
         '<p><span>どこで止まっているのかを、</span><span>順番に確かめます。</span><span>在宅ワークの回線・VPN・IP制限の</span><span>道具箱です。</span></p>'
         f'<ul class="quick">{quick}</ul></div>'
         f'<div class="cover-art"><img src="images/scene.svg" alt="" width="1600" height="720" fetchpriority="high">{spots}</div></section>')
    for e in pinned:
        li = "".join(f'<li><a class="lk" href="articles/{a["slug"]}.html">{esc(title_parts(a["title"])[0])}</a></li>' for a in e["arts"])
        o += f'<section class="season"><div class="wrap"><h2>{esc(e["title"])}</h2><ul>{li}</ul></div></section>'
    o += '<section class="sec wrap" id="symptoms"><h2 class="sec-h">いま、困っていることは？</h2>'
    for n, e in enumerate(rest):
        li = "".join(f'<li><a href="articles/{a["slug"]}.html">{ttl(a["title"])}</a></li>' for a in e["arts"])
        o += f'<div class="sy" id="sy-{n}"><div><h3 class="sy-q">{esc(e["title"])}</h3><p>{esc(e.get("note", ""))}</p></div><ul>{li}</ul></div>'
    o += "</section>"
    for e in compare:
        li = "".join(f'<li><a href="articles/{a["slug"]}.html">{ttl(a["title"])}</a></li>' for a in e["arts"])
        tools = "".join(f'<a href="articles/{t["slug"]}.html#tool-{t["tool"]}">{esc(t["label"])}<small>{esc(t["note"])}</small></a>' for t in e.get("tools", []) if t["slug"] in by)
        o += (f'<section class="cmp" id="compare"><div class="wrap"><div><h2>{esc(e["title"])}</h2><p>{esc(e.get("note", ""))}</p><div class="cmp-b">{tools}</div></div>'
              f'<div><h3>{esc(e.get("list_title", "記事で確かめる"))}</h3><ul>{li}</ul></div></div></section>')
    f = c["recent"][:5]
    pic = lambda a: f'<img src="images/eyecatch/{a["slug"]}.svg" alt="" width="1200" height="630" loading="lazy">'
    o += ('<section class="sec wrap"><h2 class="sec-h">最近、確かめ直した記事</h2><div class="fresh">'
          f'<a class="big" href="articles/{f[0]["slug"]}.html">{pic(f[0])}{ttl(f[0]["title"])}<div class="meta">{f[0]["updated"] or f[0]["date"]} 更新</div></a><ul>'
          + "".join(f'<li><a href="articles/{a["slug"]}.html">{pic(a)}<span>{ttl(a["title"])}<span class="meta">{a["updated"] or a["date"]} 更新</span></span></a></li>' for a in f[1:]) + "</ul></div></section>")
    o += '<section class="sec wrap" id="index"><h2 class="sec-h">記事の索引</h2><div class="idx">'
    for label, arts in c["groups"]:
        o += f'<section><h3>{esc(label)}</h3><ul>' + "".join(f'<li><a href="articles/{a["slug"]}.html">{esc(a["title"])}</a></li>' for a in arts) + "</ul></section>"
    return o + "</div></section>"


def article(c: dict, a: dict, p: dict) -> str:
    t, sub = title_parts(a["title"])
    h1 = f'<h1 id="page-title">{esc(t)}' + (f'<span class="vh">｜</span><span class="sub">{esc(sub)}</span>' if sub else "") + "</h1>"
    return (f'<div class="ahead"><div class="wrap">{p["crumbs"]}<div>{p["chip"]}{h1}{p["meta"]}</div>{p["pic"]}</div></div>'
            f'<div class="wrap art{" has-rail" if p["toc"] else ""}">{p["lead"]}{p["toc"]}{p["body"]}{p["author"]}{p["related"]}</div>')
