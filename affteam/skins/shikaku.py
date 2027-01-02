"""働きながら取る資格と給付金：学習手帳。左に罫線の紙と見出し札、右に真上から見た机。受講までの順番は、面談が要る人・要らない人で道を分ける。"""
from __future__ import annotations

from .core import esc, stamp, title_parts, ttl

NAV = [("講座を探す", "articles/kyufukin-taishou-kouza-sagashikata.html"), ("受講前の手続き", "#junban"), ("資格から選ぶ", "#shikaku"), ("ノートの索引", "#index")]

LOGO = ('<svg viewBox="0 0 36 38" width="34" height="36" aria-hidden="true"><rect x="7" y="2" width="27" height="34" rx="3" fill="#4A46B5"/><rect x="12" y="8" width="17" height="11" rx="1.5" fill="#fff"/><path d="M15 13.6l3.4 3.2 7-7.6" fill="none" stroke="#4A46B5" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M12 27h17" stroke="#FFE24A" stroke-width="5"/><path d="M3 8h8M3 15h8M3 22h8M3 29h8" stroke="#8E8CC4" stroke-width="2.6" stroke-linecap="round"/></svg>')

OG = {"navy": "#35318F", "orange": "#E9B800", "bg": "#EFEEFB", "muted": "#605E86"}  # 共有画像（scripts/make_og_images.py）の色
CSS = """
:root{--sans:"BIZ UDPGothic","Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP","Yu Gothic Medium",Meiryo,sans-serif;--note:"UD Digi Kyokasho NP-B","UD Digi Kyokasho NP","UD Digi Kyokasho N-B","Hiragino Maru Gothic ProN","Klee One","Noto Sans JP",sans-serif;--wide:1160px;
--bg:#fff;--fg:#24224F;--muted:#605E86;--accent:#4340B0;--navy:#4A46B5;--on-navy:#fff;--orange:#FFE24A;--line:#D5D4EE;--box:#fff;--stripe:#F5F4FD;--th-bg:#EDECFA;--cta-bg:#FFFBE3;--desk:#EFEEFB;--paper:#FFFEFA;--rule:#E1E0F4;
--cta:#C2283F;--cta-dark:#981A2F;--fill-orange:#4A46B5;--fill-orange-dark:#35318F;--fill-red:#C2283F;--fill-green:#1F7A63;--marker:#FFEE7D;--marker-pink:#FFCBD5;--shade:rgba(43,40,112,.16)}
@media (prefers-color-scheme:dark){:root{--bg:#15142B;--fg:#EEEDFB;--muted:#B1AFD6;--accent:#BDBAFF;--navy:#BDBAFF;--on-navy:#15142B;--line:#38366A;--box:#1D1B3B;--stripe:#211F43;--th-bg:#28264F;--cta-bg:#232144;--desk:#1B1A38;--paper:#211F43;--rule:#2C2A56;--fill-orange:#BDBAFF;--fill-red:#FF92A4;--fill-green:#7CD3BA;--marker:rgba(255,226,74,.36);--marker-pink:rgba(255,110,140,.36);--shade:rgba(0,0,0,.4)}}
:is(h1,h2,h3,.ttl,.logo,.tab,.box-label,summary){font-family:var(--note);font-weight:700}
.site-header{background:var(--bg);border-bottom:2px solid var(--navy)}
.logo{color:var(--fg);font-size:1.08rem}
/* 文字を大きくしたとき：サイト名が語の途中で何行にも折れて画面をふさがないよう、横に収まらなければメニューを下の段へ送る */
@media (max-width:640px){.tz .site-header .wrap{flex-wrap:wrap;gap:0 10px}.tz .logo{flex:1 1 0;max-width:100%}.tz .logo>span{min-width:0}.tz .logo span span{word-break:keep-all;overflow-wrap:break-word;max-width:100%}.tz .gmenu summary{line-height:1.3}}
.gnav a{color:var(--fg);font-size:15px;font-weight:700}.gnav a:hover{background:linear-gradient(transparent 60%,var(--marker) 60%)}
.prbar{background:var(--desk)}.prbar .pr{padding:8px 0;color:var(--muted)}
/* 見開き */
.spread{background:var(--desk);background-image:linear-gradient(var(--rule) 1.4px,transparent 1.4px),linear-gradient(90deg,var(--rule) 1.4px,transparent 1.4px);background-size:40px 40px;overflow:hidden}
.spread .wrap{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px;align-items:center;padding-top:46px;padding-bottom:56px}
.page{position:relative;background:var(--paper);border-radius:4px 14px 14px 4px;box-shadow:10px 14px 0 var(--shade);padding:46px 40px 40px 56px}
.page::before{content:"";position:absolute;left:-9px;top:26px;bottom:26px;width:30px;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='30' height='38'%3E%3Ccircle cx='23' cy='19' r='5' fill='%23C9C7E6'/%3E%3Crect x='0' y='16' width='24' height='6' rx='3' fill='%238583AE'/%3E%3Crect x='2' y='17' width='20' height='2' rx='1' fill='%23E6E5F5'/%3E%3C/svg%3E") 0 0/30px 38px repeat-y}
.page h1{margin:0 0 .7em;font-size:clamp(1.55rem,2.75vw,2.35rem);line-height:1.62;letter-spacing:.01em}
.page h1 span{display:block}.page h1 .hl{display:inline;background:linear-gradient(transparent 58%,var(--marker) 58%)}
.page p{margin:0 0 1.5em;line-height:1.95}
.tabs{list-style:none;margin:0 -62px 0 0;padding:0;display:grid;gap:11px}
.tab{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0 12px;min-height:58px;padding:9px 20px;border-radius:6px 14px 14px 6px;text-decoration:none;color:#24224F;font-size:1.12rem;line-height:1.45}
.big .spread .wrap{grid-template-columns:minmax(0,1fr)}
.tab small{font-family:var(--sans);font-weight:400;font-size:14px}
.tabs li:nth-child(1) .tab{background:#FFE24A}.tabs li:nth-child(2) .tab{background:#C9C7F7}.tabs li:nth-child(3) .tab{background:#A9DCCD}
.tab:hover{text-decoration:underline;text-decoration-thickness:2px}
.spread .art-pic{display:block;width:calc(100% + 70px);max-width:none;margin:-30px -70px -40px 0}
@media (max-width:900px){.spread .wrap{grid-template-columns:minmax(0,1fr);padding-top:20px;padding-bottom:0;gap:0}.page{padding:30px 20px 28px 54px}.page::before{left:2px}.tabs{margin-right:-30px}.spread .art-pic{width:calc(100% + 32px);margin:4px -16px 0;height:78vw;object-fit:cover;object-position:50% 42%}
/* 文字を大きくしたとき：飾りのリングの分も使い、見出しが語の途中で折れない幅を取る */
.tz .page{padding:26px 8px 28px}.tz .page::before{content:none}.tz .tabs{margin-right:-18px}}
/* 受講までの順番：2本の道 */
.sec{padding-top:clamp(56px,7vw,100px)}
.sec>h2{margin:0 0 .4em;font-size:clamp(1.5rem,3vw,2.2rem);line-height:1.55}
.sec>.lead{margin:0 0 2em;max-width:44em;color:var(--muted)}
.lanes{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,9fr);gap:0 36px}
.st{position:relative;display:block;color:var(--fg);text-decoration:none}
.st b{display:block;font-family:var(--note);font-size:1.1rem;line-height:1.55}.st small{display:block;font-size:14px;line-height:1.7;color:var(--muted)}
a.st:hover b{text-decoration:underline;text-decoration-thickness:2px}
.trunk{list-style:none;margin:0;padding:0;counter-reset:s}
.trunk>li,.lane ol>li{counter-increment:s;position:relative;padding:0 0 26px 50px}
.trunk>li::before,.lane ol>li::before{content:counter(s);position:absolute;left:0;top:0;width:34px;height:34px;line-height:34px;text-align:center;border-radius:50%;background:var(--navy);color:var(--on-navy);font-weight:700;font-family:var(--note)}
.trunk>li::after,.lane ol>li:not(:last-child)::after{content:"";position:absolute;left:15.5px;top:40px;bottom:4px;border-left:3px solid var(--line)}
.trunk>li:last-child::after{display:none}
.fork{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.lane{border-radius:14px;padding:22px 22px 4px}.lane h3{margin:0 0 .3em;font-size:1.14rem;line-height:1.5}.lane>p{margin:0 0 18px;font-size:14px;line-height:1.7}
.lane ol{list-style:none;margin:0;padding:0;counter-set:s 2}
.lane.a{background:var(--th-bg)}.lane.b{border:2px dashed var(--line)}
@media (max-width:900px){.lanes,.fork{grid-template-columns:minmax(0,1fr)}}
/* 資格 */
.certs{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 48px;border-top:2px solid var(--navy)}
.certs>li{padding:24px 0 26px;border-bottom:1px solid var(--line)}
.certs h3{margin:0 0 4px;font-size:clamp(1.25rem,2.2vw,1.6rem);line-height:1.5}
.certs .cb{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin:0 0 10px;font-size:13px;color:var(--muted)}.certs .bdgs{margin:0}.certs a{display:block;padding:6px 0;line-height:1.65}
.bdg{border-radius:4px}
@media (max-width:760px){.certs{grid-template-columns:minmax(0,1fr)}}
/* 索引 */
.rows{list-style:none;margin:18px 0 0;padding:0;background:repeating-linear-gradient(var(--rule) 0 1px,transparent 1px 100%)}
.rows li{border-bottom:1px solid var(--line)}.rows a{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 24px;padding:15px 0;color:var(--fg);text-decoration:none;align-items:baseline}
.rows .ttl{line-height:1.6;font-size:1.05rem}.rows .sub{display:block;font-size:14px;color:var(--muted)}.rows a:hover .ttl{background:linear-gradient(transparent 60%,var(--marker) 60%)}
.idx{padding-bottom:clamp(64px,8vw,110px)}
@media (max-width:640px){.rows a{grid-template-columns:minmax(0,1fr)}}
.sibs{display:flex;flex-wrap:wrap;gap:6px 10px;margin:28px 0 0}.sibs a{padding:9px 16px;background:var(--th-bg);border-radius:8px 8px 0 0;text-decoration:none;font-weight:700;color:var(--fg)}.sibs a[aria-current]{background:#FFE24A;color:#24224F}
.tp{padding-top:28px;padding-bottom:96px;max-width:900px}.tp h1{font-size:clamp(1.6rem,3.2vw,2.3rem);line-height:1.55;margin:.6em 0 .1em}
/* 記事：左に目次の余白線 */
.art{max-width:760px;padding-top:26px;padding-bottom:96px}
.ahead{margin:20px 0 26px}.ahead h1{font-size:clamp(1.5rem,3.1vw,2.2rem);line-height:1.62;margin:.35em 0 .5em}.ahead h1 .sub{display:block;font-size:.6em;color:var(--muted);margin-top:.4em}
.ahead .cat{background:var(--th-bg);padding:2px 12px;border-radius:6px 6px 0 0;color:var(--fg);text-decoration:none}
.ahead .bdgs{margin:0 0 8px}.ahead .meta{margin:0}
.eyecatch{height:clamp(150px,30vw,270px);aspect-ratio:auto;border-radius:14px;margin:0 0 30px}
.art h2{font-size:clamp(1.3rem,2.5vw,1.62rem);line-height:1.7}
.art h2{background:linear-gradient(transparent 62%,var(--marker) 62%) 0 0/100% 100% no-repeat;width:fit-content;max-width:100%;padding:0 .3em 0 0}
.art h3:not(.faq-q){color:var(--navy);padding-bottom:.3em;border-bottom:2px dotted var(--line)}
.box{background:var(--paper);border:1px solid var(--line);border-radius:14px;border-top:10px solid var(--navy);padding:18px 24px 12px}
.box-warn{border-top-color:var(--fill-red)}.box-point{border-top-color:var(--fill-green)}.box .box-label{font-size:1.12rem;color:var(--navy)}.box-warn .box-label{color:var(--fill-red)}
.box-conclusion{box-shadow:7px 9px 0 var(--shade)}
.box-summary>h2{margin:0 0 .5em}
details.toc{background:var(--stripe);border-radius:14px;padding:8px 20px 12px}
.vi-flow{padding:0}.vi-flow ol{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px}.art .vi-flow li{margin:0}.vi-flow a{display:flex;gap:8px;align-items:center;padding:7px 14px 7px 8px;border-radius:999px;background:var(--th-bg);color:var(--fg);font-size:14px;line-height:1.5;text-decoration:none}.vi-flow .vi-ic{display:none}.vi-n{width:1.75em;height:1.75em;line-height:1.75em;border-radius:50%;text-align:center;background:var(--navy);color:var(--on-navy);font-weight:700;flex:0 0 auto}
ul.checklist>li::before{border-radius:4px}ol.steps>li::before{font-family:var(--note)}.faq h3.faq-q::before{border-radius:6px}
.table-wrap,.cta-box,.quick-jump,pre{border-radius:10px}.cta{border-radius:10px}
.related{margin:44px 0 0;background:var(--th-bg);border-radius:14px;padding:22px 26px 12px}.related p{font-family:var(--note);font-size:1.15rem;margin:0 0 4px!important}.related li:not(:last-child){border-bottom:1px solid var(--line)}
.author-icon{color:var(--navy)}
@media (min-width:1160px){.art.has-rail{max-width:var(--wide);padding-left:340px;padding-right:60px}.toc-rail{position:absolute;left:16px;top:26px;bottom:96px;width:262px}.toc-rail details.toc{position:sticky;top:84px;max-height:calc(100vh - 104px);overflow:auto;background:none;padding:0 18px 0 0;border-right:3px double #F08BA0;border-radius:0}.toc-rail details.toc li a{font-size:14px;padding:7px 8px;border-radius:5px}.toc-rail details.toc a.now{background:var(--marker);color:var(--fg)}.has-rail .vi-flow{display:none}}
.plain h1{font-size:1.9rem;line-height:1.6}
.site-footer{background:var(--desk)}.site-footer .wrap{padding-top:40px;padding-bottom:36px}.site-footer nav{display:flex;flex-wrap:wrap;gap:0 26px}.site-footer nav a{display:inline-flex;min-height:44px;align-items:center;color:var(--fg)}
"""


def logo(name: str) -> str:
    # 狭い画面では「働きながら取る」と「資格と給付金」の間で折り返す
    a, cut, b = name.partition("取る")
    return f"{LOGO}<span><span>{esc(a + cut)}</span><span>{esc(b)}</span></span>"


def footer(name: str, prefix: str, disc: str) -> str:
    return (f'<footer class="site-footer"><div class="wrap"><nav aria-label="フッター"><a href="{prefix or "./"}">トップ</a><a href="{prefix}about.html">運営者情報・編集方針</a><a href="{prefix}privacy.html">プライバシーポリシー</a></nav>'
            f'<p>© {esc(name)}</p><p class="disc">{disc}</p></div></footer>')


def rows(arts: list, pre: str, badges) -> str:
    return '<ul class="rows">' + "".join(f'<li><a href="{pre}articles/{a["slug"]}.html"><span>{ttl(a["title"])}</span><span class="meta">{stamp(a)}</span></a></li>' for a in arts) + "</ul>"


def _step(s: dict, by: dict) -> str:
    inner = f'<b>{esc(s["title"])}</b><small>{esc(s.get("note", ""))}</small>'
    return f'<li><a class="st" href="articles/{s["slug"]}.html">{inner}</a></li>' if s.get("slug") in by else f'<li><span class="st">{inner}</span></li>'


def _course_badges(c: dict, a: dict) -> str:
    """給付金の区分は講座ごとの指定なので、資格そのものの区分に見えないよう「調べた講座」と添える（2026-12-30）"""
    b = c["badges"](a)
    return f'<div class="cb"><span>調べた講座の区分</span>{b}</div>' if b else ""


def home(c: dict) -> str:
    by, h = c["by_slug"], c["s"]["home"]
    tabs = "".join(f'<li><a class="tab" href="articles/{t["slug"]}.html">{esc(t["title"])}<small>{esc(t["note"])}</small></a></li>' for t in h["tabs"] if t["slug"] in by)
    o = ('<section class="spread"><div class="wrap"><div class="page"><h1><span>働きながら資格を取る。</span><span class="hl">給付金は受講前に確認。</span></h1>'
         f'<p>教育訓練給付金は、種類によって受講前の手続きが必要です。対象講座の探し方から申請、試験の日程まで、厚生労働省や試験の実施団体の情報で確かめて載せています。</p><ul class="tabs">{tabs}</ul></div>'
         '<img class="art-pic" src="images/scene.svg" alt="" width="1000" height="900" fetchpriority="high"></div></section>')
    r = h["route"]
    o += (f'<section class="sec wrap" id="junban"><h2>{esc(r["title"])}</h2><p class="lead">{esc(r["note"])}</p><div class="lanes"><ol class="trunk">{"".join(_step(x, by) for x in r["common"])}</ol><div class="fork">'
          + "".join(f'<div class="lane {k}"><h3>{esc(l["title"])}</h3><p>{esc(l["note"])}</p><ol>{"".join(_step(x, by) for x in l["steps"])}</ol></div>' for k, l in zip("ab", r["lanes"])) + "</div></div></section>")
    o += f'<section class="sec wrap" id="shikaku"><h2>資格から選ぶ</h2><p class="lead">給付金の種類は、資格ではなく講座ごとに決まります。表示した区分は記事で取り上げた講座のものです。同じ資格の別の講座には当てはまらないことがあります。申し込む前に<a href="https://www.kyufu.mhlw.go.jp/kensaku/" rel="noopener">厚生労働省の検索システム</a>で、受けたい講座の指定を確かめてください。</p><ul class="certs">'
    for q in h["certs"]:
        arts = [by[x] for x in q["slugs"] if x in by]
        if arts:
            o += f'<li><h3>{esc(q["title"])}</h3>{_course_badges(c, arts[0])}' + "".join(f'<a href="articles/{a["slug"]}.html">{esc(a["title"])}</a>' for a in arts) + "</li>"
    tl = "".join(f'<a href="topics/{k}.html">{esc(lb)}</a>' for k, lb, n_ in c["topics"])
    return o + f'</ul></section><section class="sec idx wrap" id="index"><h2>ノートの索引</h2><nav class="sibs" aria-label="分類">{tl}</nav>{rows(c["recent"], "", c["badges"])}</section>'


def topic(c: dict, key: str, label: str, arts: list) -> str:
    sib = "".join(f'<a href="{k}.html"{" aria-current=" + chr(34) + "page" + chr(34) if k == key else ""}>{esc(lb)}</a>' for k, lb, n_ in c["topics"])
    return f'<div class="wrap tp">{c["crumbs"]}<h1>{esc(label)}</h1><p class="meta">{len(arts)}本の記事</p><nav class="sibs" aria-label="分類">{sib}</nav>{rows(arts, "../", c["badges"])}</div>'


def article(c: dict, a: dict, p: dict) -> str:
    t, sub = title_parts(a["title"])
    h1 = f'<h1>{esc(t)}' + (f'<span class="vh">｜</span><span class="sub">{esc(sub)}</span>' if sub else "") + "</h1>"
    return (f'<div class="wrap art{" has-rail" if p["toc"] else ""}">{p["crumbs"]}<header class="ahead">{p["chip"]}{h1}{p["badges"]}{p["meta"]}</header>{p["lead"]}{p["pic"]}{p["toc"]}{p["body"]}{p["author"]}{p["related"]}</div>')
