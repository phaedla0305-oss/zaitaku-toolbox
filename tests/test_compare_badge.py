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
for(const b of ['戸建て','マンション'])for(const s of ['0','1','10'])for(const l of ['','コラボ光','独自回線'])for(const pref of ['',...PREFS]){Object.assign(st,{b,s,l,pref});ch();out.grid.push({b,s,l,pref,...snap()})}
Object.assign(st,{b:'戸建て',s:'0',l:'',pref:'東京都'});ch();rows.find(r=>!r.hidden).p['.cmp-ck'].checked=true;parts['.cmp-go'].onclick();out.one=snap();
rows.forEach(r=>r.p['.cmp-ck'].checked=false);ch();out.none=snap();parts['.cmp-reset'].onclick();out.back=snap();
Object.assign(st,{c:'存在しない回線',b:'',s:'99',l:'存在しない回線'});ch();out.empty=snap();
console.log(JSON.stringify(out));
"""


SIM = SIM.replace("...PREFS", json.dumps(tools.PREFS, ensure_ascii=False)[1:-1])


def _sim(kind):
    r = subprocess.run([NODE, "-e", SIM], input=_html(kind) + "@@JS@@" + tools.JS, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.skipif(not NODE, reason="node がない")
def test_behaviour_hikari():
    o = _sim("hikari")
    assert o["init"]["best"] == 0 and o["init"]["hint"] == tools.HINT_AREA
    plans = tools.load("hikari")["plans"]

    def n(g, **kw):  # 画面の絞り込みとは別に、データから数え直す
        g = {**g, **kw}
        ok = {"0": lambda v: True, "1": lambda v: v <= 2.5, "10": lambda v: v >= 5}[g["s"]]
        return sum(p["building"] == g["b"] and ok(p["speed_gbps"]) and g["l"] in ("", p["line"])
                   and (not g["pref"] or "全国" in p["area"] or g["pref"] in p["area"]) for p in plans)

    assert len(o["grid"]) == 2 * 3 * 3 * 48 == 864
    for g in o["grid"]:
        assert g["count"] == f'{g["n"]}件' and g["stray"] == 0 and g["n"] == n(g), g
        if not g["n"]:  # 戻し方は、本当に件数が増えるものだけを、正しい件数で案内する（2027-01-02、UI-024）
            assert g["hint"].startswith(tools.HINT_NONE) and "契約できる回線がないという意味ではありません" in g["hint"]
            shown = dict(re.findall(r"「(速度|回線)」を「すべて」に戻すと(\d+)件", g["hint"]))
            want = {k: str(v) for k, v in {"速度": n(g, s="0") if g["s"] != "0" else 0, "回線": n(g, l="") if g["l"] else 0}.items() if v}
            assert shown == want and want, g
        elif not g["pref"]:
            assert g["best"] == 0 and g["hint"] == tools.HINT_AREA
        else:
            assert g["hint"] == ""
        assert g["best"] == 0  # 計算の条件がそろうまで、光回線には「最安」を出さない
    assert any(not g["n"] for g in o["grid"])
    assert all(g["n"] >= 4 for g in o["grid"] if g["b"] == "マンション" and g["s"] == "10" and g["l"] != "独自回線")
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


def test_unsure_rows_are_marked_and_explained():
    rows = tools.load("hikari")["plans"]
    n = sum(1 for r in rows if r.get("unsure"))
    h, r = _html("hikari"), _html("router")
    assert n and h.count(tools.UNSURE) == n and h.count(tools.UNEVEN) == 1 and " data-uneven " in h
    assert tools.UNEVEN not in r and "data-uneven" not in r
    for x in rows:  # 未確認の条件がある行は印が付き、何が未確認かを書く。解約時の費用を外した行は残さない
        assert bool(x.get("unsure")) == ("未確認：" in x.get("note", "")), x["service"]
        assert not re.search(r"(途中解約の残り|解約料の額|解約金|解約精算金|宅内工事費の精算)[^。]*含めていない", x.get("note", "")), x["service"]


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
        assert off == r["construction_fee"] and not r.get("unsure")
        base = {**r, "construction_fee": 0, "discounts": []}
        assert tools.total(r, 24) - tools.total(base, 24) == left
        assert tools.total(r, 36) == tools.total(base, 36)


TERMS = (12, 24, 36, 48, 60)


def test_end_fee_totals_match_official_amounts():
    """使う期間の最後の月に解約したときの総額（Q-111、2026-12-27 に公式で確認した額）"""
    rows = {(r["service"], r["building"]): r for r in tools.load("hikari")["plans"]}
    # 月ごとの支払いを足し上げた額と一致すること
    def paid(m, fee, first=0):
        return first + sum(fee(i) for i in range(1, m + 1))
    y = lambda a, b, c: lambda i: 0 if i == 1 else a if i <= 24 else b if i <= 48 else c
    bbiq = lambda base, low: lambda i: 0 if i == 1 else low if i <= 12 else base
    eo = lambda i: 3280 if i <= 12 else 5500
    simple = lambda i: 0 if i <= 6 else 500 if i <= 12 else 5500
    eo_left = lambda m: 29700 - sum(1249 if i == 2 else 1237 for i in range(2, min(m - 1, 25) + 1))
    bb_left = lambda m: max(43560 - 1210 * (m - 1), 0)
    for m in TERMS:
        renew, bb_free = m % 24 == 0, m == 36
        want = {
            ("ピカラ光ねっと 1G ホーム", "戸建て"): paid(m, y(4950, 4840, 4730)) + (0 if renew else y(4950, 4840, 4730)(m)) + (12540 if m == 12 else 0),
            ("ピカラ光ねっと 1G マンション", "マンション"): paid(m, y(3740, 3740, 3608)) + (0 if renew else y(3740, 3740, 3608)(m)) + (12540 if m == 12 else 0),
            ("ピカラ光ねっと 10G ホーム", "戸建て"): paid(m, y(6600, 6490, 6380)) + (0 if renew else y(6600, 6490, 6380)(m)) + (12540 if m == 12 else 0),
            ("BBIQ 1ギガ ホーム", "戸建て"): paid(m, bbiq(5830, 3300), 880) + bb_left(m) + (0 if bb_free else 5830),
            ("BBIQ 10ギガ ホーム", "戸建て"): paid(m, bbiq(6820, 4290), 880) + bb_left(m) + (0 if bb_free else 6820),
            ("eo光ネット 1ギガ", "戸建て"): paid(m, eo, 3300) + eo_left(m) + (5000 if m <= 24 else 0),
            ("eo光 シンプルプラン 10ギガ", "戸建て"): paid(m, simple, 3300) + eo_left(m),
        }
        for k, v in want.items():
            assert tools.total(rows[k], m) == v, (k, m)
    assert tools.total(rows[("BBIQ 1ギガ ホーム", "戸建て")], 24) == 128700
    assert tools.total(rows[("BBIQ 10ギガ ホーム", "戸建て")], 24) == 152460


def test_half_yen_rounds_up_like_js():
    assert [tools._yen(x) for x in (0.5, 1.5, 2.5, 5362.5, 5363.5)] == ["1円", "2円", "3円", "5,363円", "5,364円"]


@pytest.mark.skipif(not NODE, reason="node がない")
@pytest.mark.parametrize("kind,terms", [("hikari", TERMS), ("router", TERMS), ("hikari", (6, 7, 30))])
def test_js_total_and_rounding_match_python(kind, terms):
    """ブラウザの計算と、最初に出す計算が、期間・スマホの全部の組で同じ円になる"""
    # 6・7・30か月は、途中で始まる割引の確認用。解約時の費用を5つの期間で決めている行は除く
    rows = [r for r in tools.load(kind)["plans"] if terms is TERMS or not r.get("end_fee")]
    phones = [""] + sorted({k for r in rows for k in (r.get("smartphone_set") or {})})
    body = tools.JS.replace("<script>(function(){", "", 1)
    src = body[:body.index("document.querySelectorAll")] + (
        "const d=JSON.parse(require('fs').readFileSync(0,'utf8'));"
        "console.log(JSON.stringify(d.rows.map(r=>d.terms.map(m=>d.phones.map(p=>yen(tot(r,m,p)/m))))))")
    got = subprocess.run([NODE, "-e", src], input=json.dumps({"rows": rows, "terms": terms, "phones": phones}, ensure_ascii=False),
                         capture_output=True, text=True, encoding="utf-8")
    assert got.returncode == 0, got.stderr
    assert json.loads(got.stdout) == [[[tools._yen(tools.total(r, m, p) / m) for p in phones] for m in terms] for r in rows]


@pytest.mark.parametrize("months,times", [(6, 0), (7, 1), (24, 18), (30, 24), (36, 24)])
def test_softbank_discount_starts_in_month_7(months, times):
    """工事費の割引は課金開始月から7か月目に始まる（2027-01-02、公式 STEP04）。4行とも同じ"""
    rows = [p for p in tools.load("hikari")["plans"] if p["service"].startswith("SoftBank 光＋")]
    assert len(rows) == 4
    for p in rows:
        pen = 0 if months % 24 == 0 else p["penalty"]
        assert tools.total(p, months) == p["monthly"] * months + 4950 + 47520 - 1980 * times + pen
        assert all(x in p["note"] for x in ("7か月目に始まる", "同時に申し込み", "180日以内", "他社の回線を使っている場合だけ"))
        assert ("なしは5,280円" in p["note"]) == (p["speed_gbps"] == 1 and p["building"] == "マンション")


def test_router_and_month_notes():
    d = tools.load("hikari")
    for p in d["plans"]:
        if p["service"].startswith("ビッグローブ光") or p["service"] == "ドコモ光 10ギガ":
            assert "ルーターは別途必要で、この試算に含めていない" in p["note"], p["service"]
        if p["service"] == "GMOとくとくBB光 10ギガ":
            assert "発送月は無料。試算では無料の月を引かず、使う月数の全部に入れている" in p["note"] and p["monthly"] == 5940 + 390
    assert "どの月も1か月分の料金で数えた概算" in d["calc_note"]


def test_mansion_10g_uses_own_conditions():
    """戸建ての写しにしない：工事費・解約金・提供の条件は集合住宅のもの（2027-01-02、各社の公式）"""
    m = {p["service"]: p for p in tools.load("hikari")["plans"] if p["building"] == "マンション" and p["speed_gbps"] >= 5}
    assert set(m) == {"ドコモ光 10ギガ", "SoftBank 光＋ 10ギガ", "ビッグローブ光 10ギガ", "GMOとくとくBB光 10ギガ", "NURO 光 10ギガ（M）"}
    g = m["GMOとくとくBB光 10ギガ"]
    assert tools.total(g, 24) == 6330 * 24 + 3300 + 8316 and tools.total(g, 36) == 6330 * 36 + 3300
    b = m["ビッグローブ光 10ギガ"]
    assert tools.total(b, 24) == 6270 * 24 + 1100
    assert tools.total(m["ドコモ光 10ギガ"], 24) == 6380 * 24 - 3410 * 12 + 4950 + 28600
    assert tools.total(m["SoftBank 光＋ 10ギガ"], 24) == 183150 and "（S）は選べない" in m["SoftBank 光＋ 10ギガ"]["note"]
    u = m["NURO 光 10ギガ（M）"]  # 24か月目の残り＝55,000−1,555−1,527×23
    assert tools.total(u, 24) == (5720 - 2740) * 24 + 6050 + 18324 + 4193 and "40戸以上" in u["note"]
    for s in ("NURO 光（M）", "NURO 光 10ギガ（M）"):  # 棟設備利用手数料は同額の割引と相殺。初期費用にも総額にも足さない
        p = next(x for x in tools.load("hikari")["plans"] if x["service"] == s)
        assert "棟設備利用手数料11,000円" in p["note"] and p["admin_fee"] + p["construction_fee"] == 61050
    h = _html("hikari")
    assert "2026年12月13日（各社の公式サイト。SoftBank 光＋とNURO 光、マンションの10ギガは2027年1月2日に再確認）" in h and "再確認" not in _html("router").split("tool-lead")[0]
    assert all(p["admin_fee"] == 6050 for p in tools.load("hikari")["plans"] if p["service"].startswith("NURO"))
