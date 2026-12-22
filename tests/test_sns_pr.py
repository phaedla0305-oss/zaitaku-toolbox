"""X の投稿で、広告の表示（先頭の「【PR】」）が必ず付くかの検査。python tests/test_sns_pr.py でも pytest でも動く。
X には絶対に接続しない：tweepy・requests_oauthlib を偽物に差し替え、ネットワークの接続も止めたうえで、
送信の入口（sns._post_x）を通して「送るもの・送らないもの」を確かめる。"""
import json
import socket
import sys
import types
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from affteam import sns  # noqa: E402

CFG = {"site": {"url": "https://zaitaku-toolbox.com"}, "sns": {"value_pr_keywords": ["ソフトバンク", "GMO"]}}


class _FakeClient:
    sent: list = []

    def __init__(self, **kw):
        pass

    def create_tweet(self, text, **kw):
        _FakeClient.sent.append(text)
        return types.SimpleNamespace(data={"id": "0"})


def _no_network(*a, **k):
    raise AssertionError("テスト中にネットワークへ接続しようとした")


def _sandbox():
    """X への送信とネットワークを止める。返り値は with で使う。"""
    fake = types.ModuleType("tweepy")
    fake.Client = _FakeClient
    env = {k: "dummy" for k in ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET")}
    return [mock.patch.dict(sys.modules, {"tweepy": fake, "requests_oauthlib": types.ModuleType("requests_oauthlib")}),
            mock.patch.dict("os.environ", env),
            mock.patch.object(socket.socket, "connect", _no_network),
            mock.patch.object(sns, "_upload_video", _no_network)]


def _send(text):
    ps = _sandbox()
    for p in ps:
        p.start()
    try:
        _FakeClient.sent = []
        try:
            sns._post_x(text)
        except ValueError:
            return None
        return list(_FakeClient.sent)
    finally:
        for p in reversed(ps):
            p.stop()


def test_pr_first_variants():
    for t in ["[PR] 本文", "PR：本文", "【広告】本文", "#PR 本文", "  【 PR 】本文", "本文 #PR", "本文 ＃広告", "本文 #pr",
              "PR｜本文 #広告", "PR｜PR｜本文", "PR｜[PR] 本文 #PR"]:
        assert sns.pr_first(t) == "【PR】本文", (t, sns.pr_first(t))
    assert sns.pr_first("【PR】本文") == "【PR】本文"
    assert sns.pr_first("PRESSの話") == "【PR】PRESSの話"  # 先頭の単語の一部は消さない
    # 連結：pr_first した文にURLを足して、もう一度確かめても【PR】は1つ
    joined = sns.ready_text(sns.pr_first("マイIPの話 #PR") + "\nhttps://zaitaku-toolbox.com/articles/a.html", CFG)
    assert joined.count("【PR】") == 1 and joined.startswith("【PR】マイIPの話\n"), joined


def test_needs_pr_variants():
    for t in ["ﾏｲIPの無料体験", "マイ IP の料金", "MyIP の違い", "ｾｶｲVPN", "セカイ VPN", "インターリンクに問い合わせ",
              "ソフトバンク光の値上げ", "https://example.com", "HTTPS://EXAMPLE.COM", "ｈｔｔｐｓ：／／ｅｘａｍｐｌｅ．ｃｏｍ",
              "Http://example.com"]:
        assert sns.needs_pr(t, CFG), t
    assert not sns.needs_pr("帰省先で仕事をする前に、会社のルールを確かめる。", CFG)


def test_x_len_counts_uppercase_url_as_23():
    assert sns._x_len("HTTPS://zaitaku-toolbox.com/" + "a" * 100) == 23
    # URL の直後に改行なしで日本語が続いても、本文を URL に含めない（過小計算しない）
    assert sns._x_len("https://example.com。" + "あ" * 148) == 23 + 2 + 296


def test_url_destinations():
    ok = ["【PR】記事\nhttps://zaitaku-toolbox.com/articles/a.html?utm_source=x", "【PR】note\nhttps://note.com/zaitaku_toolbox/n/abc",
          "ルールを確かめる"]
    for t in ok:
        assert sns.url_ok(t, CFG), t
    for t in ["【PR】マイIP https://px.a8.net/x", "【PR】https://www.interlink.or.jp/service/myip/", "【PR】px.a8.net/svt/ejp?a8mat=x",
              "【PR】ＨＴＴＰＳ：／／ｐｘ．ａ８．ｎｅｔ／ｘ", "【PR】https://zaitaku-toolbox.com.evil.example/a"]:
        assert not sns.url_ok(t, CFG), t
        assert sns.ready_text(t, CFG) is None, t
    # マイIPの名前を出す投稿は、自サイトの記事への案内だけ（note・トップ・中継ページ /go/ は不可）
    assert sns.url_ok("【PR】マイIPの比較\nhttps://zaitaku-toolbox.com/articles/sekai-vpn-myip-difference.html?utm_source=x", CFG)
    for t in ["【PR】マイIP https://note.com/zaitaku_toolbox/n/abc", "【PR】マイIP https://zaitaku-toolbox.com/go/myip",
              "【PR】ﾏｲIP https://zaitaku-toolbox.com/?utm_source=x", "【PR】記事 https://zaitaku-toolbox.com/go/myip.html",
              "【PR】記事 https://[abc/x"]:
        assert not sns.url_ok(t, CFG), t
        assert sns.ready_text(t, CFG) is None, t
    # 明示済みで URL・案件なしの文の末尾タグも整理する
    assert sns.ready_text("【PR】本文 #広告", CFG) == "【PR】本文"
    assert sns.ready_text("本文 #PR", CFG) == "【PR】本文"
    # スキームのない自サイトの URL も広告として扱い、無印で出さない
    bare = sns.ready_text("記事はこちら zaitaku-toolbox.com/articles/a.html", CFG)
    assert bare and bare.startswith("【PR】"), bare


def test_ready_text_keeps_pr_when_long():
    assert sns.ready_text("マイIPの話。" + "あ" * 140, CFG) is None  # 長すぎるときは【PR】を外して送らない
    assert sns.ready_text("マイIPの話", CFG) == "【PR】マイIPの話"
    assert sns.ready_text("ルールを確かめる", CFG) == "ルールを確かめる"  # 名前もURLもなければ付けない


def test_send_boundary_refuses_and_allows():
    """送信の入口を通す。広告で【PR】がないもの・長すぎるものは送られず、正しいものだけが（偽の）X に渡る。"""
    for bad in ["マイIPの話\nhttps://zaitaku-toolbox.com/articles/x.html", "本文\nHTTPS://zaitaku-toolbox.com/x.html",
                "[PR] マイIPの話", "PR｜マイIPの話", "あ" * 141, "【PR】マイIP https://px.a8.net/x",
                "記事 zaitaku-toolbox.com/articles/a.html", "【PR】マイIP https://note.com/x/n/abc",
                "【PR】マイIP https://zaitaku-toolbox.com/go/myip"]:
        assert _send(bad) is None, bad[:20]
    good = "【PR】マイIPの話\nhttps://zaitaku-toolbox.com/articles/x.html"
    assert _send(good) == [good]


def test_unposted_copies_are_sendable():
    """未投稿の告知文はすべて、記事URLを付けても280字相当以内で、先頭が【PR】になり、送信の入口を通る。"""
    root = Path(__file__).resolve().parents[1]
    state = json.loads((root / "data" / "sns_posted.json").read_text(encoding="utf-8"))["posts"]
    for f in (root / "content" / "sns").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        for n, t in enumerate(d.get("x_posts", [])):
            if n < state.get(d["slug"], 0):
                continue
            url = d.get("url") or f"https://zaitaku-toolbox.com/articles/{d['slug']}.html?utm_source=x&utm_medium=social&utm_campaign={d['slug']}&utm_content=v{n + 1}"
            out = sns.ready_text(sns.pr_first(t) + "\n" + url)
            assert out and out.startswith("【PR】") and out.count("【PR】") == 1, (d["slug"], n + 1)
            assert _send(out) == [out], (d["slug"], n + 1)


def test_unposted_value_and_video_are_sendable():
    """未投稿の役立つ投稿（リンクなし）と動画付きの告知も、送信の入口を通る形にできる。"""
    root = Path(__file__).resolve().parents[1]
    for p in json.loads((root / "data" / "sns_value_posts.json").read_text(encoding="utf-8")).get("posts", []):
        if p.get("posted") or not p.get("text") or "http" in p["text"].lower():
            continue
        out = sns.ready_text(p["text"])
        assert out and _send(out) == [out], p["text"][:20]
    vf = root / "data" / "sns_video_posts.json"
    for i, p in enumerate(json.loads(vf.read_text(encoding="utf-8")).get("posts", []) if vf.exists() else []):
        if p.get("posted"):
            continue
        out = sns.ready_text(sns.pr_first(p["text"]) + f"\nhttps://zaitaku-toolbox.com/articles/{p['slug']}.html?utm_content=video{i + 1}")
        assert out and out.startswith("【PR】"), p["slug"]


def test_old_labels_become_one_new_label():
    """旧形式（PR｜・文末の #PR / #広告・(PR)・（広告）・[PR]・ＰＲ｜）は、先頭の「【PR】」1つにそろう。"""
    for t in ["【PR】本文", "本文 #PR", "本文 #広告", "本文(PR)", "本文（PR）", "(PR)本文", "（広告）本文", "【PR】本文(PR) #PR",
              "PR｜本文", "PR｜PR｜本文", "ＰＲ｜本文", "PR | 本文", "【PR】PR｜本文 #広告"]:
        assert sns.pr_first(t) == "【PR】本文", (t, sns.pr_first(t))
        assert sns.ready_text(t, CFG) == "【PR】本文", (t, sns.ready_text(t, CFG))
    assert sns.PR_LABEL == "【PR】"
    # 文中の（広告）などの説明は本文なので残す。URL の前の改行も保つ
    t = "Amazonのリンク（広告）を含みます。手順をまとめました #PR"
    assert sns.pr_first(t) == "【PR】Amazonのリンク（広告）を含みます。手順をまとめました"
    assert sns.pr_first("本文(PR)\nhttps://zaitaku-toolbox.com/articles/a.html") == "【PR】本文\nhttps://zaitaku-toolbox.com/articles/a.html"
    assert sns.ready_text("本文(PR)\nhttps://zaitaku-toolbox.com/articles/a.html", CFG) == "【PR】本文\nhttps://zaitaku-toolbox.com/articles/a.html"
    assert sns.pr_first("1行目\n2行目 #PR\nhttps://note.com/x/n/a") == "【PR】1行目\n2行目\nhttps://note.com/x/n/a"
    for t in ["本文 ＃ＰＲ", "本文 ＃PR", "本文 #ＰＲ", "本文　#広告"]:
        assert sns.pr_first(t) == "【PR】本文", (t, sns.pr_first(t))
    assert sns.ready_text("リンク（広告）を含む記事の要点", CFG) == "リンク（広告）を含む記事の要点"  # 文中だけなら表示を足す対象を広げない
    assert sns.ready_text("PRESSの話", CFG) == "PRESSの話"  # 広告でない普通の文は変えない
    assert sns.ready_text("今日の作業のコツ", CFG) == "今日の作業のコツ"
    # 検査：内部のタグ・旧形式・新形式のどれも広告表示として扱う
    from affteam.compliance import PR_IN_SNS
    for t in ["本文 #PR", "本文 #広告", "【PR】本文", "PR｜本文", "本文（PR）"]:
        assert PR_IN_SNS.search(t), t
    for t in ["PRESSの話", "本文", "記事のPR｜は文中"]:
        assert not PR_IN_SNS.search(t), t


def test_reply_matches_body_regardless_of_label():
    """返信先の照合は、先頭の表示（旧PR｜・新【PR】・なし）を無視して本文で一致させる。閾値・期間・返信済みはそのまま。"""
    import datetime as d
    from affteam import sns_reply as r
    now = d.datetime(2026, 12, 21, 12, tzinfo=d.timezone.utc)
    body = "ソフトバンク光の値上げ、対象かどうかは契約内容の画面で確かめられます。手順をまとめました"
    values = [{"slug": "a", "text": body}]
    for shown in [body, "【PR】" + body, "PR｜" + body]:
        tw = [{"id": "1", "text": shown, "created_at": now, "impressions": 500}]
        hit = r.pick(tw, values, set(), now, 200, 3)
        assert hit and hit[1]["slug"] == "a", shown
        assert r.pick(tw, values, {"1"}, now, 200, 3) is None  # 返信済み
        assert r.pick(tw, values, set(), now, 501, 3) is None  # 表示が閾値未満
        assert r.pick(tw, values, set(), now + d.timedelta(days=4), 200, 3) is None  # 期間外
    # 本文の先頭が同じで別の記事に当たる原稿は、返信しない
    two = [{"slug": "a", "text": body + "（A）"}, {"slug": "b", "text": body + "（B）"}]
    tw = [{"id": "2", "text": "【PR】" + body + "（A）", "created_at": now, "impressions": 900}]
    assert r.pick(tw, two, set(), now, 200, 3) is None
    # 同じ記事の重複なら従来どおり
    same = [{"slug": "a", "text": body + "（A）"}, {"slug": "a", "text": body + "（B）"}]
    assert r.pick(tw, same, set(), now, 200, 3)[1]["slug"] == "a"
    out = sns.ready_text(r.reply_text("a", "https://zaitaku-toolbox.com", "記事"), CFG)
    assert out.startswith("【PR】詳しい") and out.count("【PR】") == 1


def test_draft_prefix_normalization():
    from affteam.compliance import _LEAD_PR_DRAFT
    for prefix in ("PR｜", "【PR】"):
        assert _LEAD_PR_DRAFT.match(prefix + "本文")
        assert sns.ready_text(prefix + "本文 #広告", CFG) == "【PR】本文"
    assert not _LEAD_PR_DRAFT.match("本文【PR】")
    assert sns.ready_text("PR｜" + "あ" * 137, CFG) == "【PR】" + "あ" * 137
    assert sns.ready_text("PR｜" + "あ" * 138, CFG) is None


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
