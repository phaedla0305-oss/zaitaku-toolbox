"""X の投稿で、広告の表示（先頭の【PR】）が必ず付くかの検査。python tests/test_sns_pr.py でも pytest でも動く。
X の API には接続しない（送信の関数は差し替える）。"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from affteam import sns  # noqa: E402

CFG = {"sns": {"value_pr_keywords": ["ソフトバンク", "GMO"]}}


def test_pr_first_variants():
    for t in ["[PR] 本文", "PR：本文", "【広告】本文", "#PR 本文", "  【 PR 】本文", "本文 #PR", "本文 ＃広告", "本文 #pr"]:
        assert sns.pr_first(t) == "【PR】本文", t
    assert sns.pr_first("【PR】本文") == "【PR】本文"
    assert sns.pr_first("PRESSの話") == "【PR】PRESSの話"  # 先頭の単語の一部は消さない


def test_needs_pr_brand_variants():
    for t in ["ﾏｲIPの無料体験", "マイ IP の料金", "MyIP の違い", "ｾｶｲVPN", "セカイ VPN", "インターリンクに問い合わせ",
              "ソフトバンク光の値上げ", "https://example.com"]:
        assert sns.needs_pr(t, CFG), t
    assert not sns.needs_pr("帰省先で仕事をする前に、会社のルールを確かめる。", CFG)


def test_ready_text_keeps_pr_when_long():
    long = "マイIPの話。" + "あ" * 140
    assert sns.ready_text(long, CFG) is None  # 長すぎるときは【PR】を外して送らない
    ok = sns.ready_text("マイIPの話", CFG)
    assert ok == "【PR】マイIPの話"
    assert sns.ready_text("ルールを確かめる", CFG) == "ルールを確かめる"  # 名前もURLもなければ付けない


def test_post_x_refuses_without_pr(monkeypatch=None):
    for bad in ["マイIPの話\nhttps://zaitaku-toolbox.com/articles/x.html", "あ" * 141]:
        try:
            sns._post_x(bad)
        except ValueError:
            continue
        raise AssertionError(f"送ってしまう: {bad[:20]}")


def test_unposted_copies_are_sendable():
    """未投稿の告知文はすべて、記事URLを付けても280字相当以内で、先頭が【PR】になる。"""
    root = Path(__file__).resolve().parents[1]
    state = json.loads((root / "data" / "sns_posted.json").read_text(encoding="utf-8"))["posts"]
    for f in (root / "content" / "sns").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("url"):
            continue
        for n, t in enumerate(d.get("x_posts", [])):
            if n < state.get(d["slug"], 0):
                continue
            url = f"https://zaitaku-toolbox.com/articles/{d['slug']}.html?utm_source=x&utm_medium=social&utm_campaign={d['slug']}&utm_content=v{n + 1}"
            out = sns.ready_text(sns.pr_first(t) + "\n" + url)
            assert out and out.startswith("【PR】"), (d["slug"], n + 1)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
