"""スマホで文字だけを大きくしたときの表示（2026-12-23、運営者の依頼）。

端末やブラウザの「文字サイズ」を上げると、画面の幅はそのままで文字だけが大きくなる。幅で切り替える @media では
気づけないため、見えない文字の実際の幅を測り、本文が1行16文字に満たないときだけ html に tz を付ける
（標準の文字サイズは幅320pxで18文字入るので付かない）。測る文字は漢字（かなは幅の狭いフォントがある）。文字は縮めず、隠さず、並べ方だけを変える。
・3列までの表は、標準の大きさでは1列に4文字分の幅を確保する（1文字ずつ縦に折れるのを防ぐ）
・大きな文字では3列までの表も、1行を1枚のカードにして縦に並べる（visual.stack_tables と同じ形）
・目次から移動したとき見出しが上に固定したヘッダーに隠れないよう、余白を実際のヘッダーの高さに合わせる（倍率によらず常に）
・例文（pre）は、スマホでは原文の改行を保ったまま画面の幅で折り返す（コピーされる文字は変わらない）
・CSSの文字の大きさは px で書いてよい。生成時に rem() が等しい rem へ直す（13px → .8125rem。標準の見た目は同じ）。
  px のままだと、端末の「既定の文字サイズ」を上げても本文・表・ボタンが大きくならない
ヘッダーは固定のまま（広告の表示の計測 _AD_VIEW_JS がヘッダーの高さを引いているため、位置の決め方を変えない）
"""

import re


def rem(css: str) -> str:
    """font-size と font の px を rem に直す（1rem = 16px）。余白・枠・画像の px は変えない。"""
    def f(m: re.Match) -> str:
        return m.group(1) + re.sub(r"(\d*\.?\d+)px", lambda n: f"{float(n.group(1)) / 16:g}rem", m.group(2))
    return re.sub(r"(?<![-\w])(font(?:-size)?:)([^;}]*)", f, css)


JS = ("<script>(function(){var R=document.documentElement,h=document.querySelector('.site-header'),m=document.querySelector('main');if(!m)return;"
      "var p=document.createElement('span');p.className='tz-p';p.setAttribute('aria-hidden','true');p.textContent='国国国国国';document.body.appendChild(p);"
      # 列の見出しを各セルに持たせる（1回だけ）。チェック欄の列は数えない
      "function label(w){if(w.tzL)return;w.tzL=1;var t=w.querySelector('table'),H=[].slice.call(t.querySelectorAll('thead th'));"
      "[].forEach.call(t.querySelectorAll('tbody tr'),function(r){var n=0;[].forEach.call(r.cells,function(c,i){if(c.classList.contains('cmp-col'))return;"
      "if(!c.hasAttribute('data-label'))c.setAttribute('data-label',H[i]?H[i].textContent.trim():'');if(!n++)c.classList.add('st-h')})})}"
      "function pad(){if(h)R.style.setProperty('--hd',Math.ceil(h.getBoundingClientRect().height)+'px')}"
      "function run(){pad();var z=window.innerWidth<=640&&(m.clientWidth-32)/(p.offsetWidth/5)<16;if(z===R.classList.contains('tz'))return;"
      "[].forEach.call(document.querySelectorAll('.table-wrap'),function(w){if(z&&!w.classList.contains('stack')&&w.querySelector('thead')){label(w);w.classList.add('stack','tz-s')}"
      "else if(!z&&w.classList.contains('tz-s'))w.classList.remove('stack','tz-s')});R.classList.toggle('tz',z)}"
      "run();if(window.ResizeObserver){new ResizeObserver(run).observe(p);if(h)new ResizeObserver(pad).observe(h)}window.addEventListener('resize',run);"
      # 見出しを指定して開いたときは、並べ替えで位置がずれるので合わせ直す
      "if(R.classList.contains('tz')&&location.hash.length>1){var t;try{t=document.getElementById(decodeURIComponent(location.hash.slice(1)))}catch(e){}if(t)t.scrollIntoView()}})();</script>")

CSS = """
.tz-p{position:absolute;left:0;top:0;visibility:hidden;pointer-events:none;white-space:nowrap;font-size:16px;line-height:1}
html{scroll-padding-top:max(76px,calc(var(--hd,0px) + 8px))}
@media (max-width:640px){
pre{white-space:pre-wrap;overflow-wrap:anywhere}
.table-wrap:not(.stack) :is(th,td):not(.cmp-col){min-width:4em}
.tz .crumbs [aria-current]{white-space:normal;overflow:visible;max-width:none}
.tz .stack tbody td{display:block}
.tz .stack tbody td::before{display:block}
.tz .stack tbody td.st-s::before{display:inline}
.tz .stack tbody td.cmp-col::before{content:none}
.tz .vi-card{flex-direction:column;align-items:stretch}
.tz .vi-card-ic{flex-basis:auto}
.tz .vi-card li{max-width:100%;box-sizing:border-box;overflow-wrap:anywhere;border-radius:20px}
.tz .cta-box{padding-top:10px}
.tz .cta-pr{position:static;display:table;margin:0 0 8px auto}
.tz .topics{grid-template-columns:1fr}
.tz .tool-wrap{margin:0 8px}
.tz .tool-fs{margin:0 8px 10px}
.tz .tool-f>span{flex-basis:100%}
.tz .tool-f select,.tz form.calc select{max-width:100%}
.tz .tool-wrap.stack tbody tr{display:block}
.tz .tool-wrap.stack tbody td.num{display:flex;flex-wrap:wrap;align-items:center;gap:0 10px;padding:8px 12px;text-align:left;border-right:0}
.tz .tool-wrap .tool-tip{flex:1 0 100%}
.tz .tool-ini{float:none;display:inline-block}
.tz form.calc select,.tz form.calc input{margin-left:0!important}
.tz form.calc select{display:block;width:100%}
.tz :is(.cta,.tool-off,.cmp-go,.cmp-reset){border-radius:28px}
}
"""
