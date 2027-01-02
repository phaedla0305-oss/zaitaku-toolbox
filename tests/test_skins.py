"""4サイトの見た目（affteam/skins/）の決まりを守っているか（2026-12-28 の全面刷新）"""
import re
import unicodedata
from pathlib import Path

import pytest
import yaml

from affteam import build, skins

ROOT = Path(__file__).resolve().parents[1]
SITES = {"zaitaku": ROOT, **{s: ROOT / "properties" / s for s in ("jikka", "shikaku", "soumu")}}


def _cfg(site):
    return yaml.safe_load((SITES[site] / "config.yaml").read_text(encoding="utf-8"))


def _slugs(site):
    return {p.stem for p in (SITES[site] / "content" / "articles").glob("*.md")}


@pytest.mark.parametrize("site", SITES)
def test_menu_goes_back_to_home_from_other_pages(site, monkeypatch):
    """トップの中の場所（#…）へのメニューは、運営者情報など同じ階層のページからもトップへ戻る"""
    cfg = _cfg(site)
    monkeypatch.setattr(build, "_SKIN", skins.load(cfg["site"]["design"]["skin"])[0])
    head = lambda h: re.findall(r'href="([^"]*#[^"]+)"', h.split('<header class="site-header">')[1].split("</header>")[0])
    about = head(build._page(cfg, "t", "d", "<p>x</p>", "", path="about.html"))
    assert about and all(u.startswith("./#") for u in about)
    assert all(u.startswith("../#") for u in head(build._page(cfg, "t", "d", "x", "../", path="articles/a.html", framed=True)))
    assert all(u.startswith("#") for u in head(build._page(cfg, "t", "d", "x", "", framed=True)))


@pytest.mark.parametrize("site", SITES)
def test_home_slugs_exist(site):
    """トップに並べる記事はすべて実在し、メニューの #場所 もトップにある"""
    cfg, slugs = _cfg(site)["site"], _slugs(site)
    used = {x for e in cfg.get("entry_points", []) for x in e.get("slugs", [])}
    text = yaml.safe_dump(cfg.get("home") or {}, allow_unicode=True)
    used |= set(re.findall(r"slug: (\S+)", text)) | {x for k in ("stages", "certs") for e in (cfg.get("home") or {}).get(k, []) for x in e["slugs"]}
    if site == "soumu":
        used |= set(cfg["home"]["short"]) | set(cfg["home"]["words"])
    assert used and used <= slugs, used - slugs
    mod = skins.load(site)[0]
    used = {s[3] for s in getattr(mod, "SPOTS", [])}
    assert used <= slugs, used - slugs


def test_soumu_search_examples_have_an_answer():
    """検索の例は、題・キーワード・言い換え・章の見出しのどれかに言葉がある記事が必ずある"""
    n = lambda s: re.sub(r"\s", "", unicodedata.normalize("NFKC", s).lower())
    home = _cfg("soumu")["site"]["home"]
    docs = {p.stem: n(p.read_text(encoding="utf-8")) + n("".join(home["words"].get(p.stem, []))) for p in (SITES["soumu"] / "content" / "articles").glob("*.md")}
    for x in home["examples"]:
        assert any(n(x) in d for d in docs.values()), x
    assert "ドメインの更新" in home["words"]["kaisha-domain-kigen-meigi"]


def test_unknown_skin_stops():
    with pytest.raises(SystemExit):
        skins.load("nai")


@pytest.mark.parametrize("prefix", ["", "../", "/"])
def test_css_url_has_version(prefix, monkeypatch):
    """CSSの中身が変わるとURLも変わる。トップ・下の階層・404（絶対パス）のどこでも同じ版を指す"""
    cfg = _cfg("jikka")
    monkeypatch.setattr(build, "_SKIN", skins.load("jikka")[0])
    monkeypatch.setattr(build, "_CSS_VER", "?v=" + build._css_hash("a"))
    assert f'<link rel="stylesheet" href="{prefix}style.css?v={build._css_hash("a")}">' in build._page(cfg, "t", "d", "x", prefix)
    assert build._css_hash("a") == build._css_hash("a") != build._css_hash("b")


def test_kept_heading_id():
    """見出しを直して {#旧ID} を付けたとき、総務の検索の見出しに記法が出ず、旧IDへ飛べる"""
    import markdown
    from affteam.build import slugify_unicode
    for ext in (["attr_list", "toc"], ["tables", "fenced_code", "attr_list", "toc"]):
        md = markdown.Markdown(extensions=ext, extension_configs={"toc": {"toc_depth": "2", "slugify": slugify_unicode}})
        html_ = md.convert("## 新しい見出し {#旧い見出し}\n\n本文")
        assert '<h2 id="旧い見出し">新しい見出し</h2>' in html_
        assert [(t["id"], t["name"]) for t in md.toc_tokens] == [("旧い見出し", "新しい見出し")]


def test_article_headings_have_no_marker_in_context(monkeypatch):
    """記事の全見出しについて、検索用の見出しに {# が残らない"""
    cfg = _cfg("soumu")
    arts = [{"slug": "a", "title": "題", "desc": "", "keyword": "", "date": "2026-12-01", "updated": "", "body": "## 新 {#旧}\n\n本文"}]
    monkeypatch.setattr(build, "_SKIN", skins.load("soumu")[0])
    build._context(cfg, arts)
    assert arts[0]["heads"] == [["旧", "新"]]


def test_soumu_logo_breaks_between_words_without_changing_the_name():
    """文字を大きくしたときは「ひとり｜総務のIT」で折る。読み上げる名前は変えない（2027-01-02）"""
    from affteam.skins import soumu
    for name in ("ひとり総務のIT", "総務メモ"):
        h = soumu.logo(name)
        assert re.sub(r"<[^>]+>", "", h) == name
    assert "<span>ひとり</span><span>総務のIT</span>" in soumu.logo("ひとり総務のIT")
