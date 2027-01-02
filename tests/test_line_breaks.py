"""見出しの長い語の折り返し（<wbr>）が、文字・ID・リンク先・本文を変えないこと"""
import re
from pathlib import Path

from affteam.build import _heading_breaks
from affteam.skins import core

ROOT = Path(__file__).resolve().parents[1]


def test_wbr_only_inside_headings():
    src = ('<h2 id="訓練前キャリアコンサルティングとは">訓練前キャリアコンサルティングとは</h2>'
           '<p>訓練前キャリアコンサルティングを受けます。<a href="#訓練前キャリアコンサルティングとは">開く</a></p>')
    out = _heading_breaks(src)
    assert '<h2 id="訓練前キャリアコンサルティングとは">訓練前キャリア<wbr>コンサルティングとは</h2>' in out
    assert out.count("<wbr>") == 1
    assert out.replace("<wbr>", "") == src


def test_heading_attributes_are_kept():
    src = '<h1 class="a" title="キャリアコンサルタント養成講習"><span>キャリアコンサルタント養成講習</span>の比べ方</h1>'
    out = _heading_breaks(src)
    assert 'title="キャリアコンサルタント養成講習"' in out
    assert re.sub(r"<wbr>", "", out) == src


def test_keep_words_are_not_split():
    src = '<h2 id="x">今の機種から買い替える必要はある？</h2><p>買い替えは急がない</p>'
    out = _heading_breaks(src)
    assert '<span class="nb">買い替え</span>る必要' in out
    assert out.endswith('<p>買い替えは急がない</p>')


def test_pr_label_breaks_at_phrases():
    assert re.search(r"\.pr\{[^}]*word-break:keep-all", core.CSS)


def test_wimax_article_is_not_on_the_free_wifi_shelf():
    """原稿の category が、ビルドした記事ページの分類名まで届くこと"""
    text = (ROOT / "content" / "articles" / "wimax-l14-telework-wifi7-company-pc.md").read_text(encoding="utf-8")
    assert "\ncategory: router\n" in text
    assert '"category": meta.get("category", "")' in (ROOT / "affteam" / "build.py").read_text(encoding="utf-8")
