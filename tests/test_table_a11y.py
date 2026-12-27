"""表と比較ツールの読み上げ用の名前（2026-12-28）。見出しセルの scope と、行ごとに違うボタン・リンクの名前を確かめる。"""
import re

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
