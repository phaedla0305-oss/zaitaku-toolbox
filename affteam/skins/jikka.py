"""離れた実家の手引き：便り。緑陰の一軒家を全面に見せ、縦書きの明朝で迎える。時点ごとの場面を道でつなぎ、悩みは言葉のまま並べる。"""
from __future__ import annotations

from .core import esc, title_parts, ttl

NAV = [("離れた今", "#ima"), ("帰ったとき", "#kaeru"), ("空き家になったら", "#akiya"), ("相続したら", "#souzoku"), ("手引きの一覧", "#all")]

LOGO = ('<svg viewBox="0 0 40 36" width="40" height="36" aria-hidden="true"><path d="M4 13 20 3l16 10" fill="none" stroke="#C4562A" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>'
        '<rect x="7" y="14" width="26" height="19" rx="1.5" fill="none" stroke="currentColor" stroke-width="2.6"/><path d="M8 15.5l12 9 12-9" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linejoin="round"/></svg>')

OG = {"navy": "#23483A", "orange": "#C4562A", "bg": "#F5EEDF", "muted": "#6A5D4D"}  # 共有画像（scripts/make_og_images.py）の色
CSS = """
:root{--sans:"Hiragino Kaku Gothic ProN","Hiragino Sans","Yu Gothic Medium","Yu Gothic","Noto Sans JP",Meiryo,sans-serif;--min:"Hiragino Mincho ProN","Yu Mincho Demibold","Yu Mincho",YuMincho,"BIZ UDPMincho","Noto Serif JP",serif;--wide:1080px;
--bg:#F5EEDF;--fg:#33291F;--muted:#6A5D4D;--accent:#23563F;--navy:#23483A;--on-navy:#FDF8EC;--orange:#A8421B;--line:#D9CBAE;--box:#FFFCF4;--stripe:#FBF5E7;--th-bg:#EFE6D0;--cta-bg:#FFFCF4;
--cta:#A8421B;--cta-dark:#833212;--fill-orange:#A8421B;--fill-orange-dark:#833212;--fill-red:#A3352A;--fill-green:#3C6B43;--marker:#F6DCA8;--marker-pink:#F5C9B4}
@media (prefers-color-scheme:dark){:root{--bg:#181C17;--fg:#EFE9DB;--muted:#B3AB99;--accent:#A9D2B5;--navy:#A9D2B5;--on-navy:#181C17;--orange:#E58A5D;--line:#3A4036;--box:#20251E;--stripe:#232921;--th-bg:#2A3127;--cta-bg:#232921;--cta:#B5491F;--cta-dark:#96390F;--fill-red:#F0927F;--fill-green:#9CCB9F;--marker:rgba(214,160,70,.36);--marker-pink:rgba(214,100,70,.4)}}
body{font-size:17px;line-height:2}
:is(h1,h2,h3,.ttl,.logo,.word){font-family:var(--min);font-weight:700;letter-spacing:.03em}
.site-header{background:var(--bg);color:var(--navy);border-bottom:1px solid var(--line)}
.logo{color:var(--navy);font-size:1.16rem}
.gnav a{color:var(--fg);font-size:15px}.gnav a:hover{color:var(--orange)}
.prbar .pr{padding:7px 0;font-weight:700;color:var(--muted)}
/* 風景と縦書きの題 */
.view{position:relative;background:#F9E9C8;overflow:hidden}
.view img{display:block;width:100%;height:clamp(500px,57.5vw,860px);object-fit:cover;object-position:50% 100%}
.view h1{position:absolute;z-index:1;margin:0;right:max(28px,calc(50% - 560px));top:clamp(24px,2.6vw,44px);writing-mode:vertical-rl;font-size:clamp(1.8rem,2.7vw,2.6rem);line-height:1.75;letter-spacing:.1em;color:#23483A;max-height:11.5em}
.view h1 span{display:block}
@media (max-width:760px){.view{display:flex;flex-direction:column}.view h1{position:static;writing-mode:horizontal-tb;max-height:none;margin:28px 20px 6px;font-size:clamp(1.7rem,8vw,2.2rem);line-height:1.6;letter-spacing:.06em}.view img{height:74vw;margin-top:0;object-position:34% 100%}}
.big .view h1{position:static;writing-mode:horizontal-tb;max-height:none;margin:28px 20px 6px;line-height:1.6;letter-spacing:.06em}.big .view img{margin-top:0}
.when{display:none}
@media (max-width:760px){.when{display:grid;grid-template-columns:1fr 1fr;background:#23483A;list-style:none;margin:0;padding:6px 16px}.when a{display:block;padding:12px 4px;color:#FDF8EC;font-family:var(--min);font-weight:700;font-size:1.05rem;line-height:1.5;text-underline-offset:.3em;text-decoration-color:#C98A5C}}
.greet{max-width:660px;padding-top:44px;text-align:left}.greet p{margin:0 0 1em}
/* 時点の道 */
.ask{padding-top:clamp(52px,7vw,96px)}.ask>h2{text-align:center;font-size:clamp(1.6rem,3.2vw,2.35rem);line-height:1.6;margin:0 0 1.6em}
.road{position:relative;list-style:none;margin:0;padding:0}
.road::before{content:"";position:absolute;left:50%;top:10px;bottom:60px;border-left:3px dotted var(--orange);opacity:.7}
.road>li{position:relative;display:grid;grid-template-columns:1fr 1fr;gap:0 112px;align-items:center;margin:0 0 clamp(56px,7vw,92px)}
.road>li::before{content:"";position:absolute;left:50%;top:50%;width:19px;height:19px;margin:-9px;border-radius:50%;background:var(--bg);border:4px solid var(--orange)}
.road img{display:block;width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:48% 52% 4px 4px/36% 40% 4px 4px}
.road>li:nth-child(even) .rp{order:2}
.road h3{margin:0 0 .2em;font-size:clamp(1.45rem,2.6vw,1.95rem);line-height:1.5;color:var(--navy)}
.road p{margin:0 0 .8em;color:var(--muted);font-size:16px;line-height:1.85}
.road ul{list-style:none;margin:0;padding:0}.road li li a{display:block;padding:9px 0;line-height:1.7;color:var(--fg);text-decoration-color:var(--line);text-decoration-thickness:1px}.road li li a:hover{text-decoration-color:var(--orange)}
.road .ttl{font-family:var(--sans);letter-spacing:0;font-weight:700}
@media (max-width:760px){.road::before{left:9px}.road>li{grid-template-columns:minmax(0,1fr);padding-left:38px;gap:18px}.road>li::before{left:9px;top:12px}.road>li:nth-child(even) .rp{order:0}.road img{aspect-ratio:16/10}}
/* 悩みの言葉 */
.worry{background:#23483A;color:#FDF8EC}
.worry .wrap{padding-top:clamp(52px,6vw,84px);padding-bottom:clamp(52px,6vw,84px)}
.worry h2{margin:0 0 .9em;font-size:1.25rem;font-weight:700;color:#E9D9B0}
.words{display:flex;flex-wrap:wrap;gap:8px 34px;list-style:none;margin:0;padding:0}
.word{display:block;padding:5px 0;font-size:clamp(1.3rem,2.7vw,2rem);line-height:1.55;color:#FDF8EC;text-decoration:underline;text-decoration-color:#C98A5C;text-decoration-thickness:1px;text-underline-offset:.32em}
.word:hover{text-decoration-thickness:3px;color:#FFE2B5}.worry :focus-visible{outline-color:#FFE2B5}
/* 一覧 */
.all{padding-top:clamp(52px,7vw,96px);padding-bottom:clamp(64px,8vw,112px);max-width:820px}
.all h2{font-size:clamp(1.5rem,2.8vw,2.05rem);margin:0 0 .8em;line-height:1.6}
.rows{list-style:none;margin:0;padding:0;border-top:1px solid var(--line)}.rows li{border-bottom:1px solid var(--line)}
.rows a{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 24px;padding:17px 0;color:var(--fg);text-decoration:none;align-items:baseline}
.rows .ttl{font-size:1.1rem;line-height:1.65;letter-spacing:.01em}.rows a:hover .ttl{color:var(--orange)}.rows .sub{display:block;color:var(--muted);font-size:15px;line-height:1.7}
@media (max-width:640px){.rows a{grid-template-columns:minmax(0,1fr)}}
/* 分類の一覧 */
.tp{max-width:820px;padding-top:36px;padding-bottom:96px}.tp h1{font-size:clamp(1.7rem,3.4vw,2.4rem);line-height:1.6;margin:.7em 0 .2em}.tp>img{display:block;width:100%;height:clamp(150px,24vw,250px);object-fit:cover;border-radius:4px;margin:20px 0 30px}
.sibs{display:flex;flex-wrap:wrap;gap:4px 24px;margin:30px 0 0}.sibs a{padding:8px 0}
/* 記事：一段組みの便り */
.art{max-width:720px;padding-top:32px;padding-bottom:104px}
.ahead{margin:22px 0 34px;text-align:center}
.ahead .cat{color:var(--orange)}.ahead h1{font-size:clamp(1.55rem,3.5vw,2.3rem);line-height:1.7;margin:.3em 0 .5em}
.ahead h1 .sub{display:block;font-size:.58em;font-family:var(--sans);font-weight:400;letter-spacing:0;color:var(--muted);margin-top:.5em}
.ahead .meta{margin:0}
.eyecatch{height:clamp(170px,36vw,330px);aspect-ratio:auto;margin:0 0 36px;border-radius:46% 54% 4px 4px/22% 26% 4px 4px}
.art h2{font-size:clamp(1.36rem,2.6vw,1.72rem);color:var(--navy);line-height:1.65;padding-bottom:.55em;border-bottom:1px solid var(--navy);margin-top:3.1em}
.art h3:not(.faq-q){font-size:1.18rem;color:var(--orange)}
.box{border:1px solid var(--line);border-radius:4px;padding:24px 28px 12px}
.box .box-label{font-family:var(--min);font-size:1.14rem;letter-spacing:.06em;color:var(--navy)}
.box-conclusion{background-image:linear-gradient(var(--line) 1px,transparent 1px);background-size:100% 100%;border-top:6px solid var(--navy)}
.box-warn{border-color:var(--fill-red)}.box-warn .box-label{color:var(--fill-red)}
.box-summary{border-top:6px solid var(--navy)}.box-summary>h2{border:0;padding:0;margin:0 0 .5em!important}
details.toc{border-top:1px solid var(--navy);border-bottom:1px solid var(--navy);padding:8px 4px 12px}details.toc summary{font-family:var(--min);font-size:1.1rem}
details.toc li a{padding:7px 0}
/* 同じ章名が目次のすぐ下にもう一度並ぶので、目次がある記事では出さない */
.toc-rail~.vi-flow{display:none}
.vi-flow ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 28px}.vi-flow figcaption{font-family:var(--min);font-size:1.1rem}
.vi-flow a{display:flex;gap:12px;align-items:center;padding:9px 0;color:var(--fg);text-decoration:none;font-size:15px;line-height:1.6;border-bottom:1px dotted var(--muted)}.vi-flow li{margin:0!important}
.vi-flow .vi-n{display:none}.vi-flow .vi-ic{width:26px;height:26px;flex:0 0 26px;color:var(--orange)}
.vi-card{display:flex;gap:16px;align-items:flex-start}.vi-card-ic{flex:0 0 40px;color:var(--orange);padding-top:4px}.vi-card-ic span{display:none}.vi-ic-lg{width:40px;height:40px}
.vi-card figcaption{font-size:14px;color:var(--muted)}.art .vi-card ul{list-style:none;margin:0;padding:0}.art .vi-card li{margin:0;font-weight:700;line-height:1.75}
ol.steps>li::before{background:none;color:var(--navy);border:2px solid var(--navy);line-height:calc(1.9em - 4px);font-family:var(--min)}
.table-wrap{border-radius:4px}
.cta-box{border-radius:4px}.cta{border-radius:4px}
.related{margin:48px 0 0;padding:26px 28px 14px;background:var(--box);border-radius:4px}.related p{font-family:var(--min);font-size:1.2rem;margin:0 0 6px!important}.related li a{line-height:1.7;border-top:1px dotted var(--muted);text-decoration:none;color:var(--fg)}.related li a:hover{color:var(--orange)}
.author-icon{color:var(--navy)}
.plain h1{font-size:1.9rem;line-height:1.6}
.site-footer{border-top:1px solid var(--line);text-align:center}.site-footer .wrap{padding-top:44px;padding-bottom:40px}.site-footer nav{display:flex;flex-wrap:wrap;justify-content:center;gap:0 28px}.site-footer nav a{display:inline-flex;align-items:center;min-height:44px;color:var(--fg)}
"""


def logo(name: str) -> str:
    return f"{LOGO}<span>{esc(name)}</span>"


def footer(name: str, prefix: str, disc: str) -> str:
    return (f'<footer class="site-footer"><div class="wrap"><nav aria-label="フッター"><a href="{prefix or "./"}">トップ</a><a href="{prefix}about.html">運営者情報・編集方針</a><a href="{prefix}privacy.html">プライバシーポリシー</a></nav>'
            f'<p>© {esc(name)}</p><p class="disc">{disc}</p></div></footer>')


def rows(arts: list, pre: str) -> str:
    return '<ul class="rows">' + "".join(f'<li><a href="{pre}articles/{a["slug"]}.html"><span>{ttl(a["title"])}</span><span class="meta">{a["updated"] or a["date"]} 更新</span></a></li>' for a in arts) + "</ul>"


def home(c: dict) -> str:
    by, h = c["by_slug"], c["s"]["home"]
    when = "".join(f'<li><a href="#{x["id"]}">{esc(x["title"])}</a></li>' for x in h["stages"])
    o = ('<section class="view"><h1><span>離れた実家の</span><span>これからを順番に。</span></h1><img src="images/scene.svg" alt="" width="1600" height="920" fetchpriority="high"></section>'
         f'<ul class="when">{when}</ul>'
         '<div class="wrap greet"><p>離れて暮らす親の家のこと。空き家になった実家のこと。名義や税金の手続きのこと。法務局や国税庁、自治体などの公式情報で確かめて、やることを順番に並べました。</p></div>'
         '<section class="ask wrap"><h2>実家のことで今いちばん気になるのは？</h2><ol class="road">')
    for st in h["stages"]:
        li = "".join(f'<li><a href="articles/{x}.html"><span class="ttl">{esc(title_parts(by[x]["title"])[0])}</span></a></li>' for x in st["slugs"] if x in by)
        o += (f'<li id="{st["id"]}"><div class="rp"><img src="images/{st["pic"]}.svg" alt="" width="800" height="600" loading="lazy"></div>'
              f'<div><h3>{esc(st["title"])}</h3><p>{esc(st["note"])}</p><ul>{li}</ul></div></li>')
    o += '</ol></section><section class="worry"><div class="wrap"><h2>困りごとの言葉から探す</h2><ul class="words">'
    o += "".join(f'<li><a class="word" href="articles/{w["slug"]}.html">{esc(w["text"])}</a></li>' for w in h["words"] if w["slug"] in by)
    tl = "".join(f'<a href="topics/{k}.html">{esc(lb)}</a>' for k, lb, n_ in c["topics"])
    return o + f'</ul></div></section><section class="all wrap" id="all"><h2>手引きの一覧</h2>{rows(c["recent"], "")}<nav class="sibs" aria-label="分類">{tl}</nav></section>'


def topic(c: dict, key: str, label: str, arts: list) -> str:
    sib = "".join(f'<a href="{k}.html"{" aria-current=" + chr(34) + "page" + chr(34) if k == key else ""}>{esc(lb)}</a>' for k, lb, n_ in c["topics"])
    return (f'<div class="wrap tp">{c["crumbs"]}<h1>{esc(label)}</h1><p class="meta">{len(arts)}本の手引き</p><img src="../images/topic-{key}.svg" alt="" width="1200" height="630">'
            f'{rows(arts, "../")}<nav class="sibs" aria-label="ほかの分類">{sib}</nav></div>')


def article(c: dict, a: dict, p: dict) -> str:
    t, sub = title_parts(a["title"])
    h1 = f'<h1>{esc(t)}' + (f'<span class="vh">｜</span><span class="sub">{esc(sub)}</span>' if sub else "") + "</h1>"
    return f'<div class="wrap art">{p["crumbs"]}<header class="ahead">{p["chip"]}{h1}{p["meta"]}</header>{p["pic"]}{p["lead"]}{p["toc"]}{p["body"]}{p["author"]}{p["related"]}</div>'
