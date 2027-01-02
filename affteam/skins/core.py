"""4サイト共通の土台（2026-12-28 の全面刷新）。働きのある部品（表・比較・手順・広告枠・計測の画像・押せる大きさ）だけを決め、
見た目は各サイトの skin（zaitaku・jikka・shikaku・soumu）が色・書体・骨格ごと決める。ここに飾りは書かない。

変えてはいけないもの：.site-header（上に固定。広告が見えた回数の計測と文字拡大の処理が高さを読む）、main、.a8px（A8 の1×1計測画像）、
.pr・.pr-tag・.cta-pr（PR表記）、.stack・.cmp-*・.tool-*（表の並べ替えとスマホ表示）。
"""
from __future__ import annotations

import html
import re

esc = html.escape

CSS = """
*,*::before,*::after{box-sizing:border-box}
html{scroll-padding-top:76px;-webkit-text-size-adjust:100%}
@media (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;animation:none!important}}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.85 var(--sans);line-break:strict;overflow-wrap:break-word}
/* 一覧・案内の短い文は文節で折り返し、最後の行に1〜2文字だけ残さない。記事の段落と箇条書きは従来の折り返しにする。
   PC幅の表に使うと枠からはみ出し、列の細い表に使うと縦に長くなるので、表は1件ずつのカードにした形（.stack）だけにする */
main{text-wrap:pretty;word-break:auto-phrase}
.art :is(p,li,td){word-break:normal}
@media (max-width:640px){.art .stack td{word-break:auto-phrase}}
:is(h1,h2,h3,.ttl){text-wrap:balance;word-break:auto-phrase}
img,svg{max-width:100%}img{height:auto}
a{color:var(--accent);text-underline-offset:.18em;text-decoration-thickness:1px}
a:hover{text-decoration-thickness:2px}
:is(a,button,summary,input,select,textarea):focus-visible{outline:3px solid var(--focus,var(--navy));outline-offset:3px;border-radius:2px}
.wrap{max-width:var(--wide,1160px);margin:0 auto;padding:0 16px}
main{display:block}
.skip{position:absolute;left:8px;top:8px;transform:translateY(-200%);z-index:30;background:var(--navy);color:var(--on-navy);padding:8px 14px}.skip:focus{transform:none}
.site-header{position:sticky;top:0;z-index:20}
.site-header .wrap{display:flex;align-items:center;gap:8px 28px;min-height:60px}
.logo{display:inline-flex;align-items:center;gap:10px;text-decoration:none;min-height:44px;line-height:1.3}
.logo svg{flex:0 0 auto}.logo span span{display:inline-block}.nb{white-space:nowrap}
.gnav{margin-left:auto}.gnav ul{display:flex;gap:4px 22px;list-style:none;margin:0;padding:0}
.gnav a{display:inline-flex;align-items:center;min-height:44px;text-decoration:none}
.gmenu{display:none;margin-left:auto}
.gmenu summary{display:flex;align-items:center;min-height:44px;padding:0 4px;cursor:pointer;list-style:none;font-weight:700;white-space:nowrap}
.gmenu summary::-webkit-details-marker{display:none}
/* 開いた一覧は、見出しの帯のすぐ下に出す（文字を大きくして帯が高くなっても重ならない） */
.gmenu ul{position:absolute;right:max(8px,calc(50% - var(--wide,1160px)/2));top:100%;width:min(86vw,340px);margin:0;padding:8px 0;list-style:none;background:var(--box);color:var(--fg);border:1px solid var(--line);box-shadow:0 14px 34px rgba(0,0,0,.18);max-height:60vh;overflow:auto}
.gmenu li a{display:block;padding:11px 18px;color:var(--fg);text-decoration:none}.gmenu li a:hover{background:var(--stripe)}
@media (max-width:860px){.gnav{display:none}.gmenu{display:block}}
.pr{margin:0;font-size:14px;line-height:1.6;font-weight:700;text-wrap:balance;word-break:keep-all}
.meta{color:var(--muted);font-size:14px}
nav.crumbs ol{list-style:none;display:flex;flex-wrap:wrap;gap:0 .5em;padding:0;margin:0;font-size:13px;line-height:1.7;color:var(--muted)}
.crumbs li:not(:last-child)::after{content:"/";margin-left:.5em}.crumbs a{color:inherit}
.crumbs [aria-current]{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:22em}
.cat{display:inline-block;font-size:13px;font-weight:700;line-height:1.6}
/* 本文 */
.art{position:relative}
:where(.art) p{margin:0 0 1.35em}
:where(.art) h1{margin:0}
:where(.art) h2{margin:2.7em 0 .9em;line-height:1.45}
:where(.art) h3{margin:2em 0 .7em;line-height:1.55;font-size:1.14rem}
:where(.art) :is(ul,ol){padding-left:1.4em;margin:0 0 1.4em}:where(.art) li{margin:.3em 0}
.art :is(p,li,td)>strong{font-weight:700;background:linear-gradient(transparent 64%,var(--marker) 64%)}
blockquote{margin:1.4em 0;padding:4px 0 4px 1.2em;color:var(--muted)}
.eyecatch{display:block;width:100%;aspect-ratio:1200/630;object-fit:cover}
.lead-h{font-weight:700;margin:1.6em 0 .4em}
.box{margin:0 0 28px;padding:20px 22px 10px;background:var(--box)}
.box .box-label{margin:0 0 10px;font-weight:700}
.art .box ul{list-style:none;padding-left:0;margin-bottom:.8em}
.box ul>li{position:relative;padding-left:1.5em}
.box ul>li::before{content:"";position:absolute;left:.1em;top:.55em;width:.68em;height:.36em;border-left:2.5px solid var(--tick,var(--navy));border-bottom:2.5px solid var(--tick,var(--navy));transform:rotate(-45deg)}
.box-warn{--tick:var(--fill-red)}.box-warn .box-label{color:var(--fill-red)}
.box-point{--tick:var(--fill-green)}
.box-summary>h2{margin-top:0}
.art ul.checklist{list-style:none;padding:0}
ul.checklist>li{position:relative;padding:.7em 0 .7em 2.1em;margin:0;border-bottom:1px solid var(--line)}
ul.checklist>li::before{content:"";position:absolute;left:.1em;top:1em;width:1.15em;height:1.15em;border:2px solid var(--navy);border-radius:3px;background:var(--box)}
.art ol.steps{list-style:none;counter-reset:st;padding-left:0}
ol.steps>li{counter-increment:st;position:relative;padding:0 0 1em 3em;margin:0}
ol.steps>li::before{content:counter(st);position:absolute;left:0;top:.05em;width:1.9em;height:1.9em;line-height:1.9em;text-align:center;font-weight:700;background:var(--navy);color:var(--on-navy);border-radius:50%;font-variant-numeric:tabular-nums}
ol.steps>li:not(:last-child)::after{content:"";position:absolute;left:calc(.95em - 1px);top:2.2em;bottom:.1em;width:2px;background:var(--line)}
.faq h3.faq-q{position:relative;padding-left:2.1em}
.faq h3.faq-q::before{content:"Q";position:absolute;left:0;top:-.02em;width:1.55em;height:1.55em;line-height:1.55em;text-align:center;background:var(--navy);color:var(--on-navy);font-size:.95em;font-family:var(--latin,inherit)}
.faq h3.faq-q+p{padding-left:2.4em}
/* 表 */
table{border-collapse:collapse;width:100%}
.table-wrap{overflow-x:auto;margin:0 0 1.6em;border:1px solid var(--line);background:var(--box)}
.table-wrap table{min-width:520px}
.table-wrap :is(th,td){padding:11px 13px;text-align:left;vertical-align:top;font-size:15px;line-height:1.7;border-bottom:1px solid var(--line)}
.table-wrap th{background:var(--th-bg);color:var(--fg);font-size:14px;text-wrap:wrap;word-break:auto-phrase;border-bottom:2px solid var(--navy)}
.table-wrap tr:last-child td{border-bottom:0}
.compare :is(th,td):first-child{width:8em;font-weight:700}
.compare td:first-child{background:var(--th-bg)}
/* 広告：押す場所とPR表記をはっきり見せる。文言・位置・リンクは変えない */
.pr-tag,.cta-pr{display:inline-block;font-size:12px;line-height:1.5;padding:0 6px;border:1px solid var(--muted);color:var(--fg);background:var(--box);border-radius:3px}
.pr-tag{margin-right:4px}
.cta-box{position:relative;text-align:center;background:var(--cta-bg);border:1px solid var(--line);padding:38px 18px 20px;margin:24px 0}
.cta-pr{position:absolute;top:10px;right:12px}
.cta-box .cta-lead{display:block;margin:0 0 12px;font-weight:700;font-size:15px}.cta-box br{display:none}
.cta{display:inline-block;background:var(--cta);color:#fff;text-decoration:none;font-weight:700;padding:12px 20px}
.cta-box .cta{display:block;max-width:440px;margin:0 auto;padding:16px 20px;font-size:1.05rem;line-height:1.5;transition:background .15s}
.cta-box .cta:hover{background:var(--cta-dark)}.cta-box .cta::after{content:"›";margin-left:.5em}
.cta-box img.a8px{position:absolute;left:0;bottom:0}
img.a8px{display:inline;width:1px!important;height:1px!important;margin:0;border:0}
.campaign{border:2px solid var(--orange);padding:12px 16px;margin:16px 0;background:var(--cta-bg)}.art .campaign p{margin:4px 0}.campaign .small{font-size:14px;color:var(--muted)}
.quick-jump{font-size:15px;padding:10px 14px;background:var(--stripe)}
pre{background:var(--stripe);padding:14px 16px;overflow-x:auto;font-size:14px;line-height:1.7;white-space:pre;border:1px solid var(--line)}
code{font-family:ui-monospace,"Cascadia Mono",Consolas,monospace}:not(pre)>code{background:var(--stripe);padding:0 .3em}
.art p img:not(.a8px){display:block;width:min(100%,300px);margin:16px auto 6px;border:1px solid var(--line)}
.shot{text-align:center;font-size:13px;color:var(--muted)}
main input[type=number],main form.calc select{font-size:16px;min-height:36px}
/* 目次 */
details.toc{margin:0 0 30px}
details.toc summary{cursor:pointer;font-weight:700;display:flex;justify-content:space-between;align-items:center;min-height:44px;list-style:none}
details.toc summary::-webkit-details-marker{display:none}
details.toc summary::after{content:"閉じる";font-weight:400;font-size:13px;color:var(--muted)}details.toc:not([open]) summary::after{content:"開く"}
details.toc ul{list-style:none;margin:0;padding:0}
details.toc li{margin:0}details.toc li a{display:block;padding:8px 0;line-height:1.55;font-size:15px;text-decoration:none;color:var(--fg)}
details.toc li a:hover{text-decoration:underline}
details.toc a.now{font-weight:700;color:var(--navy)}
/* 記事の流れの図 */
.vi-flow{margin:0 0 30px}.vi-flow figcaption{font-weight:700;margin:0 0 10px}
.meta>span{white-space:nowrap}.vi-ic{width:28px;height:28px;flex:0 0 28px}.vi-t{line-height:1.5}
/* 記事の終わり */
.related p{font-weight:700}.related ul{list-style:none;padding:0;margin:0}.related li a{display:block;padding:12px 0}
.author{display:flex;gap:16px;align-items:flex-start;margin:48px 0 32px;padding:20px 0}
.author-icon{flex:0 0 52px}.author p{margin:0 0 4px}.author-name{font-weight:700}
.sources{margin:48px 0 0;padding-top:14px;border-top:1px solid var(--line);font-size:12px;line-height:1.7;color:var(--muted)}
.sources a{color:inherit}.art .sources :is(p,ul){margin:0 0 4px}.sources .sources-h{font-weight:700}
.bdgs{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:13px}
.bdg{display:inline-block;padding:1px 8px;font-weight:700;font-size:13px;line-height:1.6;border:1.5px solid currentColor}
.bdg-label{font-weight:700;color:var(--muted)}.bdg-note{flex-basis:100%;color:var(--muted);line-height:1.6}
.plain{max-width:760px;padding-top:36px;padding-bottom:72px}
.plain h1{margin:.4em 0 1em}
.site-footer{color:var(--muted);font-size:14px}
.site-footer .disc{font-size:11px;line-height:1.6;margin:14px 0 0;color:inherit}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
@media (max-width:640px){.author{gap:12px}.box{padding:18px 16px 8px}}
"""


def title_parts(title: str) -> tuple[str, str]:
    """「主見出し｜補足」を分ける。並びでは主見出しを大きく、補足を小さく見せる（文字はすべて残す）"""
    a, _, b = title.partition("｜")
    return a, b


def ttl(title: str, tag: str = "span") -> str:
    a, b = title_parts(title)
    return f'<{tag} class="ttl">{esc(a)}</{tag}>' + (f'<span class="sub">{esc(b)}</span>' if b else "")


def stamp(a: dict) -> str:
    """一覧に出す日付。公開したままの記事は「公開」、直した記事だけ「更新」と書く（2026-12-30。以前は初回公開も「更新」と出していた）"""
    new = not a["updated"] or a["updated"] <= a["date"]
    d = a["date"] if new else a["updated"]
    return f'<time datetime="{esc(d)}">{ja_date(d)}</time> {"公開" if new else "更新"}'


def ja_date(d: str) -> str:
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", d or "")
    return f"{m[1]}年{int(m[2])}月{int(m[3])}日" if m else esc(d or "")


def nav(items: list, prefix: str) -> str:
    """上のメニュー。広い画面は横並び、狭い画面は「メニュー」を押して開く（JSが動かなくても開く）"""
    li = "".join(f'<li><a href="{esc(prefix + u)}">{esc(t)}</a></li>' for t, u in items)
    return (f'<nav class="gnav" aria-label="メインメニュー"><ul>{li}</ul></nav>'
            f'<details class="gmenu"><summary>メニュー</summary><nav aria-label="メニュー"><ul>{li}</ul></nav></details>')


# 開いたメニューを、外を押すか Esc で閉じる。目次は、いま読んでいる章に印を付ける
JS = ("<script>(function(){var P=document.querySelector('.tz-p');function big(){document.documentElement.classList.toggle('big',!!P&&P.offsetWidth>=104)}big();if(P&&window.ResizeObserver)new ResizeObserver(big).observe(P);window.addEventListener('resize',big);var m=document.querySelector('.gmenu');if(m){document.addEventListener('click',function(e){if(m.open&&(!m.contains(e.target)||e.target.closest('.gmenu a')))m.open=false});"
      "document.addEventListener('keydown',function(e){if(e.key==='Escape'&&m.open){m.open=false;m.querySelector('summary').focus()}})}"
      "var t=document.querySelector('details.toc');if(!t||!('IntersectionObserver' in window))return;var L={};t.querySelectorAll('a').forEach(function(a){try{L[decodeURIComponent(a.hash.slice(1))]=a}catch(e){}});"
      "var o=new IntersectionObserver(function(es){es.forEach(function(e){if(!e.isIntersecting||!L[e.target.id])return;for(var k in L){L[k].classList.remove('now');L[k].removeAttribute('aria-current')}"
      "L[e.target.id].classList.add('now');L[e.target.id].setAttribute('aria-current','true')})},{rootMargin:'-80px 0px -65% 0px'});"
      "document.querySelectorAll('.art h2[id]').forEach(function(h){o.observe(h)})})();</script>")


def strip_md(s: str) -> str:
    return re.sub(r"[*`]|\[([^\]]+)\]\([^)]*\)", r"\1", s).strip()
