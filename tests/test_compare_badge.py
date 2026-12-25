"""比較ツールの「最安」の札と0件の案内（UI-018、2026-12-26）"""
import json
import re
import shutil
import subprocess

import pytest

from affteam import tools


def _html(kind):
    return tools.render(kind, "x", lambda pid: f"<a>{pid}</a>")


def test_badge_starts_hidden_and_is_scoped_to_table():
    h = _html("hikari")
    assert h.count('class="tool-best" hidden>この表で実質月額が最安') == h.count("<tr data-row=")
    assert ">実質月額が最安<" not in h


def test_area_hint_only_for_hikari_and_count_is_announced():
    h, r = _html("hikari"), _html("router")
    assert tools.HINT_AREA in h and tools.HINT_AREA not in r
    for x in (h, r):
        assert re.search(r'role="status"><span class="tool-count">\d+件', x)


def test_js_waits_for_area_and_guides_when_empty():
    assert "(pf||!area)" in tools.JS
    assert tools.HINT_NONE in tools.JS and tools.HINT_AREA in tools.JS


NODE = shutil.which("node")
SIM = r"""
const h=require('fs').readFileSync(0,'utf8'),i=h.indexOf('@@JS@@');const html=h.slice(0,i),js=h.slice(i+6).replace(/<\/?script>/g,'');
const un=s=>s.replace(/&quot;/g,'"').replace(/&#x27;/g,"'").replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g,'&');
const el=()=>({textContent:'',hidden:true,disabled:true,checked:false,addEventListener(){}});
const rows=[...html.matchAll(/<tr data-row="([^"]*)"/g)].map(m=>{const p={'.tool-best':el(),'.cmp-ck':el(),'.tool-eff strong':el()};return{p,getAttribute:()=>un(m[1]),querySelector:q=>p[q],hidden:false}});
const st={m:'24',b:'戸建て',s:'0',l:'',pref:'',phone:'',o:'eff',c:''},has=n=>html.includes('name="'+n+'"');let ch;
const form={addEventListener:(e,f)=>ch=f,querySelector:q=>{const n=q.match(/name=(\w+)/)[1];return has(n)?{value:st[n]}:null}};
const parts={'form':form,'tbody':{rows,addEventListener(){},appendChild(){}},'.cmp-go':el(),'.cmp-reset':el(),'.tool-count':el(),'.tool-hint':el(),'.tool-y':el()};
const sec={hasAttribute:n=>html.includes(' '+n+' '),querySelector:q=>parts[q],querySelectorAll:()=>rows.map(r=>r.p['.cmp-ck']).filter(x=>x.checked),addEventListener(){}};
global.document={querySelectorAll:()=>[sec]};eval(js);
const snap=()=>({n:rows.filter(r=>!r.hidden).length,count:parts['.tool-count'].textContent,hint:parts['.tool-hint'].textContent,best:rows.filter(r=>!r.hidden&&!r.p['.tool-best'].hidden).length,stray:rows.filter(r=>r.hidden&&!r.p['.tool-best'].hidden).length});
const out={init:snap(),grid:[]};
for(const b of ['戸建て','マンション'])for(const s of ['0','1','10'])for(const l of ['','コラボ光','独自回線'])for(const pref of ['','東京都','京都府']){Object.assign(st,{b,s,l,pref});ch();out.grid.push({b,s,l,pref,...snap()})}
Object.assign(st,{b:'戸建て',s:'0',l:'',pref:'東京都'});ch();rows.find(r=>!r.hidden).p['.cmp-ck'].checked=true;parts['.cmp-go'].onclick();out.one=snap();
rows.forEach(r=>r.p['.cmp-ck'].checked=false);ch();out.none=snap();parts['.cmp-reset'].onclick();out.back=snap();
Object.assign(st,{c:'存在しない回線',b:'',s:'99',l:'存在しない回線'});ch();out.empty=snap();
console.log(JSON.stringify(out));
"""


def _sim(kind):
    r = subprocess.run([NODE, "-e", SIM], input=_html(kind) + "@@JS@@" + tools.JS, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.skipif(not NODE, reason="node がない")
def test_behaviour_hikari():
    o = _sim("hikari")
    assert o["init"]["best"] == 0 and o["init"]["hint"] == tools.HINT_AREA
    for g in o["grid"]:
        assert g["count"] == f'{g["n"]}件' and g["stray"] == 0
        if not g["n"]:
            assert g["hint"] == tools.HINT_NONE
        elif not g["pref"]:
            assert g["best"] == 0 and g["hint"] == tools.HINT_AREA
        else:
            assert g["hint"] == ""
        assert g["best"] == 0  # 計算の条件がそろうまで、光回線には「最安」を出さない
    assert any(not g["n"] for g in o["grid"])
    assert (o["one"]["n"], o["one"]["best"]) == (1, 0)
    assert o["none"]["n"] == 0 and o["none"]["hint"] == tools.HINT_ONLY
    assert o["back"]["n"] > 1 and o["back"]["best"] == 0


@pytest.mark.skipif(not NODE, reason="node がない")
def test_behaviour_router_keeps_badge():
    o = _sim("router")
    assert o["init"]["best"] >= 1 and o["init"]["hint"] == ""
    assert o["empty"]["n"] == 0 and o["empty"]["hint"] == tools.HINT_NONE_ROUTER
    assert "速度" not in tools.HINT_NONE_ROUTER and "地域" not in tools.HINT_NONE_ROUTER


def test_speed_label_matches_filter():
    assert 'value="1">1〜2.5ギガ<' in _html("hikari") and "sp===1&&r.speed>2.5" in tools.JS


def test_uncounted_rows_are_marked_and_explained():
    rows = tools.load("hikari")["plans"]
    n = sum(1 for r in rows if r.get("uncounted"))
    h, r = _html("hikari"), _html("router")
    assert n and h.count(tools.UNCOUNTED) == n and h.count(tools.UNEVEN) == 1 and " data-uneven " in h
    assert tools.UNEVEN not in r and "data-uneven" not in r
    for x in rows:  # 注記に「含めていない」と書いた解約時の費用がある行は、必ず印が付く
        if re.search(r"(支払う|途中解約の残り|その分|解約料の額|解約金|解約精算金|宅内工事費の精算)[^。]*含めていない", x.get("note", "")):
            assert x.get("uncounted"), x["service"]
    assert "その分も含めて計算" not in tools.load("hikari")["calc_note"]


def test_order_and_amounts_unchanged():
    rows = sorted(tools.load("hikari")["plans"], key=lambda x: tools.total(x, 24))
    h = _html("hikari")
    pos = [m.start() for m in re.finditer(r"<tr data-row=", h)]
    assert len(pos) == len(rows)
    for a, x in zip(pos, rows):
        assert tools._yen(tools.total(x, 24) / 24) in h[a:a + 6000]


def test_construction_fee_remainder_is_included():
    """工事費の分割割引は合計が工事費と同じで、途中解約の残りが総額に入る（Q-111、公式の額）"""
    rows = {(r["service"], r["building"]): r for r in tools.load("hikari")["plans"]}
    rest = {("ビッグローブ光 1ギガ", "戸建て"): 9504, ("ビッグローブ光 1ギガ", "マンション"): 9504,
            ("ビッグローブ光 10ギガ", "戸建て"): 0, ("GMOとくとくBB光 10ギガ", "戸建て"): 8712}
    for k, left in rest.items():
        r = rows[k]
        off = sum(d.get("once", 0) + d.get("monthly", 0) * d.get("months", 0) for d in r["discounts"])
        assert off == r["construction_fee"] and not r.get("uncounted")
        base = {**r, "construction_fee": 0, "discounts": []}
        assert tools.total(r, 24) - tools.total(base, 24) == left
        assert tools.total(r, 36) == tools.total(base, 36)
