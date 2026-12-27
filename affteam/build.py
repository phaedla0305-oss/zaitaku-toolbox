"""④ 実装: Markdown 記事から静的サイト（GitHub Pages 用）を生成する。

- 全ページの冒頭に PR 表記を自動挿入（ステマ規制対応）
- [[aff:案件ID|説明]] → 説明は普通の文、リンクは A8 素材の文言そのまま（A8 のクリックURLへ直接、別タブ、rel="nofollow sponsored"、クリック計測と A8 の表示回数計測画像付き）
- SEO: canonical / OGP / 構造化データ（Article・Breadcrumb）/ 目次 / 関連記事 / sitemap.xml
- テンプレートやデザインの改善は Copilot coding agent に Issue で任せる想定
"""
from __future__ import annotations

import datetime
import html
import json
import re
from urllib.parse import urlparse, quote
import shutil

import markdown
from markdown.extensions.toc import slugify_unicode  # 日本語の見出しをそのままIDにする
INDEXNOW_KEY = "de96a02fb066e9435f27d1faa52e7243"  # IndexNow の公開鍵（秘密ではない。変えるときは scripts/indexnow.py も同じ値に）

from . import design, textzoom, tools, visual
from .config import ARTICLES_DIR, ROOT, SITE_DIR, load_config, parse_front_matter, today, write_text

CSS = """
:root{--bg:#FAF6EE;--fg:#1d1d1f;--muted:#5f6670;--accent:#1F3A5F;--navy:#1F3A5F;--orange:#F28C28;--pr:#fdebd6;--line:#e6dfd2;--box:#fff;--glass:rgba(250,246,238,.72);--dot1:rgba(31,58,95,.30);--dot2:rgba(242,140,40,.28)}
@media (prefers-color-scheme:dark){:root{--bg:#121417;--fg:#f2f2f7;--muted:#a1a6ad;--accent:#8fb3e0;--navy:#8fb3e0;--pr:#3a2a12;--line:#2c3038;--box:#1b1e23;--glass:rgba(18,20,23,.72);--dot1:rgba(143,179,224,.30);--dot2:rgba(242,140,40,.30)}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.85 system-ui,"Hiragino Sans","Noto Sans JP",sans-serif}
main,footer{max-width:760px;margin:0 auto;padding:0 16px}.site-header{position:sticky;top:0;z-index:10;background:var(--glass);-webkit-backdrop-filter:blur(12px) saturate(1.4);backdrop-filter:blur(12px) saturate(1.4);border-bottom:1px solid transparent;transition:border-color .25s ease,box-shadow .25s ease}.site-header>div{max-width:760px;margin:0 auto;padding:18px 16px;transition:padding .25s ease}.site-header a{color:var(--navy);text-decoration:none;font-weight:800;font-size:1.15rem;letter-spacing:.02em;transition:font-size .25s ease}.site-header a::before{content:"";display:inline-block;width:.55em;height:.55em;margin-right:.45em;border-radius:2px;background:var(--orange);vertical-align:.08em}.site-header.is-small{border-bottom-color:var(--line);box-shadow:0 4px 18px rgba(31,58,95,.08)}.site-header.is-small>div{padding:8px 16px}.site-header.is-small a{font-size:1rem}
.pr{background:var(--pr);border-radius:8px;padding:8px 12px;font-size:1rem;font-weight:700;margin:16px 0}
h1{font-size:1.6rem;line-height:1.4;color:var(--navy)}h2{margin-top:2.2em;padding:.1em 0 .3em .6em;border-left:4px solid var(--orange);border-bottom:1px solid var(--line)}
a{color:var(--accent)}.cta{display:inline-block;background:#1F3A5F;color:#fff;padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:700;margin:8px 0;box-shadow:0 2px 0 var(--orange);transition:transform .15s ease,box-shadow .15s ease}.cta:hover{transform:translateY(-1px);box-shadow:0 4px 0 var(--orange)}
.meta{color:var(--muted);font-size:14px}ul.list{padding:0;list-style:none}ul.list li{padding:12px 0;border-bottom:1px solid var(--line)}
table{border-collapse:collapse;width:100%;display:block;overflow-x:auto}th,td{border:1px solid var(--line);padding:6px 10px;text-align:left;vertical-align:top}
.pr-tag{display:inline-block;font-size:.75em;line-height:1.4;padding:0 5px;border:1px solid var(--muted);border-radius:3px;color:var(--fg);margin-right:4px;vertical-align:1px}.campaign{border:2px solid #F28C28;border-radius:10px;padding:10px 14px;margin:16px 0;background:#FFF7EE;color:#1d1d1f}.campaign a{color:#1F3A5F}.campaign p{margin:4px 0}.campaign .small{font-size:.88em;color:#444}.quick-jump{background:var(--box);border-left:4px solid #F28C28;border-radius:6px;padding:8px 12px;font-size:.95em}.toc,.related{background:var(--box);border-radius:10px;padding:12px 18px;margin:24px 0}.toc ul{margin:0;padding-left:1.2em}.toc>p,.related>p{margin:0 0 4px;font-weight:700}
pre{background:var(--box);border-radius:8px;padding:12px;overflow-x:auto;font-size:13px;line-height:1.6;white-space:pre}code{font-family:ui-monospace,"Cascadia Mono",Consolas,monospace}img{max-width:100%;height:auto}main p img{display:block;width:min(100%,300px);margin:16px auto 6px;border:1px solid var(--line);border-radius:14px}main p img.a8px{display:inline;width:1px;height:1px;margin:0;border:0;border-radius:0}.cta-lead{display:inline-block;font-size:14px;color:var(--muted);margin-top:8px}.shot{text-align:center;font-size:13px;color:var(--muted);margin-top:0}
.hero{position:relative;margin:8px -16px;padding:28px 16px 18px;border-radius:14px;overflow:hidden;background-color:var(--box);background-image:radial-gradient(circle at center,var(--dot1) 1.4px,transparent 1.7px),radial-gradient(circle at center,var(--dot2) 2.4px,transparent 2.8px);background-size:12px 12px,36px 36px;background-position:0 0,6px 6px}.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(100deg,var(--box) 35%,transparent 85%);pointer-events:none}.hero>*{position:relative;z-index:1}.hero h1{margin:.2em 0 .3em}.card{position:relative;display:block;background:var(--box);border:1px solid var(--line);border-radius:12px;padding:14px 18px;margin:12px 0;text-decoration:none;color:var(--fg);transform:perspective(700px) rotateX(var(--rx,0deg)) rotateY(var(--ry,0deg));transition:transform .2s ease,box-shadow .2s ease;overflow:hidden}a.card strong{color:var(--navy)}.card::after{content:"";position:absolute;inset:0;pointer-events:none;opacity:0;transition:opacity .2s ease;background:radial-gradient(circle at var(--mx,50%) var(--my,50%),rgba(242,140,40,.22),rgba(143,179,224,.18) 35%,transparent 60%)}.card:hover{box-shadow:0 8px 24px rgba(31,58,95,.12)}.card:hover::after{opacity:1}ul.list.cards li{border:0;padding:0}@media (prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;animation:none!important}.card{transform:none!important}}
.next{border-left:4px solid var(--accent);padding:4px 0 4px 12px;margin:20px 0}
footer{color:var(--muted);font-size:13px;padding:40px 16px}footer .disc{font-size:11px;line-height:1.5;margin:8px 0 0;color:var(--muted)}.sources{margin:40px 0 0;padding-top:12px;border-top:1px solid var(--line);font-size:11px;line-height:1.6;color:var(--muted)}.sources .sources-h{margin:0 0 4px;font-weight:700}.sources ul{margin:0;padding-left:1.2em}.sources li{margin:0}.sources p{margin:0 0 4px}.sources a{color:var(--muted)}
.crumbs ol{list-style:none;display:flex;flex-wrap:wrap;gap:0 .4em;padding:0;margin:14px 0 6px;font-size:12px;line-height:1.6;color:var(--muted)}.crumbs li:not(:last-child)::after{content:"＞";margin-left:.4em}.crumbs a{color:var(--muted)}.crumbs [aria-current]{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:22em}a.cat{text-decoration:none}
"""



# 運営者の情報（4サイト共通）。2026-12-13 運営者決定：名前は出さない。資格は2級FP技能士。窓口はGoogleフォーム。
OPERATOR_CREDENTIAL = "2級ファイナンシャル・プランニング技能士"
OPERATOR_CAREER = "広告と金融（保険）の業界で、営業や家計・保険の見直しの相談に携わってきました。社内の業務改善やIT化、人事制度づくりの実務にも関わっています。"
OPERATOR_CONTACT_FORM = "https://docs.google.com/forms/d/e/1FAIpQLSe3Rni1_s3UWC-DYCczswmDwV4M7IfDGqT0L5YeYCpmMbaR5w/viewform"
def _ga(ga4_id: str, site_url: str = "") -> str:
    if not ga4_id:
        return "<script>window.gtag=function(){};</script>"
    # 本番のホスト以外（localhost のプレビュー、旧 github.io など）では計測しない（2026-12-10 点検で localhost の計測が混入していた）
    host = urlparse(site_url).hostname or ""
    guard = f"||location.hostname!=='{host}'" if host else ""
    # ?notrack=1 で開いた端末は以後計測しない（運営者・動作確認のアクセスを除外。?notrack=0 で解除）
    return ("<script>(function(){var q=new URLSearchParams(location.search).get('notrack');"
            "try{if(q==='1')localStorage.setItem('zt_notrack','1');if(q==='0')localStorage.removeItem('zt_notrack');"
            "window.ztNoTrack=localStorage.getItem('zt_notrack')==='1'"+guard+"}catch(e){window.ztNoTrack=false"+guard+"}})();"
            "window.dataLayer=window.dataLayer||[];window.gtag=function(){if(!window.ztNoTrack)dataLayer.push(arguments)};"
            f"if(!window.ztNoTrack){{var s=document.createElement('script');s.async=1;"
            f"s.src='https://www.googletagmanager.com/gtag/js?id={ga4_id}';document.head.appendChild(s);"
            f"gtag('js',new Date());gtag('config','{ga4_id}')}}</script>")


def _cf_beacon(token: str, site_url: str) -> str:
    """Cloudflare Web Analytics（Cookieを使わない計測。GA4との突き合わせ用）。
    公開ドメインで開いたときだけ読み込む（プレビュー・旧URL・?notrack=1 の端末は数えない）"""
    if not token:
        return ""
    host = urlparse(site_url).hostname or ""
    beacon = json.dumps({"token": token})
    return ("<script>if(location.hostname==='" + host + "'&&!window.ztNoTrack){var c=document.createElement('script');"
            "c.defer=1;c.src='https://static.cloudflareinsights.com/beacon.min.js';"
            "c.setAttribute('data-cf-beacon'," + json.dumps(beacon) + ");document.head.appendChild(c)}</script>")


# サイトの演出（縮むヘッダー、ホログラムカード）。動きを減らす設定やタッチ端末では傾きを付けない
_MOTION_JS = ("<script>(function(){var h=document.querySelector('.site-header');"
              "function f(){if(h)h.classList.toggle('is-small',window.scrollY>40)}window.addEventListener('scroll',f,{passive:true});f();"
              "var rm=window.matchMedia('(prefers-reduced-motion: reduce)').matches,fine=window.matchMedia('(hover: hover) and (pointer: fine)').matches;"
              "if(rm||!fine)return;document.querySelectorAll('.card').forEach(function(c){"
              "c.addEventListener('pointermove',function(e){var r=c.getBoundingClientRect(),x=(e.clientX-r.left)/r.width,y=(e.clientY-r.top)/r.height;"
              "c.style.setProperty('--ry',((x-.5)*6).toFixed(2)+'deg');c.style.setProperty('--rx',((.5-y)*6).toFixed(2)+'deg');"
              "c.style.setProperty('--mx',(x*100).toFixed(1)+'%');c.style.setProperty('--my',(y*100).toFixed(1)+'%')});"
              "c.addEventListener('pointerleave',function(){c.style.setProperty('--rx','0deg');c.style.setProperty('--ry','0deg')})})})();</script>")


# 例文・メモの枠（コードブロック）にコピーボタンを付ける（2026-12-12、ChatGPT（GPT-6.3 Astra）の提案⑧）。
# クリップボードが使えない環境では何もしない。コピーの回数は GA4 の template_copy で数える
_COPY_JS = ("<script>(function(){if(!navigator.clipboard)return;document.querySelectorAll('main pre>code').forEach(function(c){"
            "var p=c.parentNode,b=document.createElement('button');b.type='button';b.textContent='例文をコピー';"
            "b.style.cssText='display:block;margin:12px 0 -4px auto;font-size:.8125rem;padding:4px 10px;border:1px solid var(--line);border-radius:6px;background:var(--box);color:var(--fg);cursor:pointer';"
            "b.addEventListener('click',function(){navigator.clipboard.writeText(c.innerText).then(function(){b.textContent='コピーしました';"
            "setTimeout(function(){b.textContent='例文をコピー'},2000)});"
            "gtag('event','template_copy',{article:location.pathname.split('/').pop().replace('.html','')})});"
            "p.parentNode.insertBefore(b,p)})})();</script>")

# 広告リンクが見えた回数を数える（2026-12-18、ChatGPTとの戦略会議）。
# 数え方：リンクの面積の50%以上が、前面のタブで連続1秒見えたら、案件と位置の組ごとに1ページ1回。
# affiliate_click と同じ項目名で送り、「広告まで読まれていない」と「見えたが押されない」を分ける。リンクや見た目は変えない。
# 2026-12-19 修正：別のタブへ移ると計時を止め、戻ったら最初から数える。経過時間は、通知が届いた時刻ではなく
# 見え始めた・見えなくなった時刻（entry.time）で測り、判定の前に未処理の通知（takeRecords）を読む（通知の遅れによる誤りを防ぐ）。
# この修正の公開前後の件数は、数え方が違うため足したり比べたりしない
# 同日の追加修正：上に固定されるヘッダーの裏は「見えていない」と数える。ヘッダーの高さを見える範囲から引き（rootMargin）、
# 縮小・画面回転で高さが変わったら mk が監視を作り直す。見え始めた時刻（on）は引き継ぐので、見え続けている広告の計時は途切れない
# on=見え始めた時刻、back=タブが前面になった時刻（裏にいる間は Infinity）、fin=1秒に足りていれば送り、足りなければ残りのミリ秒を返す
_AD_VIEW_JS = ("<script>(function(){if(!('IntersectionObserver' in window))return;"
               "var as=document.querySelectorAll('main a[data-aff]');if(!as.length)return;"
               "var on=new Map(),done={},back=document.hidden?Infinity:0,tm,o,H=-1,"
               "hd=document.querySelector('.site-header');"
               "function key(a){return a.dataset.aff+'|'+a.dataset.pos}"
               "function fin(a,to){var r=1000-(to-Math.max(on.get(a),back));if(r>0)return r;on.delete(a);o.unobserve(a);"
               "if(!done[key(a)]){done[key(a)]=1;gtag('event','affiliate_view',{program_id:a.dataset.aff,"
               "article:location.pathname.split('/').pop().replace('.html',''),cta_position:a.dataset.pos})}return Infinity}"
               "function read(es){es.forEach(function(e){var a=e.target;if(done[key(a)])return;"
               "if(e.isIntersecting&&e.intersectionRatio>=.5){if(!on.has(a))on.set(a,e.time)}"
               "else if(on.has(a)){fin(a,e.time);on.delete(a)}})}"
               "function tick(){clearTimeout(tm);read(o.takeRecords());var w=Infinity,n=performance.now();"
               "on.forEach(function(_,a){w=Math.min(w,fin(a,n))});if(w<Infinity)tm=setTimeout(tick,Math.ceil(w))}"
               "function mk(){var h=hd?hd.getBoundingClientRect().height:0;if(h===H)return;H=h;if(o){read(o.takeRecords());o.disconnect()}"
               "o=new IntersectionObserver(function(es){read(es);tick()},{threshold:.5,rootMargin:-h+'px 0px 0px 0px'});"
               "as.forEach(function(a){if(!done[key(a)])o.observe(a)})}"
               "document.addEventListener('visibilitychange',function(){"
               "if(document.hidden){tick();back=Infinity;clearTimeout(tm)}else{read(o.takeRecords());back=performance.now();tick()}});"
               "mk();if(hd&&window.ResizeObserver)new ResizeObserver(mk).observe(hd)})();</script>")

def _page(cfg: dict, title: str, desc: str, body: str, prefix: str, *, path: str = "",
          og_type: str = "website", jsonld: list | None = None, noindex: bool = False,
          og_image: str = "") -> str:
    s = cfg["site"]
    base = s["url"].rstrip("/")
    url = f"{base}/{path}" if path else f"{base}/"
    head = [
        '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{html.escape(title)}</title>", f'<meta name="description" content="{html.escape(desc)}">',
        f'<link rel="canonical" href="{url}">',
        f'<meta property="og:title" content="{html.escape(title)}">', f'<meta property="og:description" content="{html.escape(desc)}">',
        f'<meta property="og:type" content="{og_type}">', f'<meta property="og:url" content="{url}">',
        f'<meta property="og:site_name" content="{html.escape(s["name"])}">', '<meta property="og:locale" content="ja_JP">',
        # 共有画像があれば大きなカード（X・LINE・noteなどで記事URLを貼ったとき。2026-12-10）
        *([f'<meta property="og:image" content="{og_image}">', '<meta property="og:image:width" content="1200">',
           '<meta property="og:image:height" content="630">', '<meta name="twitter:card" content="summary_large_image">']
          if og_image else ['<meta name="twitter:card" content="summary">']),
        f'<link rel="stylesheet" href="{prefix}style.css">',
        f'<link rel="icon" type="image/png" sizes="32x32" href="{prefix}images/icon-32.png">',
        f'<link rel="apple-touch-icon" href="{prefix}images/icon-180.png">',
        f'<link rel="alternate" type="application/atom+xml" title="{html.escape(s["name"])}" href="{base}/feed.xml">',
    ]
    if noindex:
        head.append('<meta name="robots" content="noindex">')
    else:  # 検索結果・Discover で大きな画像の表示を許可する（2026-12-13）
        head.append('<meta name="robots" content="max-image-preview:large">')
    if s.get("gsc_verification"):
        head.append(f'<meta name="google-site-verification" content="{html.escape(s["gsc_verification"])}">')
    for ld in jsonld or []:
        head.append(f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')
    head.append(_ga(s.get("ga4_id", ""), s.get("url", "")))
    head.append(_cf_beacon(s.get("cf_beacon_token", ""), s.get("url", "")))
    return f"""<!doctype html><html lang="ja"><head>{''.join(head)}</head><body>
<header class="site-header"><div><a href="{prefix or './'}">{html.escape(s['name'])}</a></div></header>
<main>{_pr_label(cfg)}{body}</main>
<footer>© {html.escape(s['name'])} ／ <a href="{prefix}about.html">運営者情報・編集方針</a> ／ <a href="{prefix}privacy.html">プライバシーポリシー</a><p class="disc">{_footer_disclosure(cfg)}</p></footer>{textzoom.JS}{_MOTION_JS}{_COPY_JS}{_AD_VIEW_JS if "data-aff=" in body else ""}</body></html>"""


def _pr_label(cfg: dict) -> str:
    """ページ冒頭のPR表記。広告（ASPの案件・Amazon）がまだ1つもないサイトでは出さない（2026-12-13、新サイトの立ち上げ）。"""
    if not _has_ads(cfg):
        return ""
    return f'<p class="pr">{html.escape(cfg["compliance"]["pr_label"])}</p>'


def _has_ads(cfg: dict) -> bool:
    """広告（ASPの案件・Amazon）を1つでも載せているか。ないサイトでは「参加しています」と書かない（2026-12-14、資格サイト）。"""
    return bool(cfg.get("programs")) or bool((cfg.get("amazon") or {}).get("tracking_id"))


NO_ADS_NOTE = "現在、当サイトに広告は掲載していません。"


def _asp_names(cfg: dict) -> list[str]:
    """参加しているASPの名前（フッター・プライバシーポリシー共通）。AmazonはトラッキングIDがあるときだけ。"""
    names = list((cfg.get("site") or {}).get("asps") or ["A8.net", "楽天アフィリエイト"])  # サイトごとに site.asps で変えられる
    if (cfg.get("amazon") or {}).get("tracking_id"):
        names.append("Amazonアソシエイト")
    return names


def _amazon_privacy(cfg: dict) -> str:
    """プライバシーポリシーの Amazon の段落（運営規約5条の表示とCookieの説明。トラッキングIDがあるときだけ）。"""
    a = cfg.get("amazon") or {}
    if not a.get("tracking_id"):
        return ""
    disc = html.escape(a.get("disclosure") or "")
    return ("<p>Amazonのリンクから商品を購入すると、Amazonがその購入を当サイトからの紹介として記録するために、"
            "Cookie等を使用することがあります。" + disc + "</p>")


# AIで生成した画像（content/images/ai/ に置く）があれば、フッターにまとめて書き添える（運営者方針 2026-12-13）。
# 画像ごとの「イメージ（AI生成）」の注記の代わり。広告・商品の近くの画像など、実物と誤解されうるものは画像の下にも書く（CLAUDE.md）
AI_IMAGE_NOTE = "当サイトの写真風・風景の画像の一部は、AIで生成したイメージです。実在の場所・人物・出来事や、商品・サービスの実物を写したものではありません。"
_uses_ai_images = False


def _footer_disclosure(cfg: dict) -> str:
    """フッター最下部の参加表示（運営者方針 2026-12-10：文字は最小限、目立ちにくい色・位置。ただし規約・法令に反しない範囲）。
    ・全ページの最下部に、11px・本文と同じ控えめな文字色（背景とのコントラスト比 4.5:1 以上を保ち、読めなくはしない）
    ・Amazonは運営規約5条の文言を省略せずに書く（トラッキングIDが入っているときだけ）。楽天（A8経由）も同じ扱いで併記
    ・広告そのものの「PR」表記（リンク直前・広告の章の注記）は景表法ステマ告示の対象なので、この方針の対象外（目立たなくしない）"""
    asps = _asp_names(cfg)
    a = cfg.get("amazon") or {}
    text = f"当サイトはアフィリエイトプログラム（{'・'.join(asps)}）に参加しています。" if _has_ads(cfg) else NO_ADS_NOTE
    if a.get("tracking_id") and a.get("disclosure"):
        text += a["disclosure"]
    if _uses_ai_images:
        text += AI_IMAGE_NOTE
    return html.escape(text)


def _resolve_programs(cfg: dict) -> dict:
    """config の programs を id→設定 にする。amazon_search を持つ案件は、AmazonのトラッキングIDがあれば
    検索結果ページへのリンクを組み立て、なければ disabled にする（参加前は記事に何も出さない）。"""
    tid = str((cfg.get("amazon") or {}).get("tracking_id") or "").strip()
    progs = {}
    for p in cfg["programs"]:
        p = dict(p)
        if p.get("amazon_search"):
            if tid:
                p["url"] = f"https://www.amazon.co.jp/s?k={quote(p['amazon_search'])}&tag={quote(tid)}"
            else:
                p["disabled"] = True
        progs[p["id"]] = p
    return progs


def _aff_links(body_md: str, slug: str, programs: dict | None = None) -> str:
    """[[aff:案件ID|説明]] を広告リンクにする。

    A8 は広告コードの改変（テキスト素材の文言変更を含む）を禁止しているため、config の link_text（素材の文言）を
    そのままリンクにし、A8 のクリックURLへ直接つなぐ。記事ごとの説明はリンクの外に普通の文として置く。
    link_text が無い案件だけ、従来どおり /go/ 中継ページ経由で説明をリンクにする。
    """
    programs = programs or {}
    for pid, p in programs.items():  # 使えない案件（Amazonの参加前など）は、前の区切り「／」ごと消す
        if p.get("disabled"):
            body_md = re.sub(r"\s*／?\s*\[\[aff:" + re.escape(pid) + r"(?:\|[^\]]+)?\]\]", "", body_md)

    total = max(len(body_md), 1)

    def repl(m: re.Match) -> str:
        pid, label = m.group(1), m.group(2)
        p = programs.get(pid, {})
        # 配置位置（本文の前1/4＝top、後ろ1/4＝end、間＝middle）。位置ごとのクリック率を比べる（knowhow-design 4章の候補1、2026-12-10）
        r = m.start() / total
        pos = "top" if r < 0.25 else ("end" if r > 0.75 else "middle")
        click = (f"data-aff=\"{pid}\" data-pos=\"{pos}\" onclick=\"gtag('event','affiliate_click',{{program_id:'{pid}',article:'{slug}',"
                 f"cta_position:'{pos}',transport_type:'beacon'}})\"")
        px = p.get("impression")  # A8 の広告コードに付く1×1の表示回数計測画像（外さないよう A8 が案内している）
        img = f'<img class="a8px" border="0" width="1" height="1" src="{html.escape(px)}" alt="">' if px else ""
        if p.get("inline"):  # 本文の手順に出てくる小物（楽天の検索ページなど）は、ボタンにせず文中の小さなリンクにする
            # 説明がリンクの文言と同じ（または文言に含まれる）なら出さない（同じ文が2回並ぶのを防ぐ。2026-12-10）
            lead = f'{html.escape(label)} ' if label and label.strip() not in p.get("link_text", "") else ""
            return (f'{lead}<span class="pr-tag">PR</span> <a class="aff-inline" href="{html.escape(p["url"])}" target="_blank" '
                    f'rel="nofollow sponsored noopener" {click}>{html.escape(p["link_text"])}</a>{img}')
        if p.get("link_text"):
            lead = f'<span class="cta-lead">{html.escape(label)}</span><br>' if label else ""
            return (f'{lead}<a class="cta" href="{html.escape(p["url"])}" target="_blank" rel="nofollow sponsored noopener" '
                    f'{click}>{html.escape(p["link_text"])}</a>{img}')
        if "a8.net" in str(p.get("url", "")):  # A8 は素材の改変も、広告URLへ転送するURLを広告の着地先にすることも認めていない（2026-12-14 A8回答）
            raise ValueError(f"A8 の案件 {pid} に link_text（素材の文言）がありません。config に素材の文言を入れてください")
        return (f'<a class="cta" href="../go/{pid}.html?from={slug}" target="_blank" rel="sponsored noopener" '
                f'{click}>{html.escape(label or "公式サイトを見る")}</a>{img}')
    return re.sub(r"\[\[aff:([a-zA-Z0-9_-]+)(?:\|([^\]]+))?\]\]", repl, body_md)


# 期限を過ぎた特典の枠を、読む人のブラウザでも消す（2026-12-24）。生成のときの判定だけだと、作り直しが遅れた時間帯や、
# 保存された古いページ（キャッシュ・「戻る」・開いたままのタブ）に期限後の金額が残るため。日付は端末の地域設定によらず日本時間で数える。
# 消すのは特典の枠だけで、広告リンク・表示回数の計測・ほかの文章には触れない。期限前は何もしない。JSが動かない端末は毎日の作り直しで消える
_CAMPAIGN_JS = ("<script>(function(){function f(){var d=new Date(Date.now()+324e5).toISOString().slice(0,10);"
                "document.querySelectorAll('.campaign[data-expires]').forEach(function(e){if(d>=e.dataset.expires)e.remove()})}"
                "f();addEventListener('pageshow',f);document.addEventListener('visibilitychange',f);setInterval(f,6e4)})();</script>")


def _campaign_boxes(body_md: str, programs: dict, today: str) -> str:
    """案件の特典（config の programs[].campaign）を、その案件の最初の広告リンクの直前に枠で出す。
    確認日を添え（公式URLは config に記録。枠からは直接リンクしない＝A8を通らない申込みで成果が付かないのを防ぐ）、expires の日から自動で出さない（古い金額が残って有利誤認にならないように。2026-12-09 試行）。"""
    for pid, p in programs.items():
        c = p.get("campaign")
        if not c or today >= str(c.get("expires", "")):
            continue
        m = re.search(r"^.*\[\[aff:" + re.escape(pid) + r"(?:\|[^\]]+)?\]\].*$", body_md, flags=re.M)
        if not m:
            continue
        y, mo, d = str(c["checked"]).split("-")
        box = (f'<div class="campaign" data-expires="{html.escape(str(c["expires"]))}"><p><strong>特典</strong>（{int(y)}年{int(mo)}月{int(d)}日時点、'
               f'公式サイトより）：{html.escape(c["headline"])}</p>'
               f'<p class="small">条件：{html.escape(c["conditions"])}。特典は予告なく終了・変更されることがあります。</p></div>\n\n')
        body_md = body_md[:m.start()] + box + body_md[m.start():]
    return body_md


def _quick_jump(body_html: str, slug: str) -> str:
    """冒頭の段落のあとに「急いでいる方へ」の移動リンクを置く（2026-12-09 運営者決定の試行）。
    移動先は広告を紹介する章（「当サイトが提携している広告」の注記の直前の見出し）。広告リンクそのものではなく、
    記事内の章へ移動するだけなので、確かめる手順（WRT-005）は本文に残る。広告の章であることはリンク文で示す。"""
    i = body_html.find("ここからはPR")
    if i < 0:
        i = body_html.find("当サイトが提携している広告")
    if i < 0:
        return body_html
    heads = list(re.finditer(r'<h2 id="([^"]+)">(.*?)</h2>', body_html[:i], flags=re.S))
    if not heads:
        return body_html
    hid, htext = heads[-1].group(1), re.sub(r"<[^>]+>", "", heads[-1].group(2)).strip()
    p_end = body_html.find("</p>")
    if p_end < 0 or p_end > heads[-1].start():
        return body_html
    click = f"onclick=\"gtag('event','quick_jump',{{article:'{slug}'}})\""
    box = (f'<p class="quick-jump">急いでいる方へ：<a href="#{hid}" {click}>「{html.escape(htext)}」へ移動</a>'
           f'（PR）</p>')
    return body_html[:p_end + 4] + box + body_html[p_end + 4:]


# 帰省テレワークの「テザリングで何日もつか」計算機（2026-12-12、ChatGPT（GPT-6.3 Astra）の提案③）。
# 係数は記事本文の表と同じ（公式の帯域 × 0.45 で出した1時間あたりGB）。入力は送信せず、ブラウザの中だけで計算する
_TETHER_CALC_JS = ("<script>(function(){document.querySelectorAll('[data-calc=\"tether\"]').forEach(function(f){"
                   "var out=f.querySelector('[data-out]'),sent=false;function v(n){var x=parseFloat(f.querySelector('[name='+n+']').value);return isNaN(x)||x<0?0:x}"
                   "function run(e){var rt=f.querySelector('[data-rate]');if(rt){var rs=f.querySelector('[name=rate]');rt.textContent='選択中：'+rs.options[rs.selectedIndex].text+'（1時間の目安 約'+rs.value+'GB）'};var day=v('hours')*v('rate')+v('other'),left=v('remain')-v('reserve'),days=v('days');"
                   "if(left<=0){out.textContent='残りデータ容量が予備より多くなるように入れてください。';return}"
                   "if(day<=0){out.textContent='1日のWeb会議の時間か、会議以外の通信量を入れてください。';return}"
                   "var can=Math.floor(left/day*10)/10,ok=can>=days;"
                   "out.innerHTML='1日の通信量：約<strong>'+day.toFixed(1)+'GB</strong>／もつ日数：約<strong>'+can.toFixed(1)+'日</strong><br>'+"
                   "(ok?'在宅勤務'+days+'日なら、計算上はテザリングで収まります（余裕 約'+(can-days).toFixed(1)+'日分）。出発前に接続テストを。'"
                   ":'在宅勤務'+days+'日には足りない計算です。会議の画質を下げる、追加データ、ホームルーターなどをこの後の章で比べます。');"
                   "if(e&&!sent){sent=true;gtag('event','calc_use',{article:'jikka-no-internet-telework-tethering'})}}"
                   "f.addEventListener('input',run);f.addEventListener('change',run);run()})})();</script>")

def _badges(a: dict, s: dict, full: bool = True) -> str:
    """記事の札（site.design.badges。例：資格サイトの「給付金の種類」。ユーキャンの講座一覧の型、2026-12-13）。
    front matter の値は「、」か「,」区切り。full=False は一覧カード用（注記なし）。"""
    b = (s.get("design") or {}).get("badges")
    val = str(a.get(b["field"], "")) if b else ""
    names = [x.strip() for x in re.split(r"[,、]", val) if x.strip()]
    if not names:
        return ""
    chips = "".join(f'<span class="bdg">{html.escape(n)}</span>' for n in names)
    if not full:
        return f'<span class="bdgs">{chips}</span>'
    note = ""
    if b.get("note"):
        link = f'<a href="{html.escape(b["note_url"])}" rel="noopener">{html.escape(b.get("note_link", "公式の検索"))}</a>' if b.get("note_url") else ""
        note = f'<span class="bdg-note">{html.escape(b["note"])}{link}</span>'
    return f'<p class="bdgs"><span class="bdg-label">{html.escape(b.get("label", ""))}</span>{chips}{note}</p>'


def _related(me: dict, all_articles: list[dict], n: int = 3, curated: dict | None = None) -> str:
    by_slug = {a["slug"]: a for a in all_articles}
    chosen = [by_slug[s] for s in (curated or {}).get(me["slug"], []) if s in by_slug and s != me["slug"]]
    if chosen:  # 手で選んだ「次に読むなら」を優先（読者の次の疑問に合う記事だけ）
        items = "".join(f'<li><a href="{a["slug"]}.html">{html.escape(a["title"])}</a></li>' for a in chosen)
        return f'<nav class="related"><p>次に読むなら</p><ul>{items}</ul></nav>'
    picks = [by_slug[s] for s in _related_plan(all_articles, n, curated).get(me["slug"], [])]
    if not picks:
        return ""
    items = "".join(f'<li><a href="{a["slug"]}.html">{html.escape(a["title"])}</a></li>' for a in picks)
    return f'<nav class="related"><p>あわせて読みたい</p><ul>{items}</ul></nav>'


_related_cache: dict = {}


def _related_plan(all_articles: list[dict], n: int, curated: dict | None) -> dict[str, list[str]]:
    """「あわせて読みたい」をサイト全体でまとめて決める（2026-12-13）。
    以前は「同じ案件→新しい順」で、同じ数本に被リンクが集中し、関連記事から1本もリンクされない記事があった。
    ・同じ分類（design.category）の記事を優先し、その中で被リンクの少ない記事から埋める（次に同じ案件、新しい順）
    ・手で選んだ related（config）はそのまま使い、その被リンクも数に入れる
    ・最後に、被リンク0の記事があれば、被リンク2本以上の記事と入れ替えて全記事が1本以上リンクされるようにする"""
    key = (tuple(a["slug"] for a in all_articles), n, json.dumps(curated or {}, sort_keys=True))
    if _related_cache.get("key") == key:
        return _related_cache["plan"]
    by_slug = {a["slug"]: a for a in all_articles}
    cat = {a["slug"]: design.category(a)[0] for a in all_articles}
    indeg = {a["slug"]: 0 for a in all_articles}
    fixed = set()
    for src, dsts in (curated or {}).items():
        if src not in by_slug:
            continue
        ok = [d for d in dsts if d in by_slug and d != src]
        if ok:
            fixed.add(src)
            for d in ok:
                indeg[d] += 1
    plan: dict[str, list[str]] = {}
    order = sorted((a for a in all_articles if a["slug"] not in fixed), key=lambda a: (a["date"], a["slug"]))
    for me in order:
        others = [a for a in all_articles if a["slug"] != me["slug"]]
        others.sort(key=lambda a: (a["date"], a["slug"]), reverse=True)  # 新しい順（安定ソートの土台）
        others.sort(key=lambda a: (cat[a["slug"]] != cat[me["slug"]], indeg[a["slug"]], a["program_id"] != me["program_id"]))
        plan[me["slug"]] = [a["slug"] for a in others[:n]]
        for s in plan[me["slug"]]:
            indeg[s] += 1
    for orphan in [s for s in indeg if indeg[s] == 0]:  # 被リンク0の記事を、余っている枠と入れ替えて埋める
        best = None
        for src, picks in plan.items():
            if src == orphan:
                continue
            for i, s in enumerate(picks):
                if indeg[s] >= 2:
                    score = (cat[src] != cat[orphan], -indeg[s])
                    if best is None or score < best[0]:
                        best = (score, src, i)
        if best:
            _, src, i = best
            indeg[plan[src][i]] -= 1
            plan[src][i] = orphan
            indeg[orphan] += 1
    _related_cache.update(key=key, plan=plan)
    return plan


def _sites_overview() -> list[dict]:
    """作業場ページの「4サイトの状況」：在宅ワーク道具箱と properties/<id>/ の各サイト（2026-12-13）。"""
    import yaml
    roots = [ROOT] + sorted(p.parent for p in (ROOT / "properties").glob("*/config.yaml"))
    out = []
    for r in roots:
        try:
            c = yaml.safe_load((r / "config.yaml").read_text(encoding="utf-8")) or {}
        except Exception:
            continue
        s = c.get("site", {})
        dates = []
        arts = sorted((r / "content" / "articles").glob("*.md"))
        for f in arts:
            m, _ = parse_front_matter(f.read_text(encoding="utf-8"))
            d = str(m.get("updated") or m.get("date") or "")
            if d:
                dates.append(d)
        out.append({"name": s.get("name", r.name), "url": s.get("url", ""), "published": bool(s.get("published", True)),
                    "articles": len(arts), "updated": max(dates) if dates else "",
                    "programs": len([p for p in c.get("programs", []) or [] if not p.get("disabled")]),
                    "goal": (c.get("goal") or {}).get("monthly_revenue", 0)})
    return out


def _roadmap() -> dict:
    """作業場ページの「ロードマップ」：計画値は data/roadmap.yaml だけから読む（2026-12-14）。
    実績のうち記事数・公開月ごとの本数（コホート）はここで数える。A8 の数字はページがリポジトリから直接読む。"""
    import yaml
    p = ROOT / "data" / "roadmap.yaml"
    try:
        plan = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except Exception:
        plan = {}

    def norm(v):  # 日付・月のキーを文字列にそろえる（YAML は 2027-10-11 を日付型にする）
        if isinstance(v, dict):
            return {str(k): norm(x) for k, x in v.items()}
        if isinstance(v, list):
            return [norm(x) for x in v]
        return v.isoformat() if isinstance(v, (datetime.date, datetime.datetime)) else v

    plan = norm(plan)
    roots = [ROOT] + sorted(q.parent for q in (ROOT / "properties").glob("*/config.yaml"))
    today_m = _today_jst()[:7]
    cohort = []
    for r in roots:
        try:
            c = yaml.safe_load((r / "config.yaml").read_text(encoding="utf-8")) or {}
        except Exception:
            continue
        months: dict[str, int] = {}
        for f in (r / "content" / "articles").glob("*.md"):
            m, _ = parse_front_matter(f.read_text(encoding="utf-8"))
            d = str(m.get("date") or "")[:7]
            if re.fullmatch(r"\d{4}-\d{2}", d):
                d = min(d, today_m)  # 未来の日付は今月に数える（公開時の扱いと同じ）
                months[d] = months.get(d, 0) + 1
        cohort.append({"name": (c.get("site") or {}).get("name", r.name), "months": dict(sorted(months.items()))})
    plan["cohort"] = cohort
    plan["built"] = _today_jst()
    return plan


def _today_jst() -> str:
    """今日の日付（日本時間、YYYY-MM-DD）。Actions は UTC で動くため、日本時間で数える。"""
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date().isoformat()


def _split_sources(body: str) -> tuple[str, str]:
    """本文の最後の「## 出典」の節を取り出し、<section class="sources"> にして返す。無ければ空文字"""
    m = list(re.finditer(r"^##\s*出典\s*$", body, flags=re.M))
    if not m:
        return body, ""
    head, src = body[:m[-1].start()], body[m[-1].end():]
    src_html = markdown.markdown(src.strip(), extensions=["tables"])
    src_html = src_html.replace("<a href=", '<a rel="nofollow noopener" target="_blank" href=')
    return head.rstrip() + "\n", f'<section class="sources" aria-label="出典"><p class="sources-h">出典</p>{src_html}</section>'


def run() -> int:
    cfg = load_config()
    s = cfg["site"]
    base = s["url"].rstrip("/")
    design.configure(s)
    if SITE_DIR.exists():
        shutil.rmtree(SITE_DIR)
    write_text(SITE_DIR / "style.css", textzoom.rem(CSS + design.CSS + design.theme_css() + design.MODEL_CSS + visual.CSS + tools.CSS + textzoom.CSS))
    write_text(SITE_DIR / ".nojekyll", "")
    # チーム稼働の観察画面（段階3）。検索除外・サイトからリンクしない・アクセス解析なし・サイトマップに入れない
    team_tpl = ROOT / "affteam" / "templates" / "team.html"
    if team_tpl.exists() and s.get("team_page", True):
        sites_json = json.dumps(_sites_overview(), ensure_ascii=False).replace("</", "<\\/")
        roadmap_json = json.dumps(_roadmap(), ensure_ascii=False).replace("</", "<\\/")
        write_text(SITE_DIR / "team" / "index.html", team_tpl.read_text(encoding="utf-8")
                   .replace("/*SITES*/[]", sites_json).replace("/*ROADMAP*/{}", roadmap_json))
    img_src = ARTICLES_DIR.parent / "images"  # 記事で使う画像（content/images/ → _site/images/）
    if img_src.exists():
        shutil.copytree(img_src, SITE_DIR / "images")
    global _uses_ai_images
    _uses_ai_images = any(p.is_file() for p in (img_src / "ai").rglob("*")) if (img_src / "ai").exists() else False

    articles = []
    for path in sorted(ARTICLES_DIR.glob("*.md")):
        meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
        articles.append({"slug": str(meta.get("slug") or path.stem), "title": meta.get("title", path.stem),
                         "desc": meta.get("description", ""), "date": str(meta.get("date", "")),
                         "updated": str(meta.get("updated", meta.get("date", ""))),
                         "program_id": meta.get("program_id", ""), "keyword": meta.get("keyword", ""), "benefit": meta.get("benefit", ""), "body": body})
    # 未来の日付は今日（日本時間）に抑える。表示・構造化データ・sitemap の lastmod・フィードすべてに効く（2026-12-13）。
    # 原稿の未来日付は check が warn で知らせる（compliance.py）
    for a in articles:
        for k in ("date", "updated"):
            if a[k] and a[k] > _today_jst():
                a[k] = _today_jst()
    for a in articles:  # 記事ごとのイラストのアイキャッチ（自作SVG）
        write_text(SITE_DIR / "images" / "eyecatch" / f"{a['slug']}.svg", design.eyecatch_svg(a, s["name"]))
    write_text(SITE_DIR / "images" / "eyecatch" / "site.svg", design.eyecatch_svg({"title": ""}, s["name"]))

    for a in articles:
        md = markdown.Markdown(extensions=["tables", "fenced_code", "toc"], extension_configs={"toc": {"toc_depth": "2", "slugify": slugify_unicode}})
        # 記事内の HTML コメント（<!-- 要確認: ... --> などの編集メモ）は公開HTMLに出さない。原稿（.md）には残す
        body = re.sub(r"<!--.*?-->", "", a["body"], flags=re.S)
        body = design.fix_lists(body)
        # 記事末尾の「## 出典」は本文と分け、小さく控えめな文字で最後に出す（目次にも入れない。2026-12-14 運営者方針）
        body, sources_html = _split_sources(body)
        progs = _resolve_programs(cfg)
        body = _campaign_boxes(body, progs, _today_jst())  # 日本時間で判定（Actions は UTC のため、朝9時前の生成で期限が1日ずれる）
        body_html = md.convert(_aff_links(body, a["slug"], progs))
        # スマホでは目次を閉じて出す（2026-12-19）。開いた目次と図解で、最初の章まで約3画面分あった。JSが動かない端末では開いたまま
        toc = (f'<details class="toc" open><summary>目次</summary>{md.toc}</details>'
               "<script>if(window.matchMedia&&matchMedia('(max-width:640px)').matches)document.querySelector('details.toc').open=false</script>"
               if md.toc_tokens else "")
        body_html = design.decorate(body_html)
        body_html = visual.apply(body_html)  # 図解・章ごとの要約図・蛍光線・比較表のチェック欄（2026-12-14）
        # 比較系の記事には実質月額の比較ツールを入れる（図解の直後。データは data/compare/、2026-12-14 運営者の指示）
        tool_html = "".join(tools.render(k, a["slug"], lambda pid: _aff_links(f"[[aff:{pid}]]", a["slug"], progs)) for k in tools.kinds_for(a))
        if tool_html:
            i = body_html.find("</figure>", body_html.find('class="vi-flow"')) if 'class="vi-flow"' in body_html else -1
            i = i + len("</figure>") if i >= 0 else max(body_html.find("<h2 "), 0)
            body_html = body_html[:i] + tool_html + body_html[i:] + tools.JS
        if "cmp-ui" in body_html:
            body_html += visual.COMPARE_JS
        body_html += sources_html
        if 'class="campaign" data-expires=' in body_html:  # 特典の枠がある記事だけ
            body_html += _CAMPAIGN_JS
        body_html = _quick_jump(body_html, a["slug"])
        if 'data-calc="tether"' in body_html:  # テザリングの通信量計算機（記事に置いた枠だけを動かす）
            body_html += _TETHER_CALC_JS
        cat = design.category(a)
        url = f"{base}/articles/{a['slug']}.html"
        # 分類ページ（topics/<key>.html）があるときだけ分類を入れる。どの分類にも当たらない記事（既定の分類）には分類ページがない
        has_topics = bool((s.get("design") or {}).get("topics")) and cat[0] in {c[0] for c in design.categories()}
        cat_style = f'style="--chip-bg:{cat[3]};--chip-fg:{cat[4]}"'
        cat_chip = (f'<a class="cat" {cat_style} href="../topics/{cat[0]}.html">{html.escape(cat[1])}</a>' if has_topics
                    else f'<span class="cat" {cat_style}>{html.escape(cat[1])}</span>')
        crumbs = ('<nav class="crumbs" aria-label="パンくずリスト"><ol><li><a href="../">トップ</a></li>'
                  + (f'<li><a href="../topics/{cat[0]}.html">{html.escape(cat[1])}</a></li>' if has_topics else "")
                  + f'<li aria-current="page">{html.escape(a["title"])}</li></ol></nav>')
        # 共有画像（scripts/make_og_images.py でローカル生成して content/images/og/ にコミット。なければ従来の小さいカード）
        og = f"{base}/images/og/{a['slug']}.png" if (ARTICLES_DIR.parent / "images" / "og" / f"{a['slug']}.png").exists() else ""
        jsonld = [
            {"@context": "https://schema.org", "@type": "Article", "headline": a["title"], "description": a["desc"],
             **({"image": [og]} if og else {}),
             "datePublished": a["date"], "dateModified": a["updated"], "mainEntityOfPage": url, "inLanguage": "ja",
             "author": {"@type": "Organization", "name": f"{s['name']} {s.get('author', '')}".strip(), "url": f"{base}/"},
             # 運営者にサイトのURLとロゴ（サイトのアイコン 180x180）を添える（2026-12-10）
             "publisher": {"@type": "Organization", "name": s["name"], "url": f"{base}/",
                           "logo": {"@type": "ImageObject", "url": f"{base}/images/icon-180.png", "width": 180, "height": 180}}},
            # パンくず：トップ ＞ 分類（分類ページがあるサイトだけ）＞ 記事（2026-12-13、見えるパンくずと同じ階層）
            {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": nm, "item": it} for i, (nm, it) in enumerate(
                    [(s["name"], f"{base}/")] + ([(cat[1], f"{base}/topics/{cat[0]}.html")] if has_topics else []) + [(a["title"], url)])]},
        ]
        updated = f" ／ 更新 {a['updated']}" if a["updated"] != a["date"] else ""
        # 冒頭の要点（結論・この記事でわかること）を見出し画像と目次より前に出す（2026-12-17）。
        # スマホでは画像と9項目の目次で最初の画面が埋まり、X広告から来た人が答えを見る前に離れていた
        cut = [i for i in (body_html.find('<figure class="vi-flow"'), body_html.find("<h2")) if i > 0]
        lead, body_html = (body_html[:min(cut)], body_html[min(cut):]) if cut else ("", body_html)
        page = (f"{crumbs}<p>{cat_chip}</p>"
                f"<h1>{html.escape(a['title'])}</h1>{_badges(a, s)}"
                f"<p class=\"meta\">公開 {a['date']}{updated} ／ {html.escape(s.get('author', ''))}</p>"
                f"{lead}"
                f"<img class=\"eyecatch\" src=\"../images/eyecatch/{a['slug']}.svg\" alt=\"\" width=\"1200\" height=\"630\">"
                f"{toc}{body_html}{design.author_card(s['name'], s.get('author', ''), credential=OPERATOR_CREDENTIAL)}{_related(a, articles, curated=s.get('related'))}")
        write_text(SITE_DIR / "articles" / f"{a['slug']}.html",
                   _page(cfg, f"{a['title']}｜{s['name']}", a["desc"], page, "../",
                         path=f"articles/{a['slug']}.html", og_type="article", jsonld=jsonld, og_image=og))

    # 広告リンクの中継ページ（クリック計測 → 広告URLへ移動）。検索結果には出さない
    # 素材の文言（link_text）がある案件は記事から広告URLへ直接つなぐので、中継ページを作らない。
    # A8 の回答（2026-12-14）：広告URLへ転送するURLを SNS 広告の着地先にするのは禁止。使わないページを公開しておかない
    for p in _resolve_programs(cfg).values():
        if p.get("disabled") or p.get("amazon_search") or p.get("link_text"):  # Amazon は記事から直接リンクする（中継ページを作らない）
            continue
        url = json.dumps(p["url"])
        body = (f"<p>{html.escape(p['name'])} の公式サイトへ移動します…</p>"
                f"<p><a href=\"{html.escape(p['url'])}\" rel=\"sponsored noopener\">移動しない場合はこちら</a></p>"
                f"<script>var a=new URLSearchParams(location.search).get('from')||'direct',d=false;"
                f"function go(){{if(!d){{d=true;location.replace({url})}}}}"
                f"gtag('event','affiliate_redirect',{{program_id:'{p['id']}',article:a,transport_type:'beacon',event_callback:go}});"
                f"setTimeout(go,1200);</script>")
        write_text(SITE_DIR / "go" / f"{p['id']}.html", _page(cfg, p["name"], "", body, "../", path=f"go/{p['id']}.html", noindex=True))

    # 運営者の情報（4サイト共通、2026-12-13 運営者決定：名前は出さない・FP2級・窓口はGoogleフォーム。経歴は運営者が文面を確認）
    form_url = s.get("contact_form") or OPERATOR_CONTACT_FORM
    if _has_ads(cfg):
        _asp = "・".join(_asp_names(cfg))
        about_ads = f"<p>当サイトは、{_asp}のアフィリエイトプログラムに参加しています。記事内のリンクから商品・サービスを申し込むと、当サイトが広告主から報酬を受け取る場合があります。</p>"
        privacy_ads = (f"<p>当サイトは、{_asp}のアフィリエイトプログラムに参加しています。記事内のリンクから商品・サービスを申し込むと、当サイトが広告主から報酬を受け取る場合があります。"
                       "広告が表示されたときや広告リンクを経由した場合、ASP・広告主がCookie等を用いて表示回数や成果を計測することがあります。</p>")
    else:
        about_ads = f"<p>{NO_ADS_NOTE}掲載を始めるときは、このページでお知らせします。</p>"
        privacy_ads = f"<p>{NO_ADS_NOTE}掲載を始めるときは、このページで計測の方法などをお知らせします。</p>"
    name = html.escape(s["name"])
    privacy = f"""<h1>プライバシーポリシー</h1>
<h2>アクセス解析ツールについて</h2>
<p>{name}（以下「当サイト」）は、Googleによるアクセス解析ツール「Googleアナリティクス」を利用しています。Googleアナリティクスはデータの収集のためにCookieを使用します。このデータは匿名で収集されており、個人を特定するものではありません。</p>
<p>この機能はブラウザの設定でCookieを無効にすることで、収集を拒否できます。詳しくは<a href="https://marketingplatform.google.com/about/analytics/terms/jp/" rel="noopener">Googleアナリティクス利用規約</a>および<a href="https://policies.google.com/technologies/partner-sites?hl=ja" rel="noopener">Googleのポリシーと規約</a>をご覧ください。Googleアナリティクスによる計測を止めたい場合は、Googleが提供する<a href="https://tools.google.com/dlpage/gaoptout?hl=ja" rel="noopener">Googleアナリティクス オプトアウト アドオン</a>も使えます。</p>
<p>また、Cloudflare社のアクセス解析「Cloudflare Web Analytics」で、ページの表示回数と表示速度を計測しています。この計測はCookieを使わず、閲覧者個人を追跡しません。詳しくは<a href="https://www.cloudflare.com/ja-jp/web-analytics/" rel="noopener">Cloudflare Web Analytics</a>および<a href="https://www.cloudflare.com/ja-jp/privacypolicy/" rel="noopener">Cloudflareのプライバシーポリシー</a>をご覧ください。</p>
<h2>お問い合わせで受け取る情報</h2>
<p>お問い合わせは<a href="{html.escape(form_url)}" rel="noopener">Googleフォーム</a>で受け付けています。返信を希望された場合に限り、メールアドレスを受け取ります。いただいた内容とメールアドレスは、お問い合わせへの返信と記事の修正のためだけに使い、法令に基づく場合を除いて第三者に提供しません。</p>
<h2>広告について</h2>
{privacy_ads}{_amazon_privacy(cfg)}
<p>記事の内容は、公式情報などをもとに当サイトが独自に作成しています。</p>
<h2>免責事項</h2>
<p>掲載情報は、各記事に記載した確認日時点のものです。料金・仕様などの最新情報は、各サービスの公式サイトでご確認ください。</p>
<p class="meta">制定：{s.get("established", "2026年11月7日")}／最終改定：{s.get("privacy_revised", "2026年12月13日")}</p>"""  # 本文を変えたら最終改定日も直す
    write_text(SITE_DIR / "privacy.html", _page(cfg, f"プライバシーポリシー｜{s['name']}", f"{s['name']}のプライバシーポリシー", privacy, "", path="privacy.html"))

    # 運営者情報・編集方針（2026-12-13）。誰がどう確かめて書いているか、広告とAIの扱いを示す。privacy と同じ作り方。
    x_handle = str((cfg.get("sns") or {}).get("handle") or "").strip().lstrip("@")
    contact = (f'<p>記事の誤りや古くなった情報に気づいたときは、<a href="{html.escape(form_url)}" rel="noopener">お問い合わせフォーム（Googleフォーム）</a>でお知らせください。</p>'
               + (f'<p>Xの<a href="https://x.com/{html.escape(x_handle)}" rel="noopener">@{html.escape(x_handle)}</a>でも受け付けています。</p>' if x_handle else "")
               + '<p>相続・税金・給付金の受給可否など、個別のご相談にはお答えできません。公的な窓口や専門家にご相談ください。</p>')
    ai_img = f"<li>{html.escape(AI_IMAGE_NOTE)}</li>" if _uses_ai_images else ""
    about = f"""<h1>運営者情報・編集方針</h1>
<h2>このサイトについて</h2>
<p>{name}は、{html.escape(cfg['niche'])}を、公的機関やサービス提供会社の公式情報をもとに整理して解説するサイトです。{html.escape(design.AUTHOR_NOTE)}</p>
<h2>運営者</h2>
<ul>
<li>資格：{html.escape(OPERATOR_CREDENTIAL)}</li>
<li>経歴：{html.escape(OPERATOR_CAREER)}</li>
</ul>
<p>運営者の名前は公開していません。記事は運営者が編集し、上の編集方針に沿って確かめてから公開しています。</p>
<h2>編集方針</h2>
<ul>
<li>料金・制度・手続き・仕様は、公的機関（省庁・自治体・試験の実施団体など）やサービス提供会社の公式ページ・資料（一次情報）で確かめてから書きます。</li>
<li>記事には、情報を確かめた日（確認日）を書きます。確認日より後に変わることがあるため、申し込みや手続きの前に公式の最新情報をご確認ください。</li>
<li>体験談や口コミは載せません。使った感想を作って書くことはしません。</li>
<li>公式の情報で確かめられない点は書きません。</li>
<li>誤りが分かったときは記事を直し、更新日を改めます。</li>
</ul>
<h2>誤りのご指摘・お問い合わせ</h2>
{contact}
<h2>広告について</h2>
{about_ads}
<ul>
<li>広告を含むページには、ページの冒頭と広告の近くに「PR」「広告」などの表記をします。</li>
<li>記事内の順位や評価は、広告の有無や報酬の額で変えません。</li>
</ul>
<h2>生成AIの使い方</h2>
<ul>
<li>記事の構成や下書きなど、執筆の補助に生成AIを使っています。</li>
<li>料金・制度などの事実は、人とAIで公式の出典を確かめてから載せます。</li>{ai_img}
</ul>
<p>個人情報やアクセス解析の扱いは<a href="privacy.html">プライバシーポリシー</a>をご覧ください。</p>
<p class="meta">制定：{s.get("about_established", "2026年12月13日")}</p>"""
    write_text(SITE_DIR / "about.html", _page(cfg, f"運営者情報・編集方針｜{s['name']}", f"{s['name']}の運営者情報・編集方針・広告と生成AIの扱い", about, "", path="about.html"))

    def _card(a: dict, pre: str = "") -> str:  # 記事一覧のカード（イラスト・分類・タイトル・日付）
        c = design.category(a)
        return (f'<li><a class="card post" href="{pre}articles/{a["slug"]}.html">'
                f'<img src="{pre}images/eyecatch/{a["slug"]}.svg" alt="" width="1200" height="630" loading="lazy">'
                f'<div class="post-body"><span class="cat" style="--chip-bg:{c[3]};--chip-fg:{c[4]}">{html.escape(c[1])}</span>'
                f'<strong>{html.escape(a["title"])}</strong>{_badges(a, s, False)}<div class="meta">{a["updated"] or a["date"]} 更新</div></div></a></li>')
    items = "".join(_card(a) for a in sorted(articles, key=lambda a: a["updated"] or a["date"], reverse=True))
    # トップの構造化データ：運営元（Organization）と、それを publisher にした WebSite（2026-12-13）。
    # ロゴはサイトのアイコンがあるときだけ、sameAs は config の sns.handle（X）があるときだけ
    org = {"@context": "https://schema.org", "@type": "Organization", "@id": f"{base}/#organization", "name": s["name"], "url": f"{base}/"}
    if (ARTICLES_DIR.parent / "images" / "icon-180.png").exists():
        org["logo"] = {"@type": "ImageObject", "url": f"{base}/images/icon-180.png", "width": 180, "height": 180}
    x_handle = str((cfg.get("sns") or {}).get("handle") or "").strip().lstrip("@")
    if x_handle:
        org["sameAs"] = [f"https://x.com/{x_handle}"]
    site_ld = [org, {"@context": "https://schema.org", "@type": "WebSite", "@id": f"{base}/#website", "name": s["name"], "url": f"{base}/",
                     "inLanguage": "ja", "publisher": {"@id": f"{base}/#organization"}}]
    intro = f"<p>{html.escape(cfg['niche'])}を、公式情報と仕様をもとに比較・解説します。</p>"
    by_slug = {a["slug"]: a for a in articles}
    entries = ""
    # 季節の入口は pin_until（YYYY-MM-DD、日本時間）までは先頭に出す。過ぎたら config の順に戻る（2026-12-10）
    today_jst = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date().isoformat()
    eps = s.get("entry_points", [])
    eps = [e for e in eps if str(e.get("pin_until", "")) >= today_jst] + [e for e in eps if not str(e.get("pin_until", "")) >= today_jst]
    for ep in eps:  # 目的から探す（読者が自分に合う記事を選べるように）
        links = "".join(f'<li><a href="articles/{sl}.html">{html.escape(by_slug[sl]["title"])}</a></li>'
                        for sl in ep.get("slugs", []) if sl in by_slug)
        if links:
            entries += (f'<div class="related card"><p>{html.escape(ep["title"])}</p>'
                        f'<div class="meta">{html.escape(ep.get("note", ""))}</div><ul>{links}</ul></div>')
    entry_html = f"<h2>目的から探す</h2>{entries}" if entries else ""
    tp = (s.get("design") or {}).get("topics")
    if tp:  # 作業・目的から探す（分類ごとの入口）。記事が少ない分類ページは noindex（中身の薄いページを検索に出さない）
        cards = ""
        for c in design.categories():
            mine = [a for a in articles if design.category(a)[0] == c[0]]
            style = f' style="--chip-bg:{c[3]};--chip-fg:{c[4]}"'
            inner = f'{design.topic_icon(c[0], c[4])}<span><b>{html.escape(c[1])}</b><small>{f"{len(mine)}本" if mine else "記事を準備中"}</small></span>'
            if mine:
                cards += f'<li><a href="topics/{c[0]}.html"{style}>{inner}</a></li>'
                body_t = (f'<h1>{html.escape(c[1])}</h1><p>{html.escape(tp.get("title", "分類"))}：{html.escape(c[1])}の記事です。</p>'
                          f'<ul class="grid">{"".join(_card(a, "../") for a in sorted(mine, key=lambda a: a["updated"] or a["date"], reverse=True))}</ul>')
                write_text(SITE_DIR / "topics" / f"{c[0]}.html", _page(cfg, f"{c[1]}｜{s['name']}", f"{s['name']}の「{c[1]}」の記事一覧です。",
                                                                       body_t, "../", path=f"topics/{c[0]}.html", noindex=len(mine) < 3))
            else:
                cards += f'<li><span class="soon"{style}>{inner}</span></li>'
        note = f'<p class="meta">{html.escape(tp["note"])}</p>' if tp.get("note") else ""
        entry_html = f'<h2>{html.escape(tp.get("title", "分類から探す"))}</h2>{note}<ul class="topics">{cards}</ul>' + entry_html
    write_text(SITE_DIR / "index.html", _page(cfg, f"{s['name']}｜{cfg['niche']}", cfg.get("top_description") or f"{cfg['niche']}を、公式情報と仕様をもとに解説するサイトです。",
                                              f"<div class=\"hero\"><h1>{name}</h1>{intro}<img class=\"hero-illust\" src=\"images/eyecatch/site.svg\" alt=\"\" width=\"1200\" height=\"630\"></div>{entry_html}<h2>新着・更新記事</h2><ul class=\"grid\">{items}</ul>", "", jsonld=site_ld,
                                              og_image=f"{base}/images/og/site.png" if (ARTICLES_DIR.parent / "images" / "og" / "site.png").exists() else ""))

    # 404ページ（GitHub Pages はルートの 404.html を使う。どの階層のURLでも崩れないよう絶対パスで組む。noindex）
    # Cloudflare Workers の2サイト（shikaku・soumu）は、wrangler.jsonc の not_found_handling: 404-page でこのファイルを返す（2026-12-28）
    popular = [by_slug[sl] for ep in s.get("entry_points", []) for sl in ep.get("slugs", []) if sl in by_slug]
    seen, picks = set(), []
    for a in popular + sorted(articles, key=lambda a: a["updated"] or a["date"], reverse=True):
        if a["slug"] not in seen:
            seen.add(a["slug"]); picks.append(a)
    links404 = "".join(f'<li><a href="/articles/{a["slug"]}.html">{html.escape(a["title"])}</a></li>' for a in picks[:6])
    body404 = (f"<h1>ページが見つかりませんでした</h1><p>URLが変わったか、削除された可能性があります。"
               f"<a href=\"/\">トップページ</a>から探すか、次の記事をご覧ください。</p><ul>{links404}</ul>"
               # メールの「（https://…/）の記事で」は、閉じかっこから後ろまでURLとして読まれることがある。その形だけトップへ送る（2026-12-28）
               "<script>(function(){var p=location.pathname;try{p=decodeURIComponent(p)}catch(e){}"
               "if(/^\\/[）)」』】、。]/.test(p))location.replace('/'+location.search)})()</script>")
    write_text(SITE_DIR / "404.html", _page(cfg, f"ページが見つかりません｜{s['name']}", "", body404, "/", path="404.html", noindex=True))

    # トップの更新日＝いちばん新しい記事の更新日（トップの新着一覧はその日に変わるため。2026-12-10）
    top_mod = max((a["updated"] or a["date"] for a in articles), default="")
    urls = f"<url><loc>{base}/</loc>{f'<lastmod>{top_mod}</lastmod>' if top_mod else ''}</url>" + "".join(
        f"<url><loc>{base}/articles/{a['slug']}.html</loc><lastmod>{a['updated']}</lastmod></url>" for a in articles)
    # 更新の配信（Atom）。新しい順に20件。フィードリーダーや検索エンジンが新しい記事・更新を見つけやすくする（2026-12-10）
    def _x(v: str) -> str:
        return html.escape(str(v), quote=True)
    recent = sorted(articles, key=lambda a: a["updated"] or a["date"], reverse=True)[:20]
    entries = "".join(
        f'<entry><title>{_x(a["title"])}</title><link href="{base}/articles/{a["slug"]}.html"/>'
        f'<id>{base}/articles/{a["slug"]}.html</id><published>{a["date"]}T00:00:00+09:00</published>'
        f'<updated>{a["updated"] or a["date"]}T00:00:00+09:00</updated><summary>{_x(a["desc"])}</summary></entry>'
        for a in recent)
    feed_upd = (recent[0]["updated"] or recent[0]["date"]) if recent else today()
    write_text(SITE_DIR / "feed.xml",
               f'<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom" xml:lang="ja">'
               f'<title>{_x(s["name"])}</title><subtitle>{_x(cfg["niche"])}</subtitle>'
               f'<link href="{base}/"/><link rel="self" href="{base}/feed.xml"/><id>{base}/</id>'
               f'<updated>{feed_upd}T00:00:00+09:00</updated><author><name>{_x(s["name"])}</name></author>{entries}</feed>')
    write_text(SITE_DIR / "sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    # robots.txt はドメイン直下にしか効かないため、公開URLがドメイン直下のときだけ作る（github.io のサブパスでは作らない）。
    # 中継ページは noindex のまま。サイトマップは Search Console からも送信する。
    from urllib.parse import urlparse, quote
    if urlparse(base).path in ("", "/"):
        write_text(SITE_DIR / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n")
        # IndexNow（Bing など）の鍵ファイル。鍵は「このドメインの持ち主が送った」ことを示すだけの公開値で、秘密ではない（2026-12-14）。
        # 送信は scripts/indexnow.py（Actions「14. IndexNow」が毎日、公開中のサイトマップから更新分を送る）
        write_text(SITE_DIR / f"{INDEXNOW_KEY}.txt", INDEXNOW_KEY)
    if s.get("pretty_urls"):
        _prettify_site(base)
    print(f"[実装] サイト生成: 記事 {len(articles)} 本 → {SITE_DIR.relative_to(ROOT)}/")
    return len(articles)


def _prettify_site(base: str) -> None:
    """拡張子なしのURLにそろえる（site.pretty_urls: true のサイトだけ。2026-12-13）。
    Cloudflare（Pages・Workers）は /x.html を /x へリダイレクトするため、canonical・内部リンク・sitemap が .html だと
    リダイレクト先と食い違う。生成後のファイルで、自サイト内（相対パスか base で始まるURL）の .html だけを外す。外部サイトのURLは変えない。"""
    b = re.escape(base)
    pat = re.compile(r'((?:href|content|src)="|<loc>|<link href=")((?:' + b + r')?(?![a-z][a-z0-9+.-]*:|//)[^"<>#?]*?)(?:index)?\.html(?=["<#?])')
    def fix(m: re.Match) -> str:
        url = m.group(2)
        return m.group(1) + (url if url else "./")
    absolute = re.compile(r'(' + b + r'/[^"<>#?\s]*?)(?:index)?\.html(?=["<#?\s])')  # 構造化データ・フィードの自サイトURL
    for f in list(SITE_DIR.rglob("*.html")) + list(SITE_DIR.glob("*.xml")):
        t = f.read_text(encoding="utf-8")
        n = absolute.sub(lambda m: m.group(1), pat.sub(fix, t))
        if n != t:
            f.write_text(n, encoding="utf-8")
