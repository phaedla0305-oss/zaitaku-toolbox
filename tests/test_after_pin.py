"""トップの季節の入口が、期限を過ぎたら題と記事を切り替えるか（2026-12-29）"""
from affteam.skins import zaitaku

E = {"title": "年末年始", "slugs": ["a"], "pin_until": "2027-01-04", "after_pin": {"title": "引っ越し", "slugs": ["b"]}}


def test_switches_after_pin_until():
    assert zaitaku.after_pin(E, "2027-01-04")["title"] == "年末年始"  # 当日まではそのまま
    late = zaitaku.after_pin(E, "2027-01-05")
    assert (late["title"], late["slugs"]) == ("引っ越し", ["b"])
    assert E["title"] == "年末年始"                                   # 元の設定は書き換えない


def test_without_after_pin_is_unchanged():
    e = {"title": "回線", "slugs": ["a"]}
    assert zaitaku.after_pin(e, "2027-01-05") is e
