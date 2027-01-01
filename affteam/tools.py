"""比較系の記事に入れる「実質月額の比較ツール」（2026-12-14、運営者の指示。お手本の型に倣い、データ・文言・計算は自前）

データは data/compare/<kind>.yaml（各社の公式サイトで確かめた値と出典URL・確認日）。
- 光回線（hikari）：建物・速度・回線の種類・都道府県・スマホのセット割で絞り込み、使う期間（1〜5年）の実質月額で並べる
- ホームルーター（router）：回線・スマホのセット割で絞り込み、端末代を含めた実質月額で並べる
提携済みの案件は A8 の素材の文言のまま広告リンク（PR表記）、それ以外は公式サイトへのリンク（広告ではない）。
JS が無くても、2年の実質月額の順で表が読めるように、表はビルド時に作る。
"""
from __future__ import annotations

import html
import json
import math
import re
from pathlib import Path

import yaml

from .skins.core import ja_date

ROOT = Path(__file__).resolve().parent.parent
PREFS = ("北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県 茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県 新潟県 富山県 石川県 福井県 山梨県 長野県 "
         "岐阜県 静岡県 愛知県 三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県 鳥取県 島根県 岡山県 広島県 山口県 徳島県 香川県 愛媛県 高知県 "
         "福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県").split()
TITLES = {"hikari": "光回線 実質月額の比較ツール", "router": "ホームルーター 実質月額の比較ツール"}
# どの記事に入れるか（タイトル・キーワードの言葉で決める。比較系の記事には必ず入れる＝運営者の指示）
RULES = {"hikari": r"光回線|ひかり|光の値上げ|開通待ち|単身赴任|ホームルーターは使える", "router": r"ホームルーター|SoftBank Air|置くだけ|開通待ち|単身赴任|実家にネットがない"}


HINT_AREA = "一部の地域だけのサービスも含みます。地域を選ぶと、提供地域が合うものに絞れます"
UNEVEN = "「計算の条件に一部未確認あり」の行は、公式の説明だけでは分からない点があり、実際の負担額と違うことがあります。分からない点は「?」を押すと読めます。順番は目安と考え、申し込む前に公式サイトで確かめてください"
HINT_ONLY = "選んだサービスは今の条件に合いません。「すべて表示」を押すと一覧に戻ります"
HINT_NONE_ROUTER = "条件に合うサービスはこの表にありません。回線を「すべて」に戻してください"
HINT_NONE = "選んだ条件の料金は、この表に載せていません。契約できる回線がないという意味ではありません。"  # 続けて、件数が実際に増える戻し方だけを出す（2027-01-02、UI-024）
UNSURE = '<small class="tool-un">計算の条件に一部未確認あり</small>'
COMPARE_WORDS = r"比べ|比較|乗り換え|選び|つなぎ|値上げ|判断|単身赴任|4択|どっち|総額"


def load(kind: str) -> dict | None:
    p = ROOT / "data" / "compare" / f"{kind}.yaml"
    if not p.exists():
        return None
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def kinds_for(article: dict) -> list[str]:
    text = f"{article.get('title', '')} {article.get('keyword', '')}"
    if not re.search(COMPARE_WORDS, text):  # 比較系の記事だけ（つながらない時の切り分けなどには入れない）
        return []
    return [k for k, pat in RULES.items() if re.search(pat, text) and load(k)]


def total(row: dict, months: int, phone: str = "") -> int:
    """使う期間の総額（税込）。月額×月数＋事務手数料＋工事費・端末代−公式の割引＋期間の途中でやめたときの解約金−スマホのセット割"""
    t = row["monthly"] * months + (row.get("admin_fee") or 0) + (row.get("construction_fee") or 0) + (row.get("device_price") or 0)
    for d in row.get("discounts") or []:
        t -= d.get("once", 0) + d.get("monthly", 0) * min(max(months - d.get("from", 1) + 1, 0), d.get("months", months))
    cy = row.get("contract_years") or 0
    if row.get("end_fee"):  # その月に解約したときの額（工事費の残り＋解約金）を公式から1つずつ決めた行
        t += row["end_fee"][months]
    elif cy and months % (12 * cy):
        t += row.get("penalty") or 0
    if phone:
        t -= (row.get("smartphone_set") or {}).get(phone, 0) * months
    return t


def _attr(row: dict) -> str:
    keep = {k: row.get(k) for k in ("monthly", "admin_fee", "construction_fee", "device_price", "discounts", "contract_years", "penalty", "end_fee", "smartphone_set")}
    filt = {"building": row.get("building", ""), "speed": row.get("speed_gbps") or 0, "line": row.get("line", ""),
            "area": row.get("area") or ["全国"], "carrier": row.get("carrier_line", "")}
    return html.escape(json.dumps({**keep, **filt}, ensure_ascii=False), quote=True)


def row_name(row: dict) -> str:
    """読み上げ用の行の名前。同じサービスが戸建てとマンションで2行あるので、住居区分を添えて区別する（2026-12-28）"""
    return html.escape(row["service"] + (f'（{row["building"]}）' if row.get("building") else ""))


def _yen(n: int | float | None) -> str:
    return "—" if n is None else f"{math.floor(n + 0.5):,}円"  # 0.5円は切り上げ（JS の Math.round と同じ。round は偶数へ丸める）


def render(kind: str, slug: str, aff_link) -> str:
    """aff_link(program_id) -> 広告リンクのHTML（build._aff_links と同じもの）"""
    d = load(kind)
    if not d:
        return ""
    rows = sorted(d["plans"], key=lambda r: total(r, 24))
    trs = []
    for i, r in enumerate(rows):
        name = html.escape(r["service"])
        sub = " ／ ".join(x for x in (r.get("line") or r.get("carrier_line", ""), r.get("building", ""),
                                       f'{r["speed_gbps"]:g}ギガ' if r.get("speed_gbps") else "") if x)
        area = r.get("area") or ["全国"]
        if "全国" not in area:  # 地域限定のサービスは、全国で見ているときに分かるように提供地域を添える
            short = ["京都" if a == "京都府" else (a[:-1] if a[-1] in "都府県" else a) for a in area]
            sub += " ／ 提供：" + ("・".join(short[:3]) + f"など{len(area)}都道府県" if len(area) > 3 else "・".join(short) + "のみ")
        if r.get("program_id"):
            btn = f'<span class="pr-tag">PR</span>{aff_link(r["program_id"])}'
        else:
            btn = (f'<a class="tool-off" href="{html.escape(r["official_url"])}" target="_blank" rel="nofollow noopener">公式サイトで確かめる</a>')
        notes = html.escape(r.get("note") or "")
        init = (r.get("admin_fee") or 0) + (r.get("construction_fee") or 0) + (r.get("device_price") or 0)
        trs.append(
            f'<tr data-row="{_attr(r)}"><td class="cmp-col"><label class="cmp-l"><input type="checkbox" class="cmp-ck" aria-label="{row_name(r)}を比べる"></label></td>'
            f'<td class="tool-svc st-h"><span class="tool-best" hidden>この表で実質月額が最安</span><span class="tool-ini" aria-hidden="true">{html.escape(r["service"][:1])}</span>'
            f'<b>{name}</b><small>{html.escape(sub)}</small>{UNSURE if r.get("unsure") else ""}</td>'
            f'<td class="num" data-label="月額">{_yen(r["monthly"])}</td><td class="num tool-init" data-label="初期費用">{_yen(init)}</td>'
            f'<td class="num tool-eff" data-label="実質月額"><strong>{_yen(total(r, 24) / 24)}</strong>'
            f'<button type="button" class="tool-q" aria-label="{row_name(r)}：計算の内訳" data-note="{notes}">?</button></td>'
            f'<td class="tool-go">{btn}</td></tr>')
    f_html = []
    if kind == "hikari":
        f_html.append('<div class="tool-f"><span>建物</span><label><input type="radio" name="b" value="戸建て" checked>戸建て</label><label><input type="radio" name="b" value="マンション">マンション</label></div>')
        f_html.append('<div class="tool-f"><span>速度</span><label><input type="radio" name="s" value="0" checked>すべて</label><label><input type="radio" name="s" value="1">1〜2.5ギガ</label><label><input type="radio" name="s" value="10">5〜10ギガ</label></div>')
        f_html.append('<div class="tool-f"><span>回線</span><label><input type="radio" name="l" value="" checked>すべて</label><label><input type="radio" name="l" value="コラボ光">コラボ光</label><label><input type="radio" name="l" value="独自回線">独自回線</label></div>')
        f_html.append('<div class="tool-f"><span>地域</span><select name="pref"><option value="">全国</option>'
                      + "".join(f"<option>{p}</option>" for p in PREFS) + '</select></div>')
    else:
        lines = sorted({r.get("carrier_line", "") for r in rows if r.get("carrier_line")})
        f_html.append('<div class="tool-f"><span>回線</span><label><input type="radio" name="c" value="" checked>すべて</label>'
                      + "".join(f'<label><input type="radio" name="c" value="{html.escape(x)}">{html.escape(x)}</label>' for x in lines) + "</div>")
    phones = sorted({k for r in rows for k in (r.get("smartphone_set") or {})})
    if phones:
        f_html.append('<div class="tool-f"><span>スマホ</span><select name="phone"><option value="">選ばない</option>'
                      + "".join(f"<option>{html.escape(p)}</option>" for p in phones) + "</select></div>")
    f_html.append('<div class="tool-f"><span>使う期間</span>' + "".join(
        f'<label><input type="radio" name="m" value="{y * 12}"{" checked" if y == 2 else ""}>{y}年</label>' for y in range(1, 6)) + "</div>")
    f_html.append('<div class="tool-f"><span>並べ方</span><label><input type="radio" name="o" value="eff" checked>実質月額が安い順</label>'
                  '<label><input type="radio" name="o" value="mon">月額が安い順</label></div>')
    calc_li = "".join(f"<li>{html.escape(x.strip())}</li>" for x in d.get("calc_note", "").splitlines() if x.strip())
    # 計算の条件がそろわない行が1つでもあれば「最安」と言えないので、札を出さず、表の前で断る（2026-12-26、UI-019）
    uneven = any(r.get("unsure") for r in rows)
    # 地域を選ぶ前は、一部の府県だけのサービスも並ぶ。申し込めない人にも「最安」と見えないよう、札は地域を選んでから付ける（2026-12-26、UI-018）
    hint = HINT_AREA if kind == "hikari" else ""
    rc = d.get("rechecked") or {}
    re_note = f'。{html.escape(rc["what"])}は{ja_date(str(rc["date"]))}に再確認' if rc else ""
    return (f'<section class="tool" id="tool-{kind}" data-tool="{kind}"{" data-uneven" if uneven else ""} aria-label="{TITLES[kind]}"><div class="tool-h"><p class="tool-title">{TITLES[kind]}</p>'
            f'<p class="tool-upd">料金の確認日：{ja_date(str(d.get("checked", "")))}（各社の公式サイト{re_note}）</p></div>'
            f'<p class="tool-lead">条件を選ぶと、使う期間の<strong>実質月額</strong>（かかるお金の合計÷月数）が安い順に並びます。気になるものにチェックを入れると、それだけを並べて比べられます。</p>'
            f'<form class="tool-fs" onsubmit="return false">{"".join(f_html)}</form>'
            f'<div class="tool-bar"><p class="tool-msg" role="status"><span class="tool-count">{len(rows)}件</span> <span class="tool-hint">{hint}</span></p><button type="button" class="cmp-go" disabled>選んだものだけ比べる</button><button type="button" class="cmp-reset" hidden>すべて表示</button></div>'
            f'{f"<p class={chr(34)}tool-uneven{chr(34)}>{UNEVEN}</p>" if uneven else ""}'
            f'<div class="table-wrap tool-wrap stack"><table><thead><tr><th scope="col" class="cmp-col">比較</th><th scope="col">サービス</th><th scope="col">月額</th><th scope="col">初期費用</th>'
            f'<th scope="col" class="tool-eff-h">実質月額<br><small>（<span class="tool-y">2</span>年）</small></th><th scope="col">申し込み・確認</th></tr></thead>'
            f'<tbody>{"".join(trs)}</tbody></table></div>'
            f'<div class="tool-calc"><p>計算の条件</p><ul>{calc_li}</ul></div>'
            f'<details class="tool-src"><summary>出典（各社の公式ページ）</summary><ul>'
            + "".join(f'<li>{row_name(r)}：' + "、".join(f'<a href="{html.escape(u)}" target="_blank" rel="nofollow noopener" aria-label="{row_name(r)}の公式ページ{n}">公式</a>' for n, u in enumerate(r.get("sources", []), 1)) + "</li>" for r in rows)
            + "</ul></details></section>")


JS = ("<script>(function(){function tot(r,m,ph){var t=r.monthly*m+(r.admin_fee||0)+(r.construction_fee||0)+(r.device_price||0);"
      "(r.discounts||[]).forEach(function(d){t-=(d.once||0)+(d.monthly||0)*Math.min(Math.max(m-(d.from||1)+1,0),d.months||m)});var cy=r.contract_years||0;if(r.end_fee)t+=r.end_fee[m];else if(cy&&m%(12*cy))t+=r.penalty||0;"
      "if(ph&&r.smartphone_set&&r.smartphone_set[ph])t-=r.smartphone_set[ph]*m;return t}"
      "function hit(r,b,sp,l,pf){return !(b&&r.building&&r.building!==b||sp===1&&r.speed>2.5||sp===10&&r.speed<5||l&&r.line!==l||pf&&r.area.indexOf('全国')<0&&r.area.indexOf(pf)<0)}"
      "function yen(n){return Math.round(n).toLocaleString('ja-JP')+'円'}"
      "document.querySelectorAll('section.tool').forEach(function(s){var f=s.querySelector('form'),tb=s.querySelector('tbody'),rows=Array.prototype.slice.call(tb.rows),only=false;"
      "var go=s.querySelector('.cmp-go'),rs=s.querySelector('.cmp-reset'),cnt=s.querySelector('.tool-count'),hint=s.querySelector('.tool-hint'),area=!!f.querySelector('select[name=pref]');"
      "function v(n){var e=f.querySelector('[name='+n+']:checked')||f.querySelector('select[name='+n+']');return e?e.value:''}"
      "function run(){var m=+v('m')||24,ph=v('phone'),b=v('b'),sp=+v('s'),l=v('l'),pf=v('pref'),c=v('c'),o=v('o'),shown=[];"
      "s.querySelector('.tool-y').textContent=m/12;rows.forEach(function(tr){var r=JSON.parse(tr.getAttribute('data-row'));var ok=true;"
      "ok=hit(r,b,sp,l,pf);if(c&&r.carrier!==c)ok=false;if(only&&!tr.querySelector('.cmp-ck').checked)ok=false;"
      "var e=tot(r,m,ph)/m;tr._e=e;tr._m=r.monthly;tr.querySelector('.tool-eff strong').textContent=yen(e);tr.hidden=!ok;tr.querySelector('.tool-best').hidden=true;if(ok)shown.push(tr)});"
      "shown.sort(function(a,b){return o==='mon'?a._m-b._m:a._e-b._e});shown.forEach(function(tr){tb.appendChild(tr)});rows.forEach(function(tr){if(tr.hidden)tb.appendChild(tr)});"
      "if(!s.hasAttribute('data-uneven')&&(pf||!area)){var es=shown.map(function(tr){return Math.round(tr._e)}),lo=Math.min.apply(null,es);if(Math.max.apply(null,es)>lo)shown.forEach(function(tr){tr.querySelector('.tool-best').hidden=Math.round(tr._e)!==lo})}"
      "function back(){var w=[];function n(s2,l2){return rows.filter(function(tr){return hit(JSON.parse(tr.getAttribute('data-row')),b,s2,l2,pf)}).length}"
      "[[sp,'速度',n(0,l)],[l,'回線',n(sp,'')],[sp&&l,'速度と回線',n(0,'')]].forEach(function(x){if(x[0]&&x[2]&&!(x[1]==='速度と回線'&&w.length))w.push('「'+x[1]+'」を「すべて」に戻すと'+x[2]+'件')});return w.length?w.join('、')+'を表示できます':'条件を変えて確かめてください'}"
      "function put(e,x){if(e.textContent!==x)e.textContent=x}put(cnt,shown.length+'件');put(hint,!shown.length?(only?'" + HINT_ONLY + "':area?'" + HINT_NONE + "'+back():'" + HINT_NONE_ROUTER + "'):(area&&!pf?'" + HINT_AREA + "':''))}"
      "f.addEventListener('change',run);tb.addEventListener('change',function(){var n=s.querySelectorAll('.cmp-ck:checked').length;go.disabled=!n;go.textContent=n?('選んだ'+n+'件だけ比べる'):'選んだものだけ比べる'});"
      "go.onclick=function(){only=true;rs.hidden=false;run()};rs.onclick=function(){only=false;rs.hidden=true;run()};"
      "s.addEventListener('click',function(e){var q=e.target.closest('.tool-q');if(!q)return;var t=q.nextElementSibling;if(t&&t.classList.contains('tool-tip')){t.remove();return}"
      "var p=document.createElement('span');p.className='tool-tip';p.textContent=q.getAttribute('data-note')||'月額×月数＋事務手数料＋工事費・端末代−公式の割引＋期間の途中でやめたときの解約金';q.after(p)});run()})})();</script>")

CSS = """
.tool{margin:28px 0;border:1.5px solid var(--navy);background:var(--box)}
.tool-h{background:var(--navy);color:#fff;padding:10px 16px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:4px 12px}
.tool-title{margin:0;font-weight:800;font-size:1.1rem}.tool-upd{margin:0;font-size:12px;opacity:.9}
.tool-lead{margin:12px 16px 8px;font-size:14.5px}
.tool-fs{display:grid;gap:6px;margin:0 16px 10px;padding:10px 12px;background:var(--stripe);border-radius:8px}
.tool-f{display:flex;flex-wrap:wrap;align-items:center;gap:4px 6px;font-size:14px}
.tool-f>span{flex:0 0 5.5em;font-weight:700;color:var(--muted);font-size:13px}
.tool-f label{display:inline-flex;align-items:center;gap:3px;padding:3px 10px;border:1px solid var(--line);border-radius:999px;background:var(--box);cursor:pointer}
.tool-f label:has(input:checked){border-color:var(--navy);background:var(--navy);color:#fff;font-weight:700}
.tool-f input[type=radio]{position:absolute;opacity:0;width:1px;height:1px}
.tool-f select{font:inherit;padding:4px 8px;border:1px solid var(--line);border-radius:6px;background:var(--box);color:var(--fg)}
.tool-bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 16px 8px;font-size:13px}
.tool-count{font-weight:800;color:var(--navy)}
.tool-msg{flex:1 1 16em;margin:0;font-size:13px;line-height:1.6}.tool-hint{color:var(--muted)}
.tool-uneven{margin:0 16px 10px;padding:8px 12px;border:1px solid var(--line);background:var(--stripe);font-size:13px;line-height:1.7}
.tool-svc small.tool-un{margin-top:2px;color:var(--fg);font-weight:700}
.tool-bar button{font:inherit;font-weight:700;padding:5px 14px;border-radius:999px;border:1.5px solid var(--navy);background:var(--box);color:var(--navy);cursor:pointer}
.tool-bar .cmp-go:not(:disabled){background:var(--navy);color:#fff}.tool-bar button:disabled{opacity:.5}
.tool-wrap{margin:0 16px;border-radius:0}
.tool-wrap table{min-width:640px}
.tool-wrap td{vertical-align:middle}
.tool-svc b{display:block;font-size:15px;line-height:1.4}.tool-svc small{display:block;color:var(--muted);font-size:12px}
.tool-ini{float:left;width:2em;height:2em;line-height:2em;margin:2px 8px 0 0;text-align:center;border-radius:6px;background:var(--stripe);border:1px solid var(--line);font-weight:800;color:var(--navy)}
.tool-best[hidden]{display:none}
.tool-svc{min-width:12.5em}
.tool-best{display:inline-block;margin:0 0 4px;padding:1px 10px;border-radius:999px;background:#C2410C;color:#fff;font-size:12px;font-weight:700}
.tool-wrap .num{text-align:right;white-space:nowrap;font-weight:700}
.tool-eff{background:var(--th-bg)}.tool-eff strong{font-size:1.2rem;color:var(--navy);background:none}
.tool-eff-h{background:var(--th-bg)}
.tool-q{margin-left:4px;min-width:24px;min-height:24px;padding:0 .35em;line-height:1.5;border-radius:999px;border:1px solid var(--line);background:var(--box);color:var(--muted);font-size:12px;cursor:pointer}
.tool-tip{display:block;margin-top:4px;font-size:12px;font-weight:400;text-align:left;white-space:normal;color:var(--muted)}
.tool-go{min-width:11em;text-align:center}
.tool-go .cta{display:block;padding:9px 10px;border-radius:999px;background:var(--cta);color:#fff;font-size:13.5px;text-decoration:none;box-shadow:0 2px 2px rgba(0,0,0,.1),0 6px 12px -4px rgba(0,0,0,.28)}
.tool-off{display:block;padding:8px 10px;border-radius:999px;border:1.5px solid var(--navy);color:var(--navy);font-size:13.5px;font-weight:700;text-decoration:none}
.tool-calc{margin:10px 16px 4px;font-size:12.5px;color:var(--muted);line-height:1.7}.tool-calc p{margin:0;font-weight:700}.tool-calc ul{margin:2px 0 0;padding-left:1.3em}.tool-calc li{margin:0 0 2px;font-size:inherit}
.tool-src{margin:0 16px 12px;font-size:12.5px}.tool-src summary{cursor:pointer;padding:5px 0;color:var(--muted)}
@media (max-width:640px){
.tool-wrap table{min-width:0}
.tool-wrap.stack tbody tr{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}
.tool-wrap.stack tbody tr td.st-h{grid-column:1/-1;padding-right:48px}
.tool-wrap.stack tbody td.num{display:block;text-align:center;padding:8px 4px;white-space:normal;border-right:1px dashed var(--line)}
.tool-wrap.stack tbody td.tool-eff{border-right:0;background:var(--th-bg)}
.tool-wrap.stack tbody td.num::before{display:block}
.tool-wrap.stack tbody td.tool-eff:has(.tool-tip){grid-column:1/-1}
.tool-wrap.stack tbody td.tool-go{grid-column:1/-1;display:block;min-width:0}
.tool-wrap.stack tbody td.tool-go::before{content:none}
}
@media (prefers-color-scheme:dark){.tool-h,.tool-f label:has(input:checked),.tool-bar .cmp-go:not(:disabled){color:#121417}}
"""
