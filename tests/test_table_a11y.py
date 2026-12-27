"""表と比較ツールの読み上げ用の名前（2026-12-28）。見出しセルの scope と、行ごとに違うボタン・リンクの名前を確かめる。"""
import re

import pytest

from affteam import tools, visual


def test_scope_heads_only_in_thead_and_once():
    body = '<table><thead><tr><th>項目</th><th class="x">内容</th><th scope="col">済</th></tr></thead><tbody><tr><th>行</th><td>値</td></tr></tbody></table>'
    out = visual.scope_heads(body)
    assert out.count('scope="col"') == 3
    assert "<tbody><tr><th>行</th>" in out          # 本体の行見出しは変えない
    assert "<thead>" in out                          # thead を th と取り違えない
    assert visual.scope_heads(out) == out            # 2回かけても増えない


def test_tool_buttons_and_sources_have_row_names():
    page = tools.render("hikari", "x", lambda pid: "")
    assert page
    names = re.findall(r'class="tool-q" aria-label="([^"]+)"', page)
    assert names and all(n.endswith("：計算の内訳") and len(n) > len("：計算の内訳") for n in names)
    links = re.findall(r'<a [^>]*>公式</a>', page)
    assert links and all(re.search(r'aria-label="[^"]+の公式ページ\d+"', a) for a in links)


@pytest.mark.parametrize("kind", sorted(tools.TITLES))
def test_tool_names_are_unique_for_every_row(kind):
    """比較チェック・計算ボタン・公式出典の読み上げ名を全件数え、1つも重ならないことを確かめる（2026-12-28、#616 の実地検証）。"""
    plans = tools.load(kind)["plans"]
    page = tools.render(kind, "x", lambda pid: "")
    found = {
        "check": re.findall(r'class="cmp-ck" aria-label="([^"]+)"', page),
        "calc": re.findall(r'class="tool-q" aria-label="([^"]+)"', page),
        "source": re.findall(r'aria-label="([^"]+の公式ページ\d+)"', page),
    }
    want = {"check": len(plans), "calc": len(plans), "source": sum(len(p.get("sources", [])) for p in plans)}
    for key, names in found.items():
        assert len(names) == want[key], (kind, key)
        assert len(set(names)) == len(names), (kind, key, sorted({n for n in names if names.count(n) > 1}))
