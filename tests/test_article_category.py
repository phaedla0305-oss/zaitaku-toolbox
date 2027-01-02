"""原稿の category で分類を指定できること。語だけで判定すると、ホームルーターの記事が「Wi-Fi 7」でフリーWi-Fiに入る"""
from affteam import design
from affteam.config import ROOT, parse_front_matter


def test_category_in_front_matter_wins():
    a = {"keyword": "WiMAX L14 テレワーク Wi-Fi7", "title": "WiMAX L14"}
    assert design.category(a)[0] == "cafe"
    assert design.category({**a, "category": "router"})[0] == "router"
    assert design.category({**a, "category": "ない分類"})[0] == "cafe"


def test_wimax_l14_is_on_the_home_router_shelf():
    meta, _ = parse_front_matter((ROOT / "content/articles/wimax-l14-telework-wifi7-company-pc.md").read_text(encoding="utf-8"))
    assert design.category(meta)[0] == "router"
    assert '"category": meta.get("category", "")' in (ROOT / "affteam/build.py").read_text(encoding="utf-8")  # ビルドまで届く
